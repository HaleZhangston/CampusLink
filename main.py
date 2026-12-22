import subprocess
import sys, os, threading, ctypes, json, time, webbrowser, re
from pathlib import Path
import lifecycle as life
if __name__=='__main__' and getattr(sys,'frozen',False) and not any(
        arg in sys.argv for arg in ('--worker','--check-ui','--rank')):
    sys.exit(life.launch())
life.adapt()
from insights import collect, Ranking, Quality, assess
if __name__=='__main__' and len(sys.argv)==3 and sys.argv[1]=='--rank':
    collect(int(sys.argv[2]))
    sys.exit()
from engine import Engine, ROOT, LOG, log, startup, net
import webview, pystray
from PIL import Image
from traffic import Traffic
from deep_check import diagnose
import extras
usage=extras.Usage(LOG.parent/'usage.sqlite')
traffic=Traffic(None if '--check-ui' in sys.argv else usage)
pause_until=0
wake=threading.Event()
muted=LOG.parent/'notifications.off'
def set_pause(minutes):
    global pause_until
    if minutes not in (-1,0,15,60): raise ValueError('暂停时间无效')
    pause_until=time.time()+minutes*60 if minutes>=0 else 10**12
    wake.set()

quality=Quality()
ranking=Ranking()
floating=threading.Event()
widget_ready=threading.Event()
float_pref=LOG.parent/'speed-widget.enabled'
if float_pref.exists(): floating.set()

def toggle_widget():
    if floating.is_set():
        floating.clear()
        float_pref.unlink(missing_ok=True)
    else:
        float_pref.touch()
        floating.set()

def widget():
    import clr
    clr.AddReference('System.Windows.Forms')
    clr.AddReference('System.Drawing')
    from System.Windows.Forms import DockStyle,Form,FormBorderStyle,Application,Screen,Timer,Label,FormStartPosition,MouseButtons
    from System.Drawing import Color,Font,Point,Size,ContentAlignment
    f=Form()
    f.FormBorderStyle=getattr(FormBorderStyle,'None')
    f.StartPosition=FormStartPosition.Manual
    f.ShowInTaskbar=False
    f.TopMost=True
    f.BackColor=Color.FromArgb(26,45,67)
    f.Opacity=.94
    f.Size=Size(220,38)
    area=Screen.PrimaryScreen.WorkingArea
    f.Location=Point(area.Right-235,area.Bottom-50)
    label=Label()
    label.Dock=DockStyle.Fill
    label.Font=Font('Microsoft YaHei UI',9.)
    label.ForeColor=Color.White
    label.TextAlign=ContentAlignment.MiddleCenter
    f.Controls.Add(label)
    def drag(sender,e):
        if e.Button==MouseButtons.Right: toggle_widget()
        elif e.Button==MouseButtons.Left:
            ctypes.windll.user32.ReleaseCapture()
            ctypes.windll.user32.SendMessageW(ctypes.c_void_p(f.Handle.ToInt64()),161,2,0)
    label.MouseDown+=drag
    def fmt(n):
        return f'{n/1048576:.1f} MiB/s' if n>=1048576 else f'{n/1024:.1f} KiB/s'
    def update(*args):
        if stop.is_set(): Application.ExitThread();return
        if not floating.is_set():
            if f.Visible:f.Hide()
            return
        name=engine.s.get('adapter',{}).get('name')
        rates=next((r['history'][-1] for r in traffic.snapshot['rows'] if r['name']==name),None)
        label.Text='↓ '+fmt(rates[0])+'   ↑ '+fmt(rates[1]) if rates else '等待网络连接'
        if not f.Visible:f.Show()
        if test and rates and f.Visible: widget_ready.set()
    if test:
        f.Opacity=0
        floating.set()
    timer=Timer()
    timer.Interval=1000
    timer.Tick+=update
    timer.Start()
    Application.Run()


stop=threading.Event()
engine=Engine()
test='--check-ui' in sys.argv

