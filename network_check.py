import os, sys, json, time, re, socket, subprocess, html, logging, threading
from pathlib import Path
from urllib.parse import urlsplit, urljoin, unquote
from concurrent.futures import ThreadPoolExecutor
import requests

PROBES={'http://www.msftconnecttest.com/connecttest.txt':'Microsoft Connect Test',
        'http://www.msftncsi.com/ncsi.txt':'Microsoft NCSI'}

def run(*args):
    p=subprocess.run(args, capture_output=True, timeout=12, creationflags=subprocess.CREATE_NO_WINDOW)
    return p.stdout.decode('mbcs' if args[0]=='netsh' else 'utf8','replace') if not p.returncode else ''

def ps(code):
    return run('powershell.exe','-NoProfile','-NonInteractive','-Command',
               '[Console]::OutputEncoding=[Text.Encoding]::UTF8;'+code)

def slow_links():
    data=ps("""$a=Get-NetAdapter -Physical | Where-Object Status -eq Up
    foreach($n in $a){
      $ip=Get-NetIPConfiguration -InterfaceIndex $n.ifIndex
      [pscustomobject]@{wired=($n.InterfaceType -eq 6);name=$n.Name;gateway=[string]($ip.IPv4DefaultGateway.NextHop | Select-Object -First 1);ip=[string]($ip.IPv4Address.IPAddress | Select-Object -First 1)} | ConvertTo-Json -Compress
    }
    'END'""")
    if 'END' not in data: raise RuntimeError('网卡读取失败')
    adapters=[json.loads(x) for x in data.splitlines() if x.startswith('{')]
    wlan=run('netsh','wlan','show','interfaces')
    ssid=re.search(r'(?im)^\s*SSID\s*:\s*(.+)$',wlan)
    return max(adapters,key=lambda a:(bool(a['gateway']),a['wired']),default={}),ssid[1].strip() if ssid else ''

def links():
    try:
        raw=ps("""foreach($n in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()){
          if($n.OperationalStatus -ne 'Up' -or $n.NetworkInterfaceType -notin 'Wireless80211','Ethernet' -or $n.Description -match 'Virtual|Hyper-V|VMware|TAP-|VPN|TUNNEL|Loopback|Docker|WSL'){continue}
          $p=$n.GetIPProperties()
          $ip=$p.UnicastAddresses | Where-Object {$_.Address.AddressFamily -eq 'InterNetwork'} | Select-Object -First 1
          $gw=$p.GatewayAddresses | Where-Object {$_.Address.AddressFamily -eq 'InterNetwork'} | Select-Object -First 1
          [pscustomobject]@{wired=($n.NetworkInterfaceType -eq 'Ethernet');name=$n.Name;gateway=[string]$gw.Address;ip=[string]$ip.Address;dns=@($p.DnsAddresses | ForEach-Object {$_.ToString()});dhcp=$p.GetIPv4Properties().IsDhcpEnabled} | ConvertTo-Json -Compress
        }
        'END'""")
        if 'END' not in raw: raise RuntimeError()
        rows=[json.loads(line) for line in raw.splitlines() if line.startswith('{')]
        a=max(rows,key=lambda x:(bool(x['gateway']),x['wired']),default={})
        wlan=run('netsh','wlan','show','interfaces')
        m=re.search(r'(?im)^\s*SSID\s*:\s*(.+)$',wlan)
        return a,m[1].strip() if m else ''
    except (subprocess.TimeoutExpired,ValueError,RuntimeError):
        logging.warning('快速网卡检测失败，切换到备用检测')
        return slow_links()

def repair_local(r):
    a=r['adapter']
    if not a or r['online'] or r['portal']: return ''
    if a.get('dhcp') and (not a['ip'] or a['ip'].startswith('169.254.') or not a['gateway']):
        if not a['name'] or any(ch in a['name'] for ch in '*?/'): return ''
        args=['ipconfig.exe','/renew',a['name']]
        label='请求当前网卡续租 DHCP 地址'
    elif r.get('gateway_ok') and r.get('dns_ok') is False:
        args=['ipconfig.exe','/flushdns']
        label='刷新 DNS 缓存'
    else: return ''
    try:
        result=subprocess.run(args,capture_output=True,timeout=18,creationflags=subprocess.CREATE_NO_WINDOW)
        return label+('已执行' if not result.returncode else '失败，请检查权限与网络配置')
    except subprocess.TimeoutExpired: return label+'超时'

