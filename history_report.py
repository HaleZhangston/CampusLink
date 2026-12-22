"""Aggregate completed checks locally. Never persist portal URLs or identities."""
from datetime import datetime, timedelta
import sqlite3, re

class History:
    def __init__(self,path):
        self.path=path
        self.down=None
        self.last=None
        self.link=None

    def db(self):
        db=sqlite3.connect(self.path,timeout=2)
        db.executescript("""
        CREATE TABLE IF NOT EXISTS daily(day TEXT PRIMARY KEY,n INTEGER,ok INTEGER,ms REAL,pings INTEGER,loss INTEGER,tries INTEGER,fixed INTEGER);
        CREATE TABLE IF NOT EXISTS events(stamp TEXT,label TEXT);
        """)
        return db

    def record(self,initial,final,steps,manual,now=None):
        if initial.get('online') is None or final.get('online') is None: return
        now=now or datetime.now()
        day=now.date().isoformat()
        stamp=now.isoformat(' ',timespec='seconds')
        link=('有线' if final['wired'] else '无线' if final['ssid'] else '无连接',final['ssid'],final.get('adapter',{}).get('name'))
        events=[]
        if self.link!=link: events.append('当前链路 · '+link[0])
        self.link=link
        loss=not initial['online'] and self.last is not False
        if loss:
            self.down=now
            events.append('检测异常 · '+initial['status'])
        events.extend(steps)
        ok=bool(final['online'])
        if ok and self.down:
            events.append('恢复联网 · 耗时 '+str(max(0,int((now-self.down).total_seconds())))+' 秒')
            self.down=None
        self.last=ok
        match=re.search(r'[0-9]+',final.get('latency') or '')
        tried=bool(steps) and not manual and not initial['online']
        db=self.db()
        try:
            with db:
                db.execute('''INSERT INTO daily VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(day) DO UPDATE SET
                    n=n+1,ok=ok+excluded.ok,ms=ms+excluded.ms,pings=pings+excluded.pings,
                    loss=loss+excluded.loss,tries=tries+excluded.tries,fixed=fixed+excluded.fixed''',
                    (day,1,ok,int(match[0]) if match else 0,bool(match),loss,tried,tried and ok))
                db.executemany('INSERT INTO events VALUES(?,?)',[(stamp,e) for e in events])
                db.execute('DELETE FROM events WHERE rowid <= (SELECT max(rowid)-500 FROM events)')
                db.execute('DELETE FROM daily WHERE day<?',((now.date()-timedelta(days=29)).isoformat(),))
        finally: db.close()

    def report(self):
        db=self.db()
        try:
            return dict(days=db.execute('SELECT * FROM daily ORDER BY day DESC LIMIT 7').fetchall(),
                        events=db.execute('SELECT * FROM events ORDER BY rowid DESC LIMIT 50').fetchall())
        finally: db.close()
