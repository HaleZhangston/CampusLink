import socket, time, ssl, winreg, re
from concurrent.futures import ThreadPoolExecutor
from network_check import run

def proxy():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Internet Settings') as key:
        def get(name):
            try: return winreg.QueryValueEx(key,name)[0]
            except FileNotFoundError: return None
        return '已配置自动脚本' if get('AutoConfigURL') else '已启用手动代理' if get('ProxyEnable') else '未开启手动代理'

def secure():
    host='www.microsoft.com'
    start=time.perf_counter()
    try:
        with socket.create_connection((host,443),timeout=4) as conn:
            tcp=round(1000*(time.perf_counter()-start))
            with ssl.create_default_context().wrap_socket(conn,server_hostname=host) as tls:
                return [str(tcp)+' ms',tls.version()+' · 证书有效']
    except socket.gaierror: return ['域名解析失败','未执行']
    except ssl.SSLCertVerificationError: return ['已连接','证书校验失败，请检查系统时间或认证页']
    except OSError: return ['已连接','握手未完成'] if 'tcp' in locals() else ['目标不可达或超时','未执行']

def quality(gw):
    if not gw: return '未配置 IPv4 网关'
    output=run('ping','-4','-n','4','-w','1000',gw)
    count=output.upper().count('TTL=')
    if not count: return '无响应，可能限制 ICMP'
    return f'{count}/4 响应 · 未响应 {(4-count)*25}%'

def diagnose(gateway):
    with ThreadPoolExecutor(3) as pool:
        q=pool.submit(quality,gateway)
        tcp,tls=secure()
        return {'网关连续探测':q.result(),'TCP 443':tcp,'TLS 握手':tls,'系统代理':proxy(),'检测时间':time.strftime('%H:%M:%S')}
