"""Public edition uses its own per-user data directory, including frozen builds."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA_ROOT=Path(os.environ.get('PIMS_DATA_HOME') or (Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local/share')))/'PIMS'))