def monitor():
    previous=None
    rejected=False
    while not stop.is_set():
        try:
            if time.time()>=pause_until:
                engine.check(readonly=test)
                online=engine.s.get('online')
                failed=bool(engine.paused)
                if not test and not muted.exists():
                    if failed and not rejected: tray.notify('自动认证暂停，请核对账号或验证码','校园连接')
                    elif online is not None and online!=previous and (previous is not None or not online):
                        tray.notify('网络已恢复' if online else '外网探测失败，请查看故障分析','校园连接')
                if online is not None: previous=online
                rejected=failed
        except Exception as exc: log('自查异常，下轮重试 '+type(exc).__name__)
        if test: return
        wake.wait(15)
        wake.clear()

def show():
    window.show()
    window.restore()

def quit_app():
    ranking.close()
    stop.set()
    tray.stop()
    window.destroy()

def scan():
    output=net.run('netsh','wlan','show','networks','mode=bssid')
    names={p['ssid'] for p in engine.cfg['profiles']}
    rows=[]
    for chunk in re.split(r'(?m)^\s*SSID \d+\s*:\s*',output)[1:]:
        name=chunk.splitlines()[0].strip()
        if name: rows.append(dict(ssid=name,signal=max([int(n) for n in re.findall(r'(\d+)%',chunk)] or [0]),campus=name in names,connected=name==engine.s['ssid']))
    engine.s['networks']=rows

