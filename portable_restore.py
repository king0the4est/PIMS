"""Restore only validated inventory files. Retain original directory and recovery archive."""
import os, sys, shutil, tempfile, uuid
from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3
import core
import portable_backup as pb

class RecoveryRequired(RuntimeError):pass

@contextmanager
def profile_lock(profile):
    """Exclusive cooperating application instance per profile; released by OS on exit."""
    profile=Path(profile);profile.mkdir(parents=True,exist_ok=True)
    with (profile/'pims-instance.lock').open('a+b') as f:
        if not f.tell():f.write(b'0');f.flush()
        f.seek(0)
        try:
            if sys.platform=='win32':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:raise RuntimeError('PIMS is already open for this inventory. Close the other window first.') from e
        yield


def recover(profile):
    """An uncommitted directory swap is rolled back on startup, retaining both copies."""
    profile=Path(profile);live=profile/'data';pending=profile/'data.restore-pending'
    if not pending.exists():return None
    if pb.is_link(pending) or not pending.is_dir() or not (pending/pb.DB).is_file():raise RuntimeError('Restore recovery directory is invalid. Do not start with an empty inventory.')
    if live.exists():
        if pb.is_link(live) or not live.is_dir():raise RuntimeError('Unexpected live data path; manual recovery required.')
        os.replace(live,profile/('data.restore-rejected-'+uuid.uuid4().hex))
    os.replace(pending,live)
    return live


def restore(store,backup,recovery_dir,confirm=lambda summary:True):
    """Call only with the profile lock held, no active sync or other writers.
    Restore creates a new inventory identity deliberately, invalidating old phone edits.
    Old data and a portable recovery archive are retained even after success.
    """
    live=store.folder.resolve();profile=live.parent
    if live.name!='data' or pb.is_link(store.folder) or pb.is_link(profile):raise ValueError('Unexpected or linked inventory directory.')
    pending=profile/'data.restore-pending'
    if pending.exists():raise RuntimeError('Unfinished restore detected; restart PIMS before retrying.')
    if store.db.in_transaction:raise ValueError('Finish the current edit before restoring.')
    version=store.db.execute('PRAGMA data_version').fetchone()[0]
    stage=Path(tempfile.mkdtemp(prefix='data.restore-stage-',dir=profile))
    recovery=None;closed=False;candidate=None
    try:
        summary=pb.verify(backup,extract_to=stage)
        if not confirm(summary):return None
        recovery_dir=Path(recovery_dir)
        if recovery_dir.resolve().is_relative_to(profile):raise ValueError('Recovery backup must be outside the inventory profile.')
        recovery_dir.mkdir(parents=True,exist_ok=True)
        recovery=recovery_dir/('Pre-Restore-'+core.stamp()+'-'+uuid.uuid4().hex[:8]+pb.EXT)
        pb.create(store,recovery)
        if store.db.execute('PRAGMA data_version').fetchone()[0]!=version:raise RuntimeError('Inventory changed while preparing restore. Retry after closing other writers.')
        with closing(sqlite3.connect(stage/pb.DB)) as db:
            with db:db.execute("UPDATE meta SET value=? WHERE key='inventory_id'",(uuid.uuid4().hex,))
        pb.check_db(stage/pb.DB)
        with (stage/pb.DB).open('rb+') as f:os.fsync(f.fileno())
        # Windows cannot rename a folder containing an open SQLite file.
        store.db.close();closed=True
        os.replace(live,pending)
        os.replace(stage,live)
        candidate=core.Store(live)
        if pb.check_db(live/pb.DB)!= {k:summary[k] for k in ('project','records','categories')}:raise RuntimeError('Restored database summary mismatch.')
        # Preserve all old data, including local history and unknown files, separately.
        previous=profile/('data.pre-restore-'+core.stamp()+'-'+uuid.uuid4().hex[:8])
        os.replace(pending,previous) # commit point; pending means rollback on next launch
        store.db=candidate.db;candidate=None;closed=False
        return summary,recovery,previous
    except Exception as e:
        if candidate is not None:candidate.db.close()
        if closed:
            try:
                recover(profile)
                store.__init__(live)
            except Exception as rollback_error:
                raise RecoveryRequired(f'Restore interrupted; close PIMS and restart for recovery. Do not delete any data folders. Recovery backup: {recovery}. Error: {rollback_error}') from e
        raise
    finally:
        if stage.exists():shutil.rmtree(stage,ignore_errors=True)


def gui_restore(app):
    from tkinter import filedialog, messagebox as mb
    p=filedialog.askopenfilename(parent=app.root,title='Restore complete PIMS backup',filetypes=[('PIMS portable backup','*'+pb.EXT)])
    if not p:return
    profile=app.store.folder.resolve().parent
    def confirm(s):
        return mb.askyesno('Replace current inventory?',pb.summary_text(s)+'\nBackup date (UTC): '+s['created_utc']+'\n\nThis replaces the current PC inventory and images. A verified recovery backup and the original data folder will be retained. Sync all pending phone edits BEFORE restoring. The restored inventory receives a new identity: the old phone inventory cannot sync until safely migrated or reinitialized. Do not erase phone data. Continue?',default='no',parent=app.root)
    try:
        app.root.configure(cursor='watch');app.root.update_idletasks()
        result=restore(app.store,p,profile.parent/(profile.name+'-Recovery'),confirm)
        if result is None:return
        s,recovery,previous=result
        app.photos.clear();app.load_branding();app.project.set('All divisions');app.view.set('All components');app.q.set('');app.refresh()
        mb.showinfo('Complete backup restored',pb.summary_text(s)+'\n\nRecovery backup:\n'+str(recovery)+'\n\nPrevious data folder:\n'+str(previous)+'\n\nPhone sync requires a separate migration step. Do not clear the phone.',parent=app.root)
    except RecoveryRequired as e:
        mb.showerror('Restore recovery required',str(e),parent=app.root);app.root.destroy();return
    except Exception as e:mb.showerror('Restore failed',str(e),parent=app.root)
    finally:
        try:app.root.configure(cursor='')
        except Exception:pass