def safe(url):
    try:
        if not isinstance(url,str) or len(url)>4096 or re.search(r'[\x00-\x20\\]',url): return False
        u=urlsplit(url)
        return bool(u.hostname and u.scheme in ('http','https') and u.username is None and
                    not re.search(r'logout|logoff|disconnect|signout|[?&#;](?:pwd|password|user_password|passwd|upass)=',unquote(url),re.I) and u.port!=0)
    except ValueError: return False

def trace(url):
    with requests.Session() as client:
        client.trust_env=False
        seen=set()
        deadline=time.monotonic()+8
        for _ in range(5):
            if time.monotonic()>=deadline or not safe(url) or url in seen: break
            seen.add(url)
            with client.get(url,timeout=3,allow_redirects=False,stream=True) as r:
                if r.status_code>=400 and r.status_code!=511: break
                body=r.raw.read(65536,decode_content=True).decode('utf8','replace')
                if r.status_code==200 and url in PROBES and body.strip()==PROBES[url]: return 'online',''
                dest=r.headers.get('Location','') if r.is_redirect or r.status_code==511 else ''
                if not dest and urlsplit(url).hostname not in {urlsplit(x).hostname for x in PROBES} and re.search(r'authpassfield|<input[^>]+(?:password|upass)|<title[^>]*>[^<]*(?:登录|认证|login)',body,re.I):
                    return 'portal',url
                if not dest:
                    m=re.search(r"""(?:location(?:\.href|\.replace|\.assign)?\s*[=(]|<meta[^>]*?url\s*=|"user-portal-url"\s*:)\s*['"]?([^'"<>\s)]+)""",body,re.I)
                    if not m: break
                    dest=html.unescape(m[1])
                nxt=urljoin(url,dest)
                if urlsplit(url).scheme=='https' and urlsplit(nxt).scheme!='https': break
                url=nxt
    return 'unknown',''

def probe(url):
    try: return trace(url)
    except Exception: return 'unknown',''

def internet():
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(probe,PROBES))
    online=any(k=='online' for k,u in results)
    return online,'' if online else next((u for k,u in results if k=='portal'),'')

def dns():
    try: return bool(socket.getaddrinfo('www.msftconnecttest.com',80))
    except OSError: return False

def classify(a,online,portal,resolved,gateway):
    if online: return '网络正常，外网可用'
    if not a: return '未检测到活动网卡，请检查网线或 Wi-Fi'
    if not a['ip'] or a['ip'].startswith('169.254.'): return '未获取有效 IPv4 地址，请检查 DHCP'
    if portal: return '网络要求网页登录'
    if not a['gateway']: return '缺少默认网关，请检查网络配置'
    if not resolved and gateway: return '网关可达，DNS 解析异常'
    if not gateway: return '网关未响应，可能是链路故障或禁用 ping'
    return '局域网可达，外网探测失败，请检查学校出口或认证状态'

def inspect():
    a,ssid=links()
    with ThreadPoolExecutor(3) as pool:
        internet_test=pool.submit(internet)
        resolver=pool.submit(dns)
        ping=pool.submit(run,'ping','-4','-n','1','-w','1200',a['gateway']) if a.get('gateway') else None
        online,portal=internet_test.result()
        resolved=resolver.result()
        reply=ping.result() if ping else ''
        gateway='TTL=' in reply.upper()
        latency=re.search(r'([<=])\s*(\d+)\s*ms',reply,re.I)
    detail='  ·  '.join(['网卡 '+a.get('name','未连接'),'IPv4 '+(a.get('ip') or '未分配'),
        '网关 '+('可达' if gateway else '未响应' if ping else '未配置'),
        'DNS '+('正常' if resolved else '失败'),'外网 '+('正常' if online else '未通过'),
        '认证跳转 '+('已发现' if portal else '未发现')])
    return dict(wired=a.get('wired',False),ssid=ssid,online=online,detail=detail,
                status=classify(a,online,portal,resolved,gateway),portal=portal,adapter=a,dns_ok=resolved,gateway_ok=gateway,latency=(latency[1].replace("=","")+latency[2]+" ms") if latency else None)