class Api:
    update=None
    def metrics(self):
        return dict(traffic.snapshot,health=assess(engine.s,quality.values),ranking=ranking.read(),floating=floating.is_set())


    def call(self,d):
        cmd=d['command']
        result=dict(ok=True,message='')
        try:
            if test and cmd not in ('state','ready','logs','deep','about'): raise ValueError('测试模式为只读')
            if cmd=='pause':
                set_pause(d['minutes'])
                result.update(message='本次守护设置已更新')
            elif cmd=='notify':
                if d['enabled']: muted.unlink(missing_ok=True)
                else: muted.touch()
            elif cmd in ('backup','restore'):
                opening=cmd=='restore'
                files=window.create_file_dialog(webview.FileDialog.OPEN if opening else webview.FileDialog.FOLDER)
                if files:
                    if not engine.lock.acquire(False): raise ValueError('正在自查，请稍后重试')
                    try:
                        path=Path(files[0])
                        if opening:
                            if path.suffix.lower()!='.clb' or path.stat().st_size>4194304: raise ValueError('请选择有效的 .clb 备份文件')
                            extras.restore(engine,path.read_bytes(),d['passphrase'])
                            result.update(message='已恢复，请重新打开账号与设置',restored=True)
                        else:
                            if engine.config_error: raise ValueError('当前资料不可读')
                            data=extras.backup(engine.cfg,d['passphrase'])
                            with (path/time.strftime('CampusLink-%Y%m%d-%H%M%S.clb')).open('xb') as f: f.write(data)
                            result.update(message='已保存加密备份，请妥善保管')
                    finally: engine.lock.release()
            elif cmd=='about':
                result.update(version=life.VERSION,repo=life.current(),first=not test and not life.GUIDE.exists() and '--silent' not in sys.argv)
            elif cmd=='welcomed':
                life.GUIDE.touch()
            elif cmd=='credits':
                base=Path(sys.executable).parent if getattr(sys,'frozen',False) else ROOT
                subprocess.Popen(['notepad.exe',str(base/('LICENSE' if d.get('mit') else 'THIRD_PARTY_NOTICES.md'))])
            elif cmd=='export':
                folders=window.create_file_dialog(webview.FileDialog.FOLDER)
                if folders:
                    name=time.strftime('CampusLink-%Y%m%d-%H%M%S.zip')
                    life.export(Path(folders[0])/name,engine.state())
                    result.update(message='已导出 '+name)
            elif cmd=='channel':
                repo=d['repo'].strip()
                if repo: life.CHANNEL.write_text(life.repository(repo),'utf8')
                else: life.CHANNEL.unlink(missing_ok=True)
                self.update=None
                result.update(message='已开启每日检查' if repo else '已关闭自动检查')
            elif cmd=='updates':
                self.update=None
                update=life.check(life.current())
                if update.get('repo')==life.current(): self.update=update
                result.update(message=update['message'],available=bool(self.update))
            elif cmd=='download':
                update=self.update
                if not update or update['repo']!=life.current(): raise ValueError('请重新检查版本')
                path=life.download(update)
                subprocess.Popen(['explorer.exe','/select,',str(path)])
                result.update(message='校验通过，请退出托盘后运行选中的安装包')
            elif cmd=='widget': toggle_widget()
            elif cmd=='rank': ranking.start()
            elif cmd=='rankStop': ranking.close()
            elif cmd=='deep':
                result['checks']=diagnose(engine.s.get('adapter',{}).get('gateway'))
            elif cmd=='close': window.hide()
            elif cmd=='minimize': window.minimize()
            elif cmd=='maximize': window.toggle_fullscreen()
            elif cmd=='save':
                with engine.lock: result.update(profileId=engine.save(d),message='资料已加密保存')
            elif cmd=='autostart':
                if startup(d['enabled'])!=d['enabled']: raise ValueError('启动设置失败')
                result.update(message='已更新登录后启动设置')
            elif cmd=='connect':
                if engine.lock.locked(): raise ValueError('自查进行中，请稍后重试')
                result.update(message=engine.check(True),ok=bool(engine.s['online']))
            elif cmd=='scan':
                scan()
                result.update(message=engine.check(True,True))
            elif cmd=='logs':
                result['lines']=LOG.read_text('utf8').splitlines()[-80:][::-1]
                if not test: result['report']=engine.history.report()
            elif cmd=='openLog': os.startfile(LOG)
            elif cmd in ('portal','openPortal','copyPortal','discover'):
                if cmd=='discover':
                    if engine.lock.locked(): raise ValueError('自查进行中，请稍后重试')
                    engine.check(True,True)
                url=engine.s['portalDiscovery'].get('url','')
                if not net.safe(url): raise ValueError('未找到登录地址，请接入校园网后重试')
                if cmd=='copyPortal':
                    window.evaluate_js("navigator.clipboard.writeText("+json.dumps(url)+").then(()=>true)")
                    result['message']='已复制登录地址'
                elif cmd=='discover': result.update(portalUrl=url,message='已识别登录地址')
                else:
                    webbrowser.open(url)
                    result['message']='已打开登录页'
        except ValueError as e: result.update(ok=False,message=str(e))
        except Exception as e:
            log('操作失败 '+type(e).__name__)
            result.update(ok=False,message='操作失败，请查看运行记录')
        result['state']=engine.state()
        result['state'].update(paused=pause_until>time.time(),until=pause_until,notify=not muted.exists(),
                               advice=extras.advise(engine.s),usage=usage.totals() if not test else [])
        return result

