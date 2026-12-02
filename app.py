import csv, hashlib, hmac, io, os, secrets, sqlite3, time
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from urllib.parse import parse_qsl
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('TUTORDESK_DATA', ROOT / 'data'))
DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
DB = DATA / 'tutordesk.sqlite3'
SECRET = DATA / '.secret'
if not SECRET.exists():
    try:
        fd = os.open(SECRET, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f: f.write(secrets.token_hex(32))
    except FileExistsError: pass
app = FastAPI(title='TutorDesk Pro', version='4.0.0', docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(SessionMiddleware, secret_key=SECRET.read_text(), same_site='strict', max_age=28800)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1','localhost','[::1]'])
app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')
env = Environment(loader=FileSystemLoader(ROOT/'templates'), autoescape=select_autoescape(['html']))
SCHEMA = '''
CREATE TABLE IF NOT EXISTS account(id INTEGER PRIMARY KEY CHECK(id=1), salt TEXT NOT NULL, digest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, fee INTEGER NOT NULL CHECK(fee>=0), archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)));
CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, name TEXT NOT NULL, group_id INTEGER REFERENCES groups(id), archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)));
CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id), day TEXT NOT NULL, time TEXT NOT NULL, topic TEXT NOT NULL, UNIQUE(group_id,day,time));
CREATE TABLE IF NOT EXISTS attendance(lesson_id INTEGER REFERENCES lessons(id) ON DELETE CASCADE, student_id INTEGER REFERENCES students(id) ON DELETE CASCADE, status TEXT NOT NULL CHECK(status IN ('present','absent','excused')), PRIMARY KEY(lesson_id,student_id));
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, amount INTEGER NOT NULL CHECK(amount>0), day TEXT NOT NULL, period TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges(student_id INTEGER REFERENCES students(id) ON DELETE CASCADE, period TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>=0), PRIMARY KEY(student_id,period));
CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, title TEXT NOT NULL, day TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 100));
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS login_failures(id INTEGER PRIMARY KEY CHECK(id=1), count INTEGER NOT NULL, until INTEGER NOT NULL);
PRAGMA user_version=3;
'''
@contextmanager
def conn():
    c=sqlite3.connect(DB, timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
    try:
        with c: yield c
    finally: c.close()
with conn() as c:
    v=c.execute('PRAGMA user_version').fetchone()[0]
    if v not in (0,1,2,3): raise RuntimeError('Unsupported schema version')
    c.executescript("BEGIN IMMEDIATE;\n"+SCHEMA+"\nCOMMIT;")
if os.name != "nt":
    DB.chmod(0o600)
    SECRET.chmod(0o600)

def rows(c,q,args=()): return [dict(r) for r in c.execute(q,args)]
def secret_hash(password,salt): return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def token(r):
    if 'csrf' not in r.session: r.session['csrf']=secrets.token_urlsafe(32)
    return r.session['csrf']
def render(r,name,**kw): return HTMLResponse(env.get_template(name).render(csrf=token(r),**kw))
def redirect(url='/'): return RedirectResponse(url,303)
def valid_text(v,n=100):
    s=str(v).strip()
    if not s or len(s)>n or any(ord(ch)<32 for ch in s): raise ValueError('Matn uzunligi yoki belgilar noto‘g‘ri')
    return s
def integer(v,minval=1,maxval=1000000000):
    a=int(v)
    if not minval<=a<=maxval: raise ValueError('Son ruxsat etilgan oraliqda emas')
    return a
def day(v): return date.fromisoformat(str(v)).isoformat()
def period(v):
    s=str(v)
    if len(s)!=7 or date.fromisoformat(s+'-01').strftime('%Y-%m')!=s: raise ValueError('Oy noto‘g‘ri')
    return s
def clock(v): return datetime.strptime(str(v),'%H:%M').strftime('%H:%M')
def session_hash(value): return hashlib.sha256(value.encode()).hexdigest()
def auth(r):
    sid=r.session.get('sid')
    if not isinstance(sid,str) or len(sid)>128: return False
    with conn() as c:
        return c.execute('SELECT 1 FROM sessions WHERE token_hash=? AND expires>?',(session_hash(sid),int(time.time()))).fetchone() is not None
async def form(r):
    if r.headers.get('content-type','').split(';')[0] != 'application/x-www-form-urlencoded':
        raise HTTPException(415)
    body=bytearray()
    async for chunk in r.stream():
        if len(body)+len(chunk)>300000: raise HTTPException(413)
        body.extend(chunk)
    try:
        pairs=parse_qsl(body.decode('utf-8'),keep_blank_values=True,errors='strict',max_num_fields=64)
    except (UnicodeError,ValueError): raise HTTPException(400,'Noto‘g‘ri forma')
    f=dict(pairs)
    if len(f)!=len(pairs): raise HTTPException(400,'Takroriy maydon')
    if not hmac.compare_digest(f.get('csrf','').encode(),token(r).encode()): raise HTTPException(403,'CSRF')
    return f
@app.get('/health')
def health(): return {'status':'ok','version':'4.0.0'}
@app.get('/login')
def login(r:Request):
    with conn() as c: setup=not c.execute('SELECT 1 FROM account').fetchone()
    return render(r,'login.html',setup=setup,error='')
@app.post('/login')
async def login_post(r:Request):
    f=await form(r); pw=str(f.get('password',''))
    now=int(time.time())
    with conn() as c:
        c.execute('BEGIN IMMEDIATE')
        a=c.execute('SELECT * FROM account').fetchone()
        failed=c.execute('SELECT * FROM login_failures WHERE id=1').fetchone()
        if a and failed and failed['count']>=5 and failed['until']>now:
            response=render(r,'login.html',setup=False,error='Urinishlar ko‘p. 60 soniyadan keyin qayta urining.')
            response.status_code=429; response.headers['Retry-After']=str(failed['until']-now); return response
        if not a:
            if not 12<=len(pw)<=128: return render(r,'login.html',setup=True,error='Parol 12–128 belgidan iborat bo‘lsin.')
            salt=secrets.token_hex(16); c.execute('INSERT INTO account VALUES(1,?,?)',(salt,secret_hash(pw,salt)))
        elif len(pw)>128 or not hmac.compare_digest(secret_hash(pw,a['salt']),a['digest']):
            count=failed['count']+1 if failed and failed['until']>now else 1
            c.execute('INSERT OR REPLACE INTO login_failures VALUES(1,?,?)',(count,now+60))
            return render(r,'login.html',setup=False,error='Parol noto‘g‘ri.')
        c.execute('DELETE FROM login_failures')
        c.execute('DELETE FROM sessions WHERE expires<=?',(now,))
        old=r.session.get('sid')
        if isinstance(old,str): c.execute('DELETE FROM sessions WHERE token_hash=?',(session_hash(old),))
        sid=secrets.token_urlsafe(32)
        c.execute('INSERT INTO sessions VALUES(?,?)',(session_hash(sid),now+28800))
    r.session.clear(); r.session['sid']=sid; token(r); return redirect()
@app.post('/logout')
async def logout(r:Request):
    await form(r)
    sid=r.session.get('sid')
    if isinstance(sid,str):
        with conn() as c: c.execute('DELETE FROM sessions WHERE token_hash=?',(session_hash(sid),))
    r.session.clear(); return redirect('/login')
@app.get('/')
def home(r:Request,q:str='',month:str='',lesson:int=0):
    if not auth(r): return redirect('/login')
    today=date.today().isoformat()
    try: month=period(month or today[:7])
    except ValueError: month=today[:7]
    with conn() as c:
        groups=rows(c,'SELECT * FROM groups ORDER BY archived,name')
        students=rows(c,'SELECT s.*,g.name group_name FROM students s LEFT JOIN groups g ON g.id=s.group_id WHERE s.name LIKE ? ORDER BY s.archived,s.name',('%'+q[:100]+'%',))
        active=rows(c,'SELECT * FROM students WHERE archived=0 ORDER BY name')
        lessons=rows(c,'SELECT l.*,g.name group_name FROM lessons l JOIN groups g ON g.id=l.group_id ORDER BY day DESC,time DESC LIMIT 200')
        selected=c.execute('SELECT * FROM lessons WHERE id=?',(lesson,)).fetchone()
        roster=rows(c,'''SELECT s.id,s.name,COALESCE(a.status,'') status FROM students s LEFT JOIN attendance a ON a.student_id=s.id AND a.lesson_id=? WHERE (s.group_id=? AND s.archived=0) OR a.lesson_id IS NOT NULL ORDER BY s.name''',(lesson,selected['group_id'])) if selected else []
        ledger=rows(c,'''SELECT s.id,s.name,COALESCE(ch.amount,0) charge, ch.amount IS NOT NULL billed,COALESCE(p.paid,0) paid,MAX(COALESCE(ch.amount,0)-COALESCE(p.paid,0),0) debt FROM students s LEFT JOIN charges ch ON ch.student_id=s.id AND ch.period=? LEFT JOIN (SELECT student_id,SUM(amount) paid FROM payments WHERE period=? GROUP BY student_id) p ON p.student_id=s.id WHERE s.archived=0 OR ch.amount IS NOT NULL OR p.paid IS NOT NULL ORDER BY s.name''',(month,month))
        payments=rows(c,'SELECT p.*,s.name FROM payments p JOIN students s ON s.id=p.student_id WHERE p.period=? ORDER BY day DESC,p.id DESC',(month,))
        stats=dict(students=len(active),groups=sum(not g['archived'] for g in groups),today=c.execute('SELECT COUNT(*) FROM lessons WHERE day=?',(today,)).fetchone()[0], paid=sum(x['paid'] for x in ledger),debt=sum(x['debt'] for x in ledger),charge=sum(x['charge'] for x in ledger))
        attendance=rows(c,'SELECT status,COUNT(*) n FROM attendance a JOIN lessons l ON l.id=a.lesson_id WHERE l.day LIKE ? GROUP BY status',(month+'%',))
        exams=rows(c,'SELECT e.*,s.name FROM exams e JOIN students s ON s.id=e.student_id ORDER BY e.day DESC,e.id DESC LIMIT 200')
        upcoming=rows(c,'SELECT l.*,g.name group_name FROM lessons l JOIN groups g ON g.id=l.group_id WHERE l.day>=? ORDER BY l.day,l.time LIMIT 5',(today,))
    return render(r,'home.html',exams=exams,upcoming=upcoming,groups=groups,students=students,active=active,lessons=lessons,selected=selected,roster=roster,ledger=ledger,payments=payments,stats=stats,attendance=attendance,today=today,month=month,q=q,message=r.session.pop('message',''))

def group_active(c,i):
    if not c.execute('SELECT 1 FROM groups WHERE id=? AND archived=0',(i,)).fetchone(): raise ValueError('Faol guruh topilmadi')

def student_exists(c,i):
    if not c.execute('SELECT 1 FROM students WHERE id=?',(i,)).fetchone(): raise ValueError('O‘quvchi topilmadi')

@app.post('/action/{action}')
async def action(r:Request,action:str):
    if not auth(r): raise HTTPException(401)
    f=await form(r); target='/'
    try:
        with conn() as c:
            if action=='group':
                name=valid_text(f.get('name','')); fee=integer(f.get('fee'),0); i=integer(f.get('id','0'),0)
                if i: c.execute('UPDATE groups SET name=?,fee=? WHERE id=?',(name,fee,i))
                else: c.execute('INSERT INTO groups(name,fee) VALUES(?,?)',(name,fee))
                target='/#groups'
            elif action=='student':
                name=valid_text(f.get('name','')); g=integer(f.get('group_id','0'),0); i=integer(f.get('id','0'),0)
                if g: group_active(c,g)
                if i: c.execute('UPDATE students SET name=?,group_id=? WHERE id=?',(name,g or None,i))
                else: c.execute('INSERT INTO students(name,group_id) VALUES(?,?)',(name,g or None))
                target='/#students'
            elif action in ('archive_student','archive_group'):
                table='students' if action.endswith('student') else 'groups'; i=integer(f.get('id'))
                c.execute(f'UPDATE {table} SET archived=1-archived WHERE id=?',(i,)); target='/#'+table
            elif action=='delete_student':
                if f.get('confirm')!='DELETE': raise ValueError('Tasdiqlash uchun DELETE yozing')
                c.execute('DELETE FROM students WHERE id=?',(integer(f.get('id')),)); target='/#students'
            elif action=='lesson':
                g=integer(f.get('group_id')); group_active(c,g)
                c.execute('INSERT INTO lessons(group_id,day,time,topic) VALUES(?,?,?,?)',(g,day(f.get('day')),clock(f.get('time')),valid_text(f.get('topic',''),200))); target='/#lessons'
            elif action=='attendance':
                l=integer(f.get('lesson_id')); s=integer(f.get('student_id')); status=f.get('status')
                if status not in ('present','absent','excused'): raise ValueError('Davomat holati noto‘g‘ri')
                if not c.execute('SELECT 1 FROM lessons l JOIN students s ON s.group_id=l.group_id WHERE l.id=? AND s.id=? AND s.archived=0 UNION SELECT 1 FROM attendance WHERE lesson_id=? AND student_id=?',(l,s,l,s)).fetchone(): raise ValueError('O‘quvchi bu dars ro‘yxatida yo‘q')
                c.execute('INSERT INTO attendance VALUES(?,?,?) ON CONFLICT(lesson_id,student_id) DO UPDATE SET status=excluded.status',(l,s,status)); target=f'/?lesson={l}#attendance'
            elif action in ('charge','payment'):
                s=integer(f.get('student_id')); student_exists(c,s); p=period(f.get('period')); a=integer(f.get('amount'),0 if action=='charge' else 1)
                if action=='charge': c.execute('INSERT INTO charges VALUES(?,?,?) ON CONFLICT(student_id,period) DO UPDATE SET amount=excluded.amount',(s,p,a))
                else: c.execute('INSERT INTO payments(student_id,amount,day,period) VALUES(?,?,?,?)',(s,a,day(f.get('day')),p))
                target=f'/?month={p}#payments'
            elif action=='exam':
                student=integer(f.get('student_id')); student_exists(c,student)
                c.execute('INSERT INTO exams(student_id,title,day,score) VALUES(?,?,?,?)',(student,valid_text(f.get('title','')),day(f.get('day')),integer(f.get('score'),0,100))); target='/#exams'
            elif action=='delete_exam':
                c.execute('DELETE FROM exams WHERE id=?',(integer(f.get('id')),)); target='/#exams'
            elif action=='demo':
                if c.execute('SELECT 1 FROM students').fetchone() or c.execute('SELECT 1 FROM groups').fetchone(): raise ValueError('Demo faqat bo‘sh bazaga qo‘shiladi')
                g=c.execute('INSERT INTO groups(name,fee) VALUES(?,?)',('Demo matematika',200000)).lastrowid
                for name in ('Demo Ali','Demo Lola','Demo Karim'):
                    s=c.execute('INSERT INTO students(name,group_id) VALUES(?,?)',(name,g)).lastrowid
                    c.execute('INSERT INTO charges VALUES(?,?,?)',(s,date.today().isoformat()[:7],200000))
                c.execute('INSERT INTO lessons(group_id,day,time,topic) VALUES(?,?,?,?)',(g,date.today().isoformat(),'15:00','Demo: kasrlar'))
            elif action=='import':
                raw=str(f.get('csv','')); reader=csv.DictReader(io.StringIO(raw))
                if reader.fieldnames!=['name','group']: raise ValueError('CSV sarlavhasi name,group bo‘lishi kerak')
                data=list(reader)
                if not 1<=len(data)<=500: raise ValueError('1–500 qator kiriting')
                for item in data:
                    name=valid_text(item.get('name') or ''); gn=(item.get('group') or '').strip(); g=None
                    if gn:
                        row=c.execute('SELECT id FROM groups WHERE name=? AND archived=0',(gn,)).fetchone()
                        if not row: raise ValueError('CSV dagi guruh topilmadi: '+gn[:100])
                        g=row['id']
                    if c.execute('SELECT 1 FROM students WHERE name=? AND group_id IS ? AND archived=0',(name,g)).fetchone(): raise ValueError('Takroriy o‘quvchi: '+name)
                    c.execute('INSERT INTO students(name,group_id) VALUES(?,?)',(name,g))
                target='/#students'
            else: raise HTTPException(404)
        r.session['message']='Saqlandi.'
    except (ValueError,TypeError,sqlite3.IntegrityError) as e:
        r.session['message']='Xato: '+(str(e) if isinstance(e,ValueError) else 'Ma’lumot noto‘g‘ri yoki takrorlangan.')
    return redirect(target)

def csv_safe(v):
    s=str(v or '')
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s
@app.get('/export.csv')
def export(r:Request):
    if not auth(r): raise HTTPException(401)
    buf=io.StringIO(); w=csv.writer(buf); w.writerow(['name','group'])
    with conn() as c:
        for s in rows(c,'SELECT s.name,g.name group_name FROM students s LEFT JOIN groups g ON g.id=s.group_id WHERE s.archived=0'): w.writerow([csv_safe(s['name']),csv_safe(s['group_name'])])
    return StreamingResponse(iter(['\ufeff'+buf.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=students.csv'})

@app.get('/report',response_class=HTMLResponse)
def report(r:Request,month:str=''):
    if not auth(r): return redirect('/login')
    try: month=period(month or date.today().isoformat()[:7])
    except ValueError: raise HTTPException(400,'Oy noto‘g‘ri')
    with conn() as c:
        ledger=rows(c,"""SELECT s.name,ch.amount charge,COALESCE(p.paid,0) paid,CASE WHEN ch.amount IS NOT NULL THEN MAX(ch.amount-COALESCE(p.paid,0),0) END debt FROM students s LEFT JOIN charges ch ON ch.student_id=s.id AND ch.period=? LEFT JOIN (SELECT student_id,SUM(amount) paid FROM payments WHERE period=? GROUP BY student_id) p ON p.student_id=s.id WHERE s.archived=0 OR ch.amount IS NOT NULL OR p.paid IS NOT NULL ORDER BY s.name""",(month,month))
    return HTMLResponse(env.get_template('report.html').render(month=month,ledger=ledger,paid=sum(x['paid'] for x in ledger),debt=sum(x['debt'] or 0 for x in ledger),charge=sum(x['charge'] or 0 for x in ledger)),headers={'Cache-Control':'no-store'})

@app.get('/sw.js')
def service_worker():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'static/sw.js',media_type='application/javascript',headers={'Cache-Control':'no-cache'})

@app.middleware('http')
async def privacy_headers(r:Request,call_next):
    response=await call_next(r)
    if not r.url.path.startswith('/static/') and r.url.path!='/sw.js': response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Content-Security-Policy']="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    return response
