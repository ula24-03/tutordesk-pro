"""Run with server stopped; backups contain personal data and password hash."""
import argparse, os, sqlite3, tempfile
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('TUTORDESK_DATA',ROOT/'data'))
DB=DATA/'tutordesk.sqlite3'
TABLES={'account','groups','students','lessons','attendance','payments','charges'}
def check(c):
    if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise ValueError('Baza buzilgan')
    if c.execute('PRAGMA user_version').fetchone()[0] not in (1,2,3): raise ValueError('Schema versiyasi mos emas')
    if c.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Bog‘lanish xatosi')
    if c.execute('PRAGMA user_version').fetchone()[0]>=2 and not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='exams'").fetchone(): raise ValueError('Imtihon jadvali yetishmaydi')
    if c.execute('PRAGMA user_version').fetchone()[0]==3 and not {'sessions','login_failures'}.issubset({x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}): raise ValueError('Sessiya jadvallari yetishmaydi')
    if not TABLES.issubset({x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}): raise ValueError('Jadvallar yetishmaydi')
def copy_db(src,dest):
    src=Path(src).resolve(); dest=Path(dest).resolve()
    if not src.is_file() or src==dest: raise ValueError('Manba fayli noto‘g‘ri')
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=dest.parent,suffix='.sqlite3'); os.close(fd)
    try:
        a=sqlite3.connect(src.as_uri()+'?mode=ro',uri=True); b=sqlite3.connect(tmp)
        try: check(a); a.backup(b); check(b)
        finally: a.close(); b.close()
        os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def main():
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['backup','restore']); p.add_argument('file',nargs='?'); p.add_argument('--confirm',action='store_true'); a=p.parse_args()
    if a.action=='backup':
        out=Path(a.file) if a.file else ROOT/'backups'/f'{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3'
        if out.exists(): p.error('Zaxira fayli allaqachon mavjud')
        copy_db(DB,out); print('Backup:',out)
    else:
        if not a.file or not a.confirm: p.error('Serverni to‘xtatib, restore FILE --confirm ishlating')
        src=Path(a.file)
        # Validate incoming file before changing current database.
        if not src.is_file() or src.resolve()==DB.resolve(): p.error('Tiklash manbasi noto‘g‘ri')
        c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)
        try: check(c)
        finally: c.close()
        if DB.exists():
            saved=ROOT/'backups'/f'before-restore-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3'; copy_db(DB,saved); print('Oldingi baza:',saved)
        if any(Path(str(DB)+x).exists() for x in ('-wal','-shm','-journal')): p.error('Server/baza jarayonlarini to‘xtating')
        copy_db(src,DB)
        with sqlite3.connect(DB) as c:
            if c.execute('PRAGMA user_version').fetchone()[0]==3:
                c.execute('DELETE FROM sessions'); c.execute('DELETE FROM login_failures')
        # Rotate signing key to invalidate old browser sessions.
        import secrets
        secret=DATA/'.secret'; secret.write_text(secrets.token_hex(32)); secret.chmod(0o600)
        print('Tiklandi. Serverni qayta ishga tushiring.')
if __name__=='__main__': main()