def ready():
    threading.Thread(target=traffic.watch,args=(stop,),daemon=True).start()
    threading.Thread(target=quality.watch,args=(engine,stop),daemon=True).start()
    threading.Thread(target=monitor,daemon=True).start()
    threading.Thread(target=widget,daemon=True).start()
    if not test:
        tray.run_detached()
        log('Python 托盘守护已启动')
        try: scan()
        except Exception as exc: log('无线扫描失败 '+type(exc).__name__)
        while not stop.wait(.5):
            if ctypes.windll.kernel32.WaitForSingleObject(show_event,0)==0:
                try: show()
                except Exception as exc: log('显示窗口失败 '+type(exc).__name__)
    else:
        try:
            for _ in range(45):
                window.evaluate_js("send('state');readTraffic();true")
                time.sleep(1)
                info=window.evaluate_js("({ready:!!state,detail:document.getElementById('diagnosis').innerText,profiles:state?.profiles.length,online:state?.online,overflow:document.documentElement.scrollWidth>innerWidth})")
                if info['ready'] and info['online'] is not None: break
            info['online']=engine.s['online']
            window.evaluate_js("navigate('monitor')")
            for width,height in [(1100,750),(840,620)]:
                window.resize(width,height)
                time.sleep(2)
                window.evaluate_js("readTraffic();true")
                time.sleep(.5)
                info[str(width)]=window.evaluate_js("({rows:document.querySelectorAll('#interfaces button').length,checks:document.querySelectorAll('#checks li').length,rate:document.getElementById('rx').innerText,plot:document.getElementById('rxLine').getAttribute('d')?.length,overflow:document.getElementById('monitor').scrollWidth>document.getElementById('monitor').clientWidth+1})")
            window.evaluate_js("deepTest();true")
            for _ in range(20):
                time.sleep(1)
                info['deep']=window.evaluate_js("document.querySelectorAll('#extended dd').length")
                if info['deep']: break
            info['widget']=widget_ready.is_set()
            for tab in ('profiles','activity','overview'):
                window.evaluate_js("navigate('"+tab+"');true")
                time.sleep(.5)
                info[tab]=window.evaluate_js("page==='"+tab+"' && !$('"+tab+"').hidden && !$('password').value")
            info['cleanHome']=window.evaluate_js("!$('overview').querySelector('#score') && !!$('monitor').querySelector('#score')")
            time.sleep(1)
            info['health']=window.evaluate_js("({score:$('score').textContent,samples:$('samples').textContent,overflow:$('overview').scrollWidth>$('overview').clientWidth+1,nav:document.querySelector('.sidebar').scrollHeight>document.querySelector('.sidebar').clientHeight+1})")
            window.evaluate_js("navigate('ranking');true")
            time.sleep(1)
            if '--verify-rank' in sys.argv:
                ranking.start()
                for _ in range(14):
                    time.sleep(1)
                    info['count']=window.evaluate_js("$('rankBody').children.length")
                    if info['count']: break
                ranking.close()
            info['rank']=window.evaluate_js("$('rankState').textContent")
            Path(sys.argv[-1]).write_text(json.dumps(info),'utf8')
        finally:
            ranking.close()
            stop.set()
            window.destroy()

if __name__=='__main__':
    k=ctypes.windll.kernel32
    k.CreateEventW.restype=ctypes.c_void_p
    show_event=ctypes.c_void_p(k.CreateEventW(None,False,False,'Local\\CampusLinkPython.Show'+str(test)))
    if k.GetLastError()==183:
        if '--silent' not in sys.argv: k.SetEvent(show_event)
        sys.exit()
    tray=pystray.Icon('CampusLinkPython',Image.open(ROOT/'app-icon.ico'),'校园连接 · Python 网络自查',pystray.Menu(
        pystray.MenuItem('暂停 15 分钟',lambda:set_pause(15)),pystray.MenuItem('恢复守护',lambda:set_pause(0)),
        pystray.MenuItem('打开校园连接',show,default=True),
        pystray.MenuItem('网络自查与修复',lambda:threading.Thread(target=engine.check,args=(True,),daemon=True).start()),
        pystray.MenuItem('网速悬浮窗',toggle_widget,checked=lambda item:floating.is_set()),
        pystray.MenuItem('查看运行记录',lambda:os.startfile(LOG)),pystray.MenuItem('退出',quit_app)))
    window=webview.create_window('校园网智能认证与网络故障自愈系统 · Python',html=(ROOT/'index.html').read_text('utf8').replace('<!--MONITOR-->',(ROOT/'monitor.html').read_text('utf8')).replace('//METRICS',(ROOT/'monitor.js').read_text('utf8')),js_api=Api(),width=1100,height=750,min_size=(840,620),frameless=True,easy_drag=False,hidden=test or '--silent' in sys.argv)
    def closing():
        if test or stop.is_set(): return True
        window.hide()
        return False
    window.events.closing+=closing
    webview.start(ready,gui='edgechromium',icon=str(ROOT/'app-icon.ico'))
