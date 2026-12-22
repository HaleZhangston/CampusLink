import time, threading, os, ctypes, struct, json, mmap, statistics, socket
from collections import deque,defaultdict
import psutil
from network_check import run
import re

def assess(s,values):
    good=[v for v in values if v is not None]
    delay=round(statistics.mean(good),1) if good else None
    diffs=[abs(a-b) for a,b in zip(values,values[1:]) if None not in (a,b)]
    jitter=round(statistics.mean(diffs),1) if diffs else None
    loss=round(100*(1-len(good)/len(values)),1) if values else None
    score=None
    reasons=[]
    if s.get('online') is not None:
        score=100
        def deduct(n,label):
            nonlocal score
            reasons.append(f'{label} −{n}')
            score-=n
        if not s['online']: deduct(55,'外网未通过')
        if not s.get('dns_ok'): deduct(15,'DNS 失败')
        if not s.get('adapter',{}).get('gateway'): deduct(30,'缺少网关')
        if good and len(values)>=4:
            if loss: deduct(min(25,round(loss/2)+1),'网关未响应')
            if delay>30: deduct(10,'网关延迟高')
            if jitter and jitter>15: deduct(10,'抖动高')
        score=max(0,score)
    return dict(delay=delay,jitter=jitter,loss=loss,score=score,values=values,
                reason=' · '.join(reasons) or ('网关样本不足，按连通性估算' if len(good)<4 else '各项检测正常'))

class Quality:
    def __init__(self):
        self.values=[]
        self.key=None
    def watch(self,engine,stop):
        while not stop.wait(2):
            a=engine.s.get('adapter',{})
            key=(a.get('name'),a.get('gateway'),engine.s.get('ssid'))
            if key!=self.key: self.values=[];self.key=key
            if not key[1]: continue
            try:
                out=run('ping','-4','-n','1','-w','900',key[1])
                m=re.search(r'([<=])\s*(\d+)\s*ms',out,re.I)
                v=(0.5 if m[1]=='<' else int(m[2])) if m and 'TTL=' in out.upper() else None
                self.values=(self.values+[v])[-30:]
            except Exception: self.values=[]

def collect(parent):
    import etw
    from etw.etw import EventConsumer
    owner=psutil.Process(parent)
    if not owner.is_running(): return
    mem=mmap.mmap(-1,32768,tagname='Local\\CampusLinkRates'+str(parent))
    totals=defaultdict(lambda:[0,0])
    lock=threading.Lock()
    # The helper has one private session. Read only PID and byte count.
    def on_record(self,record):
        ev=record.contents
        eid=ev.EventHeader.EventDescriptor.Id
        if ev.UserDataLength<8 or eid not in (10,11,26,27,42,43,58,59): return
        pid,size=struct.unpack('<II',ctypes.string_at(ev.UserData,8))
        with lock: totals[pid][0 if eid%2 else 1]+=size
    EventConsumer._processEvent=on_record
    provider=etw.ProviderInfo('Microsoft-Windows-Kernel-Network',etw.GUID('{7dd42a49-5329-4832-8dfd-43d979153a88}'),level=5,any_keywords=0,all_keywords=0)
    trace=etw.ETW(session_name='CampusLinkStats'+str(parent),providers=[provider],
        event_id_filters=[10,11,26,27,42,43,58,59],ring_buf_size=64,ignore_exists_error=False)
    def publish(rows,status):
        payload=json.dumps(dict(rows=rows,status=status,at=time.time())).encode()
        mem[4:4+len(payload)]=payload
        mem[:4]=struct.pack('<I',len(payload))
    try:
        trace.start()
        last=time.monotonic()
        while owner.is_running() and not mem[-1]:
            time.sleep(2)
            now=time.monotonic()
            with lock:
                batch=dict(totals)
                totals.clear()
            rows=[]
            for pid,(rx,tx) in sorted(batch.items(),key=lambda x:-sum(x[1]))[:12]:
                try: name=psutil.Process(pid).name()
                except psutil.Error: name='已退出或受限进程'
                rows.append([name,pid,round(rx/(now-last)),round(tx/(now-last))])
            publish(rows,'采集中')
            last=now
    except Exception as exc:
        publish([],type(exc).__name__)
    finally:
        if trace.consumer: trace.stop()
        elif trace.provider: trace.provider.stop()
        mem.close()

class Ranking:
    def __init__(self):
        self.mem=mmap.mmap(-1,32768,tagname='Local\\CampusLinkRates'+str(os.getpid()))
        self.started=0
        self.cooldown=0
        self.lock=threading.Lock()
    def start(self):
        if not self.lock.acquire(False): return
        try: self._start()
        finally: self.lock.release()
    def _start(self):
        import sys
        if time.monotonic()<self.cooldown: raise ValueError('正在停止采集，请稍后再试')
        if time.time()-self.started<8 or self.read()['status']=='采集中': return
        args=('--rank '+str(os.getpid()))
        if not getattr(sys,'frozen',False): args='"'+os.path.abspath(sys.argv[0])+'" '+args
        self.mem[-1]=0
        self.mem[:4]=bytes(4)
        shell=ctypes.windll.shell32.ShellExecuteW
        shell.restype=ctypes.c_void_p
        if (shell(None,'runas',sys.executable,args,None,0) or 0)<=32: raise ValueError('未授权，进程统计未启动')
        self.started=time.time()
    def read(self):
        try:
            size=struct.unpack('<I',self.mem[:4])[0]
            if size and not self.mem[-1]:
                obj=json.loads(self.mem[4:4+size])
                if isinstance(obj,dict) and isinstance(obj.get('rows'),list) and 0<=time.time()-obj['at']<8:return obj
        except (ValueError,KeyError,TypeError): pass
        return dict(rows=[],status='启动中' if time.time()-self.started<8 else '未开启')
    def close(self):
        self.cooldown=time.monotonic()+3
        self.mem[-1]=1
        self.started=0
