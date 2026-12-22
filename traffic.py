"""One-second interface samples. All history stays in memory."""
import time, socket, logging
from collections import deque
import psutil

def rates(old, now, elapsed):
    if not old or not now or not 0 < elapsed < 3:
        return None
    delta=(now.bytes_recv-old.bytes_recv,now.bytes_sent-old.bytes_sent)
    return [round(n/elapsed) for n in delta] if min(delta)>=0 else None

class Traffic:
    def __init__(self,usage=None):
        self.usage=usage
        self.snapshot={'rows':[]}
        self.history={}
        self.prev={}
        self.last=0

    def sample(self):
        stats=psutil.net_if_stats()
        addresses=psutil.net_if_addrs()
        counters=psutil.net_io_counters(pernic=True,nowrap=False)
        now=time.monotonic()
        rows=[]
        for name,info in stats.items():
            if name.lower().startswith(('loopback','teredo')): continue
            v=counters.get(name)
            history=self.history.setdefault(name,deque(maxlen=60))
            if now-self.last>=3: history.clear()
            history.append(rates(self.prev.get(name),v,now-self.last) if info.isup else None)
            addrs=addresses.get(name,[])
            physical=not any(k in name.lower() for k in ('virtual','vmware','vpn','hyper-v','wsl','vethernet','tunnel','tap-'))
            delta=rates(self.prev.get(name),v,1) if info.isup and now-self.last<3 else None
            rows.append(dict(name=name,physical=physical,delta=delta,up=info.isup,speed=info.speed if info.isup else 0,
                mtu=info.mtu,ip=[x.address for x in addrs if x.family==socket.AF_INET],
                ipv6=[x.address.split('%')[0] for x in addrs if x.family==socket.AF_INET6],
                history=list(history),rx=v.bytes_recv if v else None,tx=v.bytes_sent if v else None,
                errors=v.errin+v.errout if v else None,drops=v.dropin+v.dropout if v else None))
        self.prev={k:v for k,v in counters.items() if k in stats and stats[k].isup}
        self.history={k:v for k,v in self.history.items() if k in stats}
        self.last=now
        self.snapshot=dict(rows=rows,stamp=time.time())
        if self.usage:
            try: self.usage.add(rows)
            except Exception: logging.warning('流量汇总暂不可写')

    def watch(self,stop):
        while not stop.is_set():
            start=time.monotonic()
            try: self.sample()
            except Exception as exc:
                self.snapshot={'rows':[],'error':type(exc).__name__}
                logging.warning('网卡统计读取异常 %s',type(exc).__name__)
                self.prev={}
            stop.wait(max(.1,1-(time.monotonic()-start)))
        if self.usage: self.usage.flush()
