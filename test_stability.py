import unittest
from unittest.mock import patch
from types import SimpleNamespace
import time
from traffic import Traffic
import engine as e
import network_check as net
from test_engine import state, URL
from insights import Ranking

class Stability(unittest.TestCase):
    def test_bounded_history_and_reset(self):
        traffic=Traffic()
        info=SimpleNamespace(isup=True,mtu=1500,speed=1000)
        counter=SimpleNamespace(bytes_recv=0,bytes_sent=0,errin=0,errout=0,dropin=0,dropout=0)
        with patch('traffic.psutil.net_if_stats',return_value={'x':info}),patch('traffic.psutil.net_if_addrs',return_value={}),patch('traffic.psutil.net_io_counters',side_effect=lambda **kw:{'x':SimpleNamespace(**vars(counter))}),patch('traffic.time.monotonic',side_effect=range(1,10003)):
            for _ in range(10000):
                counter.bytes_recv+=10
                traffic.sample()
            self.assertEqual(len(traffic.history['x']),60)
            self.assertEqual(traffic.history['x'][-1],[10,0])
            info.isup=False
            traffic.sample()
            info.isup=True
            traffic.sample()
            self.assertIsNone(traffic.history['x'][-1])

    def test_multiple_schools_pause_independent(self):
        rows=[dict(id=str(i),username='demo',ssid='school'+str(i),portalUrl=URL,encryptedPortalPassword='fixture') for i in range(2)]
        with patch.object(e,'load',return_value=dict(profiles=rows,preferred='',autoSubmit=True)):
            app=e.Engine()
        with patch.object(e,'authenticate',return_value='服务器繁忙') as auth,patch.object(net,'inspect') as inspect:
            for i in [0,0,0,1]:
                inspect.return_value=dict(state(),wired=False,ssid=rows[i]['ssid'])
                app.next_retry=0
                app.check()
            self.assertEqual(auth.call_count,4)
            self.assertEqual(app.paused,{'0'})
            self.assertEqual(app.attempts,{'0':3,'1':1})

    def test_detection_exception_recovery(self):
        with patch.object(e,'load',return_value=dict(profiles=[],preferred='',autoSubmit=True)):
            app=e.Engine()
        with patch.object(net,'inspect',side_effect=[TimeoutError(),state(True,'')]):
            app.check()
            self.assertIsNone(app.s['online'])
            app.check()
            self.assertTrue(app.s['online'])

    def test_ranking_shutdown(self):
        rank=Ranking()
        try:
            rank.close()
            self.assertEqual(rank.read()['rows'],[])
            with self.assertRaises(ValueError): rank.start()
        finally: rank.mem.close()

    def test_repair_cooldown(self):
        with patch.object(e,'load',return_value=dict(profiles=[],preferred='',autoSubmit=True)):
            app=e.Engine()
        with patch.object(net,'inspect',return_value=dict(state(False,''),dns_ok=False)),patch.object(net,'repair_local',return_value='刷新 DNS 缓存已执行') as repair:
            app.check()
            app.next_retry=0
            app.check()
            repair.assert_called_once()
            self.assertFalse(app.s['online'])

    def test_registration_is_readonly(self):
        with patch.object(e.winreg,'OpenKey'),patch.object(e.winreg,'QueryValueEx',side_effect=FileNotFoundError),patch.object(e.winreg,'SetValueEx') as write:
            self.assertFalse(e.startup())
            write.assert_not_called()

