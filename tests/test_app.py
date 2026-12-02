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
        for table in ('attendance','payments','charges','lessons','students','groups','account'): c.execute('DELETE FROM '+table)
    return TestClient(app)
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
    assert client.post('/action/demo',data={}).status_code==403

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
