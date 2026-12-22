import re
from history_report import History
import ctypes as c, base64, json, os, sys, uuid, threading, logging, time, webbrowser, winreg
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlsplit
import network_check as net
from enable_radio import enable_radio
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ['LOCALAPPDATA'])/'CampusLinkPython'
DATA.mkdir(parents=True,exist_ok=True)
CONFIG=DATA/'settings.json'
LOG=DATA/'activity.log'
handler=RotatingFileHandler(LOG,maxBytes=512000,backupCount=3,encoding='utf8')
logging.basicConfig(handlers=[handler],level=logging.INFO,format='%(asctime)s  %(message)s',datefmt='%Y-%m-%d %H:%M:%S')
def log(message):
    # Keep network addresses out of exported support logs.
    logging.info(re.sub(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])','[IP]',message))

class Blob(c.Structure):
    _fields_=[('size',c.c_uint),('data',c.c_void_p)]

def crypt(value,decode=False):
    if not value: return ''
    raw=base64.b64decode(value) if decode else value.encode()
    buf=c.create_string_buffer(raw)
    src=Blob(len(raw),c.addressof(buf))
    dst=Blob()
    fn=c.windll.crypt32.CryptUnprotectData if decode else c.windll.crypt32.CryptProtectData
    if not fn(c.byref(src),None,None,None,None,1,c.byref(dst)): raise ValueError('Windows 无法处理保存的密码')
    try:
        result=c.string_at(dst.data,dst.size)
        return result.decode() if decode else base64.b64encode(result).decode()
    finally: c.windll.kernel32.LocalFree(c.c_void_p(dst.data))

def load():
    if CONFIG.exists(): return json.loads(CONFIG.read_text('utf-8-sig'))
    old=DATA.parent/'CampusNetAutoLogin'/'config.json'
    cfg=json.loads(old.read_text('utf-8-sig')) if old.exists() else {}
    profiles=[]
    for item in cfg.get('Networks',[]):
        p={k[0].lower()+k[1:]:v for k,v in item.items() if k not in ('PortalUsername','EncryptedWifiPassword')}
        p['username']=item.get('PortalUsername','')
        p['id']=p.get('id') or 'legacy:'+p['ssid']
        if 'msftconnecttest.com' in p.get('portalUrl',''): p['portalUrl']=''
        profiles.append(p)
    return dict(profiles=profiles,preferred=cfg.get('PreferredWiredProfileId',''),autoSubmit=cfg.get('AutoSubmit',True))

def choose(cfg,wired,ssid):
    rows=[p for p in cfg['profiles'] if p.get('autoConnect',True) and
          (p.get('useForWired',True) if wired else ssid and p.get('ssid')==ssid)]
    if wired:
        for p in rows:
            if p['id']==cfg['preferred']: return p
    if len({(p.get('schoolName'),p.get('portalUrl'),p.get('username')) for p in rows})==1:
        return min(rows,key=lambda p:p.get('priority',10))

def origin(url):
    u=urlsplit(url)
    if not net.safe(url): return ''
    host='['+u.hostname+']' if ':' in u.hostname else u.hostname
    return u.scheme+'://'+host+(':'+str(u.port) if u.port and u.port!={'http':80,'https':443}[u.scheme] else '')

def authenticate(p):
    url=p['portalUrl']
    if not net.safe(url): return '登录地址未确认'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,args=['--no-proxy-server'])
        try:
            page=browser.new_page()
            page.set_default_timeout(8000)
            page.goto(url,wait_until='domcontentloaded')
            for _ in range(6):
                page.wait_for_timeout(700)
                if origin(page.url)!=origin(url): return '登录域名发生变化，请重新确认'
                result=json.loads(page.evaluate((ROOT/'login.js').read_text('utf8'),dict(
                    username=p['username'],password=crypt(p['encryptedPortalPassword'],True),
                    autoSubmit=True,origin=origin(url),custom={k:p.get(v,'') for k,v in
                    [('user','usernameSelector'),('pass','passwordSelector'),('submit','submitSelector')]})))
                status=result['status']
                if status!='fields-not-found': break
            if status=='submitted':
                page.wait_for_timeout(3000)
                text=page.locator('body').inner_text()
                if any(x in text for x in ['密码错误','账号不存在','认证失败','密码不正确']): return '账号或密码被拒绝'
                if '系统繁忙' in text: return '服务器繁忙'
                return '已提交认证'
            return {'captcha-required':'需要验证码','server-busy':'服务器繁忙','login-rejected':'账号或密码被拒绝'}.get(status,'需手动检查登录页面')
        finally: browser.close()

