from pathlib import Path
import json, os, re, subprocess, sys, time, zipfile
from datetime import datetime, timezone
VERSION = '0.9.10'
DATA = Path(os.environ['LOCALAPPDATA']) / 'CampusLinkPython'
CHANNEL = DATA / 'updates.txt'
GUIDE = DATA / 'welcome.done'
CRASH = DATA / 'recovery.json'

def supervise(run, sleep=time.sleep):
    for attempt in range(3):
        code = run()
        if not code:
            return 0
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            CRASH.write_text(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                             exit=int(code), attempt=attempt+1)), 'utf8')
        except OSError:
            pass
        if attempt < 2:
            sleep(3 * (attempt+1))
    return 1

def launch():
    import ctypes
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    handle = k.CreateMutexW(None, False, 'Local\\CampusLinkPython.Running')
    return supervise(lambda: subprocess.call([sys.executable, '--worker', *sys.argv[1:]]))

def adapt():
    # Only pywebview uses this decorator. Resolve its attributes via PEP 562.
    import types
    shim = types.ModuleType('proxy_tools')
    def module_property(getter):
        module = sys.modules[getter.__module__]
        class Dynamic(type(module)):
            pass
        setattr(Dynamic, getter.__name__, property(lambda self: getter()))
        module.__class__ = Dynamic
        return getter
    shim.module_property = module_property
    sys.modules['proxy_tools'] = shim

def repository(value):
    value = value.strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}',value):
        raise ValueError('请填写 GitHub 用户名/仓库名')
    return value

def current():
    return repository(CHANNEL.read_text('utf8')) if CHANNEL.exists() else ''

def newer(tag):
    if not re.fullmatch(r'v[0-9]{1,5}(\.[0-9]{1,5}){2}',tag):
        raise ValueError('未找到标准的稳定版本号')
    return tuple(map(int,tag[1:].split('.'))) > tuple(map(int,VERSION.split('.')))

def check(repo):
    import requests
    repo = repository(repo)
    with requests.Session() as client:
        client.trust_env = False
        response = client.get('https://api.github.com/repos/'+repo+'/releases/latest',
                              timeout=(4,10),allow_redirects=False)
        if response.status_code != 200:
            raise ValueError('暂时无法获取正式版，请检查仓库和网络')
        release = response.json()
        tag = release['tag_name']
        if release.get('draft') or release.get('prerelease') or not newer(tag):
            return dict(message='当前已是最新稳定版')
        asset = 'CampusLink-'+tag[1:]+'-Setup.exe'
        for item in release['assets']:
            digest = item.get('digest') or ''
            if item['name']==asset and re.fullmatch('sha256:[0-9a-f]{64}',digest):
                return dict(message='发现新版本 '+tag, tag=tag, digest=digest[7:], repo=repo)
        raise ValueError('新版尚缺安装包或校验信息')

def download(update):
    import hashlib, requests, tempfile
    tag = update['tag']
    name = 'CampusLink-'+tag[1:]+'-Setup.exe'
    url = 'https://github.com/'+repository(update['repo'])+'/releases/download/'+tag+'/'+name
    from urllib.parse import urlsplit
    with requests.Session() as client:
        client.trust_env=False
        for _ in range(4):
            parsed=urlsplit(url)
            if parsed.scheme!='https' or parsed.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                raise ValueError('更新地址不受信任')
            with client.get(url,stream=True,allow_redirects=False,timeout=(5,20)) as r:
                if r.is_redirect:
                    url=r.headers['Location']
                    continue
                if r.status_code!=200:
                    break
                path=Path(tempfile.mkdtemp(prefix='CampusLink-'))/name
                digest=hashlib.sha256()
                try:
                    with path.open('xb') as out:
                        for chunk in r.iter_content(262144):
                            out.write(chunk)
                            digest.update(chunk)
                            if out.tell()>400*1024**2:
                                raise ValueError('安装包过大')
                    if digest.hexdigest()!=update['digest']:
                        raise ValueError('安装包校验失败')
                    return path
                except Exception:
                    path.unlink(missing_ok=True)
                    raise
    raise ValueError('下载未完成')

def export(path,state):
    report=dict(version=VERSION,windows=sys.getwindowsversion().build,
                online=bool(state.get('online')),profiles=len(state.get('profiles',[])),
                startup=bool(state.get('autoStart')),configurationError=bool(state.get('configError')))
    if CRASH.exists():
        try:
            crash=json.loads(CRASH.read_text('utf8'))
            report.update(exitCode=int(crash['exit']),attempt=int(crash['attempt']))
        except (ValueError,TypeError,KeyError):
            pass
    with zipfile.ZipFile(path,'x') as archive:
        archive.writestr('diagnostics.json',json.dumps(report,indent=2))
