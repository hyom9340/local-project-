"""Serve only the isolated trial database on loopback port 8089."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
state=root/'ls-trial-data'
os.environ.update(LABEL_STUDIO_BASE_DATA_DIR=str(state),DATABASE_NAME=str(state/'label_studio.sqlite3'),
    COLLECT_ANALYTICS='False',LATEST_VERSION_CHECK='False',SENTRY_DSN='',FRONTEND_SENTRY_DSN='')
from label_studio.server import main
sys.argv=['label-studio','start','--no-browser','--internal-host','127.0.0.1','--port','8089']
main()