def startup(enable=None):
    path=r'Software\Microsoft\Windows\CurrentVersion\Run'
    try:
        key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,path,0,
                           winreg.KEY_READ | (winreg.KEY_SET_VALUE if enable is not None else 0))
    except FileNotFoundError:
        if enable is not True: return False
        key=winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_READ|winreg.KEY_SET_VALUE)
    with key:
        if enable is True:
            command='"'+sys.executable+'"'+('' if getattr(sys,'frozen',False) else ' "'+str(ROOT/'main.py')+'"')
            winreg.SetValueEx(key,'CampusLinkPython',0,winreg.REG_SZ,command+' --silent')
        if enable is False:
            try: winreg.DeleteValue(key,'CampusLinkPython')
            except FileNotFoundError: pass
        try: return bool(winreg.QueryValueEx(key,'CampusLinkPython')[0])
        except FileNotFoundError: return False

def validate_config(cfg):
    if not isinstance(cfg,dict) or not isinstance(cfg.get('profiles'),list) or not isinstance(cfg.get('autoSubmit'),bool) or not isinstance(cfg.get('preferred'),str):
        raise ValueError()
    ids=set()
    for profile in cfg['profiles']:
        if not isinstance(profile,dict) or not isinstance(profile.get('id'),str) or not profile['id'] or profile['id'] in ids: raise ValueError()
        ids.add(profile['id'])
        if any(not isinstance(profile.get(k,''),str) for k in ('ssid','username','portalUrl','schoolName','encryptedPortalPassword','displayName','authenticationMode','usernameSelector','passwordSelector','submitSelector')): raise ValueError()
        if any(not isinstance(profile.get(k,True),bool) for k in ('autoConnect','useForWired')) or type(profile.get('priority',10))!=int: raise ValueError()
        if profile.get('portalUrl') and not net.safe(profile['portalUrl']): raise ValueError()

