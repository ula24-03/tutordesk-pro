"""Start localhost server; create one backup per day on startup."""
import sys
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import app, DB
from backup import copy_db
import uvicorn
out=ROOT/'backups'/f'daily-{date.today().isoformat()}.sqlite3'
if not out.exists():
    copy_db(DB,out)
    print('Kunlik zaxira:',out)
uvicorn.run(app,host='127.0.0.1',port=8000)
