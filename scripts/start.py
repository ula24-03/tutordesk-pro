"""Start localhost server; create one backup per day on startup."""
import sys, argparse, webbrowser, threading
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
parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8000); parser.add_argument('--open',action='store_true'); args=parser.parse_args()
if not 1024<=args.port<=65535: parser.error('Port: 1024–65535')
url=f'http://127.0.0.1:{args.port}'
print('TutorDesk:',url,flush=True)
if args.open: threading.Timer(1.5,lambda: webbrowser.open(url)).start()
uvicorn.run(app,host='127.0.0.1',port=args.port,proxy_headers=False)
