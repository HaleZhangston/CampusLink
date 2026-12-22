"""Portable credential backup. AES-CBC and encrypt-then-MAC via .NET and stdlib."""
import hashlib, hmac, secrets, json, time, sqlite3
from datetime import date,timedelta
from pathlib import Path

def protect(data,password,opening=False):
    import clr
    from System import Array, Byte
    from System.Security.Cryptography import Aes
    if len(password)<12: raise ValueError('备份口令至少 12 位')
    header=data[:36] if opening else b'CLB1'+secrets.token_bytes(32)
    key=hashlib.pbkdf2_hmac('sha256',password.encode(),header[4:20],600000,64)
    if opening:
        if len(data)<84 or header[:4]!=b'CLB1' or not hmac.compare_digest(hmac.digest(key[32:],data[:-32],'sha256'),data[-32:]):
            raise ValueError('口令错误或文件损坏')
        data=data[36:-32]
    provider=Aes.Create()
    try:
        provider.Key=Array[Byte](key[:32])
        provider.IV=Array[Byte](header[20:])
        transform=provider.CreateDecryptor() if opening else provider.CreateEncryptor()
        try: result=bytes(transform.TransformFinalBlock(Array[Byte](data),0,len(data)))
        finally: transform.Dispose()
    finally: provider.Dispose()
    if opening: return result
    packet=header+result
    return packet+hmac.digest(key[32:],packet,'sha256')

def backup(cfg,password):
    from engine import crypt
    rows=[]
    for original in cfg['profiles']:
        item=original.copy()
        item['secret']=crypt(item.pop('encryptedPortalPassword',''),True)
        rows.append(item)
    return protect(json.dumps(dict(cfg,profiles=rows)).encode(),password)

def restore(app,data,password):
    from engine import crypt,CONFIG,validate_config
    cfg=json.loads(protect(data,password,True))
    for p in cfg['profiles']:
        p['encryptedPortalPassword']=crypt(p.pop('secret'))
    validate_config(cfg)
    tmp=CONFIG.with_suffix('.restore')
    if CONFIG.exists():
        with CONFIG.with_name('before-restore-'+secrets.token_hex(6)+'.bak').open('xb') as fp:
            fp.write(CONFIG.read_bytes())
    tmp.write_text(json.dumps(cfg),'utf8')
    tmp.replace(CONFIG)
    app.cfg=cfg
    app.paused.clear()
    app.attempts.clear()
    app.next_retry=0
    app.config_error=''
    app.s['portalDiscovery']={}

class Usage:
    def __init__(self,path):
        self.path=path
        self.pending={}
        self.last=time.monotonic()
    def add(self,rows):
        day=date.today().isoformat()
        totals=self.pending.setdefault(day,[0,0])
        for row in rows:
            if not row['physical']: continue
            for i,v in enumerate(row['delta'] or (0,0)): totals[i]+=v
        if time.monotonic()-self.last>15: self.flush()
    def flush(self):
        if not self.pending:return
        db=sqlite3.connect(self.path)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,rx INTEGER,tx INTEGER)')
                for day,values in self.pending.items():
                    db.execute('INSERT INTO usage VALUES(?,?,?) ON CONFLICT(day) DO UPDATE SET rx=rx+excluded.rx,tx=tx+excluded.tx',(day,*values))
                db.execute('DELETE FROM usage WHERE day<?',((date.today()-timedelta(days=40)).isoformat(),))
            self.pending.clear()
            self.last=time.monotonic()
        finally: db.close()
    def totals(self):
        today=date.today()
        if not self.path.exists():return []
        db=sqlite3.connect(self.path)
        try:
            return [db.execute('SELECT coalesce(sum(rx),0),coalesce(sum(tx),0) FROM usage WHERE day BETWEEN ? AND ?',
                         (d.isoformat(),today.isoformat())).fetchone()
                    for d in (today,today-timedelta(days=today.weekday()),today.replace(day=1))]
        except sqlite3.OperationalError:return []
        finally: db.close()

def advise(s):
    a=s.get('adapter') or {}
    if s.get('online') is None:return '正在获取检测结果'
    if s['online']:return '外网探测通过，无需修复。若只有个别应用异常，可运行深度诊断排查代理和证书。'
    if not a:return '未检测到活动链路。请确认网线指示灯或 Wi-Fi 开关，并检查校园网络是否已保存。'
    if not a.get('ip') or a['ip'].startswith('169.254.'):return '未获得有效地址。检查 DHCP 是否启用，再运行自查与修复。'
    if s.get('portal'):return '检测到认证入口。请核对登录域名，若出现验证码请在学校页面手动完成。'
    if not a.get('gateway'):return '缺少默认网关。确认自动获取地址，静态配置请联系网管。'
    if s.get('gateway_ok') and not s.get('dns_ok'):return '网关可达但域名解析失败。先自查刷新缓存，再核对学校 DNS 设置。'
    return '外网探测未通过。请深度诊断，核实校园出口和代理。网关可能禁用 ping。'
