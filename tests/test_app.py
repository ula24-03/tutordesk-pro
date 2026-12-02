import os, re, tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
TMP=tempfile.TemporaryDirectory()
os.environ['TUTORDESK_DATA']=TMP.name
from app import app, conn, DB, csv_safe
from backup import copy_db

def csrf(response): return re.search(r'name="csrf" value="([^"]+)"',response.text).group(1)
@pytest.fixture
def client():
    with conn() as c:
        for table in ('sessions','login_failures','exams','attendance','payments','charges','lessons','students','groups','account'): c.execute('DELETE FROM '+table)
    return TestClient(app,base_url="http://127.0.0.1")
def signin(c):
    r=c.post('/login',data={'csrf':csrf(c.get('/login')),'password':'test-password-123'},follow_redirects=False)
    assert r.status_code==303
    assert c.get('/').status_code==200
    return c
def send(c,action,**fields):
    r=c.post('/action/'+action,data={'csrf':csrf(c.get('/')),**fields},follow_redirects=False)
    assert r.status_code==303
    return r

def test_login(client):
    assert client.get('/',follow_redirects=False).status_code==303
    assert client.get('/health').json()['status']=='ok'
    assert client.get('/export.csv').status_code==401
    signin(client)
    with conn() as c: assert c.execute('SELECT digest FROM account').fetchone()[0]!='test-password-123'
    client.post('/logout',data={'csrf':csrf(client.get('/'))})
    r=client.post('/login',data={'csrf':csrf(client.get('/login')),'password':'wrong'})
    assert 'Parol noto‘g‘ri' in r.text
    assert client.get('/',follow_redirects=False).status_code==303

def test_csrf(client):
    signin(client)
    assert client.post('/action/demo',data={'csrf':'wrong'}).status_code==403

def test_full_flow(client):
    signin(client); send(client,'group',name='Matematika A',fee='200000')
    send(client,'student',name='Demo Ali',group_id='1'); send(client,'lesson',group_id='1',day='2026-12-02',time='15:00',topic='Kasrlar')
    assert 'Demo Ali' in client.get('/?lesson=1').text
    send(client,'attendance',lesson_id='1',student_id='1',status='present'); send(client,'attendance',lesson_id='1',student_id='1',status='excused')
    send(client,'charge',student_id='1',period='2026-12',amount='200000'); send(client,'payment',student_id='1',period='2026-12',amount='75000',day='2026-12-02')
    assert '125 000' in client.get('/?month=2026-12').text
    with conn() as c:
        assert c.execute('SELECT count(*) FROM attendance').fetchone()[0]==1
        assert c.execute('SELECT status FROM attendance').fetchone()[0]=='excused'
    send(client,'student',id='1',name='Demo Ali 2',group_id='1'); assert 'Demo Ali 2' in client.get('/?q=Ali').text
    send(client,'archive_student',id='1'); assert 'Arxiv' in client.get('/').text
    send(client,'delete_student',id='1',confirm='DELETE')
    with conn() as c: assert c.execute('SELECT count(*) FROM payments').fetchone()[0]==0

def test_csv(client):
    signin(client); send(client,'import',csv='name,group\n=TEST,\nDemo Lola,\n')
    assert "'=TEST" in client.get('/export.csv').text
    send(client,'import',csv='name,group\nDemo X,\nDemo Y,Missing\n')
    with conn() as c: assert c.execute('SELECT count(*) FROM students').fetchone()[0]==2
    assert csv_safe('  @x').startswith("'")

def test_demo_and_validation(client):
    signin(client); send(client,'demo'); send(client,'demo'); send(client,'payment',student_id='1',period='bad',amount='-1',day='bad')
    with conn() as c:
        assert c.execute('SELECT count(*) FROM students').fetchone()[0]==3
        assert c.execute('SELECT count(*) FROM payments').fetchone()[0]==0
    assert 'Xato:' in client.get('/').text

def test_backup(client,tmp_path):
    signin(client); send(client,'demo'); dest=tmp_path/'backup.sqlite3'; copy_db(DB,dest)
    import sqlite3
    with sqlite3.connect(dest) as c: assert c.execute('SELECT count(*) FROM students').fetchone()[0]==3
    bad=tmp_path/'bad.sqlite3'; bad.write_text('bad')
    with pytest.raises(sqlite3.DatabaseError): copy_db(bad,tmp_path/'badout.sqlite3')

def test_exam_and_report(client):
    assert client.get('/report',follow_redirects=False).status_code==303
    signin(client); send(client,'demo'); send(client,'exam',student_id='1',title='Algebra',day='2026-12-02',score='92')
    send(client,'exam',student_id='1',title='Bad',day='2026-12-02',score='101')
    assert '92/100' in client.get('/').text
    with conn() as c: assert c.execute('SELECT count(*) FROM exams').fetchone()[0]==1
    send(client,'charge',student_id='1',period='2026-12',amount='250000')
    send(client,'payment',student_id='1',period='2026-12',amount='100000',day='2026-12-02')
    r=client.get('/report?month=2026-12'); assert r.status_code==200 and '150000' in r.text and r.headers['cache-control']=='no-store'
    assert client.get('/report?month=bad').status_code==400
    send(client,'delete_exam',id='1')
    with conn() as c: assert c.execute('SELECT count(*) FROM exams').fetchone()[0]==0