class Engine:
    def __init__(self):
        self.config_error=''
        try:
            cfg=load()
            validate_config(cfg)
            self.cfg=cfg
        except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError):
            self.cfg=dict(profiles=[],preferred='',autoSubmit=False)
            self.config_error='资料文件损坏或不可读，已暂停保存与认证。请检查设置文件后重启。'
            log(self.config_error)
        self.lock=threading.Lock()
        self.next_retry=0
        self.attempts={}
        self.failures=0
        self.local_retry=0
        self.paused=set()
        self.history=History(DATA/'quality.sqlite')
        self.s=dict(online=None,wired=False,ssid='',status='正在自查网络…',detail='正在读取本机网络状态',networks=[],updated='—',portalDiscovery={})
    def state(self):
        cfg=self.cfg
        wired=choose(cfg,True,'') or {}
        profiles=[{**{k:v for k,v in p.items() if k in ('id','ssid','schoolName','displayName','priority','username','portalUrl','authenticationMode','usernameSelector','passwordSelector','submitSelector','autoConnect','useForWired')},
            'hasPassword':bool(p.get('encryptedPortalPassword')),'wiredDefault':p['id']==wired.get('id')} for p in cfg['profiles']]
        return dict(self.s,configError=self.config_error,profiles=profiles,autoStart=startup(),autoSubmit=cfg['autoSubmit'],
                    wiredProfileId=wired.get('id',''),busy=self.lock.locked())
    def save(self,d):
        if self.config_error: raise ValueError(self.config_error)
        old=next((p for p in self.cfg['profiles'] if p['id']==d['profileId']),{})
        if d['profileId'] and not old: raise ValueError('资料已变化，请刷新后重试')
        if type(d['priority'])!=int or not 1<=d['priority']<=999: raise ValueError('优先级必须为 1 至 999')
        if d['authenticationMode'] not in ('manual','web-form'): raise ValueError('认证模式无效')
        p={k:d[k] for k in ('schoolName','displayName','ssid','username','priority','autoConnect','useForWired','authenticationMode','usernameSelector','passwordSelector','submitSelector','portalUrl')}
        p['schoolName']=p['schoolName'] or old.get('schoolName') or '我的学校'
        p['id']=old.get('id') or uuid.uuid4().hex
        if p['portalUrl'] and not net.safe(p['portalUrl']): raise ValueError('请检查登录网址')
        if len(p['ssid'].encode())>32 or any(ord(ch)<32 for ch in p['ssid']): raise ValueError('Wi-Fi 名称无效')
        if d.get('wifiPassword'): raise ValueError('请先通过 Windows 保存 Wi-Fi 密码')
        if not d['password'] and old.get('encryptedPortalPassword') and (old.get('portalUrl')!=p['portalUrl'] or old.get('username')!=p['username']):
            raise ValueError('更换账号或登录地址时，请重新填写密码')
        p['encryptedPortalPassword']=crypt(d['password']) or old.get('encryptedPortalPassword','')
        if p['authenticationMode']!='manual' and not (p['username'] and p['encryptedPortalPassword']): raise ValueError('请填写账号密码')
        pref=self.cfg['preferred']
        cfg=dict(profiles=[x for x in self.cfg['profiles'] if x['id']!=p['id']]+[p],
                 preferred=p['id'] if d['wiredDefault'] else '' if pref==p['id'] else pref,autoSubmit=d['autoSubmit'])
        tmp=CONFIG.with_suffix('.tmp')
        try:
            with tmp.open('w',encoding='utf8') as stream:
                json.dump(cfg,stream,ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            tmp.replace(CONFIG)
        finally:
            tmp.unlink(missing_ok=True)
        self.cfg=cfg
        self.s['portalDiscovery']={}
        self.attempts.pop(p['id'],None)
        self.paused.discard(p['id'])
        self.next_retry=0
        return p['id']
    def stage(self,text):
        if text.startswith('第 '): self.steps.append(text)
        self.s['repair']=text
        log(text)

    def check(self,manual=False,readonly=False):
        if not self.lock.acquire(False): return '正在自查，请稍候'
        initial={}
        self.steps=[]
        try:
            r=net.inspect()
            initial=r.copy()
            if self.s.get('adapter')!=r['adapter'] or self.s['ssid']!=r['ssid']:
                log('网络切换，重新检测链路与登录入口')
                self.s['portalDiscovery']={}
                self.next_retry=0
            self.s.update(r,updated=time.strftime('%H:%M:%S'))
            p=choose(self.cfg,r['wired'],r['ssid'])
            saved=(p or {}).get('portalUrl','')
            self.failures=self.attempts.get((p or {}).get('id'),0)
            url=r['portal']
            if not url and saved and (manual or (not r['online'] and r['adapter'].get('gateway') and r.get('dns_ok',True))):
                url=net.probe(saved)[1]
            elif not url and r['online']: url=self.s['portalDiscovery'].get('url','')
            self.s['portalDiscovery']=dict(url=url,found=bool(url),method='网络跳转' if r['portal'] else '已保存地址' if url else '',message='已识别登录页面' if url else '暂未发现登录跳转')
            if manual or not r['online'] or r['status']!=getattr(self,'previous',''): log(r['status']+' | '+r['detail'])
            self.previous=r['status']
            if r['online']:
                self.s['repair']='网络正常，无需修复' if not self.s.get('last_fix') else self.s['last_fix']
                self.failures=0
                if p: self.attempts.pop(p['id'],None)
                self.next_retry=0
                return r['status']
            self.s['last_fix']=''
            self.s['repair']=r['status']
            if readonly or (not manual and time.monotonic()<self.next_retry): return r['status']
            self.next_retry=time.monotonic()+min(600,30*2**min(self.failures,5))
            action=''
            if not r['wired'] and not r['ssid']:
                targets=sorted([x for x in self.cfg['profiles'] if x.get('ssid') and x.get('autoConnect',True)],key=lambda x:x.get('priority',10))
                if targets:
                    self.stage('第 1 级 · 检查无线开关并重连校园网')
                    try:
                        if enable_radio():
                            log('有线不可用，已开启 Wi-Fi')
                            time.sleep(3)
                    except (OSError,RuntimeError): log('无线开关不可用，尝试已有连接')
                    for item in targets:
                        adapter,current=net.links()
                        if current or adapter.get('wired'):
                            action='检测到网络已切换'
                            break
                        ssid=item['ssid']
                        if net.run('netsh','wlan','connect','name='+ssid):
                            log('请求重连已保存的校园 Wi-Fi')
                            time.sleep(5)
                            if net.links()[1]:
                                action='Wi-Fi 已连接'
                                break
                    if not action: action='未连上已保存的校园 Wi-Fi，请检查信号或硬件开关'
                    self.next_retry=time.monotonic()+30
            elif not r['portal'] and (manual or time.monotonic()>=self.local_retry):
                if r.get('dns_ok') is False or not r['adapter'].get('gateway'):
                    self.stage('第 2 级 · 检查地址租约和 DNS 缓存')
                action=net.repair_local(r)
                if action: self.local_retry=time.monotonic()+300
            if action:
                log(action)
                r=net.inspect()
                self.s.update(r,status=action+'。复查结果为'+r['status'])
                log(self.s['status'])
                self.s['repair']=self.s['status']
                if r['online']:
                    self.s['last_fix']=time.strftime('%H:%M')+' · '+self.s['status']
                    return self.s['status']
                if not r['portal'] and r['adapter'] and (not r.get('dns_ok',True) or not r['adapter'].get('gateway')) and time.monotonic()>=self.local_retry:
                    self.stage('第 2 级 · 重连后尝试恢复地址与解析')
                    local=net.repair_local(r)
                    if local:
                        self.local_retry=time.monotonic()+300
                        r=net.inspect()
                        self.s.update(r,status=local+'。复查结果为'+r['status'])
                        self.stage(self.s['status'])
                if r['online'] or not r['portal']: return self.s['status']
                p=choose(self.cfg,r['wired'],r['ssid'])
                saved=(p or {}).get('portalUrl','')
                url=r['portal']
                action=''
            if not r['portal'] and (not r.get('dns_ok',True) or not r['adapter'].get('gateway')):
                return self.s['status']
            if p and net.safe(url) and net.safe(saved) and origin(url)==origin(saved) and self.cfg['autoSubmit'] and p.get('authenticationMode')!='manual' and p.get('encryptedPortalPassword'):
                if p['id'] in self.paused and not manual: action='已暂停认证，请核对账号或验证码'
                else:
                    self.stage('第 3 级 · 在已确认的学校入口重新认证')
                    try: action=authenticate(p)
                    except Exception as exc:
                        log('认证组件异常 '+type(exc).__name__)
                        action='认证组件异常，请检查 Edge 与保存的凭据'
                    self.failures=self.attempts.get(p['id'],0)+1
                    self.attempts[p['id']]=self.failures
                    if action not in ('服务器繁忙','已提交认证'): self.paused.add(p['id'])
            elif url: action='请核对并保存学校登录入口，或打开页面手动认证'
            if action:
                log(action)
                restored=net.inspect()
                self.s.update(restored,status=action+'。复查结果为'+restored['status'])
                self.stage(self.s['status'])
                if restored['online']:
                    self.s['last_fix']=time.strftime('%H:%M')+' · '+self.s['status']
                    if p:
                        self.attempts.pop(p['id'],None)
                        self.paused.discard(p['id'])
                    self.next_retry=0
                elif p and self.attempts.get(p['id'],0)>=3:
                    self.paused.add(p['id'])
                    self.s['repair']='连续三次未恢复，已暂停自动提交，请核对账号和入口'
            elif not r['online']:
                self.s['repair']=r['status']+'。请运行深度诊断，检查代理、证书或校园出口。'
            return self.s['status']
        except Exception as exc:
            self.s.update(status='自查未完成，请查看运行记录',online=None,detail='检测异常，等待重试',portalDiscovery={},adapter={},ssid='',wired=False,portal='',repair='等待下轮检测')
            log('自查异常 '+type(exc).__name__)
            return self.s['status']
        finally:
            try:
                if not readonly and initial: self.history.record(initial,self.s,self.steps,manual)
            except Exception as exc: log('报告写入失败 '+type(exc).__name__)
            finally: self.lock.release()
