# Build notes

Windows B5: Pillow 13.0.0, cryptography 51.0.1, QRCode 8.2. Use standard 64-bit CPython 3.14.11 from the accepted B4 build and a dedicated virtual environment. Install `requirements-build.txt`, run desktop and Android export tests and GUI smoke checks, then build with PyInstaller:

```
python -m PyInstaller --noconfirm --clean --noupx --onefile --windowed --name PIMS --icon assets/pims.ico --version-file version_info.txt --add-data "assets;assets" --hidden-import PIL._tkinter_finder inventory.pyw
```

Run `PIMS.exe --packaged-self-test report.txt` in isolated storage. Build the installer with Inno Setup, staging the executable, artwork, installation notes, MIT license and reviewed third-party notices as specified in `installer/PIMS.iss`. Keep source and build output separate. Confirm Windows install, upgrade, backup/restore and synchronization before release.

Android: Java 17, Gradle 8.9, Android SDK 35, approved build.gradle. `Build Android APK.bat` is debug only. Use `:app:assembleRelease`, zipalign and apksigner to sign a non-debug build with your own private key. Never share or commit signing keys. Preserve the original signing identity for official updates. The approved Android 1.1.5 APK does not need rebuilding for this Windows update.

### B5 reproducible release procedure
Use the accompanying internal B5 kit to clone the exact CPython 3.14.11 runtime into an isolated work directory and replace only its copied SQLite DLL using the official checksum-pinned archive. Install the B4 version lock, run the regression tests and verify the packaged DLL against the downloaded bytes. Ordinary PyInstaller compilation using an unmodified Python installation will NOT reproduce the B5 SQLite security refresh.

### Accepted installer revision
The release installer uses `installer/PIMS.iss` with interactive license acceptance and silent installation disabled. Stage `installer/Installation terms.txt` and `installer/Installation notes.txt` into the payload together with the MIT license, disclaimer, collected notices and the B5 executable. The `build/` folder contains the SQLite refresh and verification helpers and dependency lock used for B5; the internal complete build kit remains a maintainer record. Do not assume a standard build without the pinned SQLite refresh reproduces the accepted executable.