def test_pwa(client):
    assert client.get('/sw.js').status_code==200
    assert client.get('/static/manifest.webmanifest').json()['start_url']=='/'
    assert client.get('/health').json()['version']=='4.0.0'

def test_migration_preserves_records(tmp_path):
    import sqlite3, subprocess, sys
    from app import SCHEMA
    db=tmp_path/'tutordesk.sqlite3'
    old=SCHEMA.split('CREATE TABLE IF NOT EXISTS exams')[0]+'PRAGMA user_version=1;'
    with sqlite3.connect(db) as c:
        c.executescript(old)
        c.execute("INSERT INTO groups(name,fee) VALUES('Old group',100000)")
        c.execute("INSERT INTO students(name,group_id) VALUES('Old student',1)")
        c.execute("INSERT INTO payments(student_id,amount,day,period) VALUES(1,25000,'2026-12-02','2026-12')")
        c.execute("INSERT INTO account VALUES(1,'salt','digest')")
    subprocess.run([sys.executable,'-c','import app'],cwd=Path(__file__).resolve().parents[1],env={**os.environ,'TUTORDESK_DATA':str(tmp_path)},check=True)
    with sqlite3.connect(db) as c:
        assert c.execute('PRAGMA user_version').fetchone()[0]==3
        assert c.execute('SELECT name FROM students').fetchone()[0]=='Old student'
        assert c.execute('SELECT amount FROM payments').fetchone()[0]==25000
        assert c.execute('SELECT digest FROM account').fetchone()[0]=='digest'
        assert c.execute('SELECT COUNT(*) FROM exams').fetchone()[0]==0

def test_session_replay_and_expiry(client):
    signin(client)
    cookie=client.cookies.get('session')
    assert client.post('/logout',data={'csrf':csrf(client.get('/'))},follow_redirects=False).status_code==303
    with TestClient(app,base_url='http://127.0.0.1') as other:
        other.cookies.set('session',cookie)
        assert other.get('/',follow_redirects=False).status_code==303
    signin(client)
    with conn() as c: c.execute('UPDATE sessions SET expires=0')
    assert client.get('/',follow_redirects=False).status_code==303

def test_login_limit(client):
    signin(client)
    client.post('/logout',data={'csrf':csrf(client.get('/'))})
    for _ in range(5):
        r=client.post('/login',data={'csrf':csrf(client.get('/login')),'password':'wrong'})
        assert r.status_code==200
    r=client.post('/login',data={'csrf':csrf(client.get('/login')),'password':'test-password-123'})
    assert r.status_code==429 and int(r.headers['retry-after'])>0
    with conn() as c: c.execute('UPDATE login_failures SET until=0')
    signin(client)

def test_host_headers_and_body(client):
    assert client.get('/health',headers={'host':'external.invalid'}).status_code==400
    signin(client)
    r=client.get('/')
    assert r.headers['x-frame-options']=='DENY' and "frame-ancestors 'none'" in r.headers['content-security-policy']
    assert r.headers['cache-control']=='no-store'
    assert client.post('/action/demo',data={'csrf':'é'}).status_code==403
    headers={'content-type':'application/x-www-form-urlencoded'}
    assert client.post('/action/demo',content='csrf=a&csrf=b',headers=headers).status_code==400
    assert client.post('/action/demo',content='x='+('a'*300001),headers=headers).status_code==413
    assert client.post('/action/demo',json={}).status_code==415

def test_upgrade_v2(tmp_path):
    import sqlite3, subprocess, sys
    from app import SCHEMA
    db=tmp_path/'tutordesk.sqlite3'
    with sqlite3.connect(db) as c:
        c.executescript(SCHEMA.split('CREATE TABLE IF NOT EXISTS sessions')[0]+'PRAGMA user_version=2;')
        c.execute("INSERT INTO groups(name,fee) VALUES('Old group',100000)")
        c.execute("INSERT INTO students(name,group_id) VALUES('Old student',1)")
        c.execute("INSERT INTO exams(student_id,title,day,score) VALUES(1,'Old exam','2026-12-02',92)")
    copy_db(db,tmp_path/'old.sqlite3')
    subprocess.run([sys.executable,'-c','import app'],cwd=Path(__file__).resolve().parents[1],env={**os.environ,'TUTORDESK_DATA':str(tmp_path)},check=True)
    with sqlite3.connect(db) as c:
        assert c.execute('PRAGMA user_version').fetchone()[0]==3
        assert c.execute('SELECT score FROM exams').fetchone()[0]==92
        assert c.execute('SELECT name FROM students').fetchone()[0]=='Old student'
        assert c.execute('SELECT count(*) FROM sessions').fetchone()[0]==0
    copy_db(db,tmp_path/'new.sqlite3')
