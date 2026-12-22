import unittest,tempfile
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
from history_report import History
from test_engine import state,URL
import engine as e

class ReportTests(unittest.TestCase):
    def test_outage(self):
        with tempfile.TemporaryDirectory() as folder:
            h=History(Path(folder)/'test.db')
            t=datetime(2026,1,1,12)
            bad=dict(state(),ssid='PRIVATE')
            h.record(bad,bad,[],False,t)
            h.record(bad,dict(state(True),latency='3 ms'),['认证'],False,t+timedelta(seconds=15))
            report=h.report()
            self.assertEqual(report['days'][0][1:],(2,1,3,1,1,1,1))
            self.assertIn('15 秒',str(report))
            self.assertNotIn('PRIVATE',str(report))
            self.assertNotIn(URL,str(report))

    def test_rollover(self):
        with tempfile.TemporaryDirectory() as folder:
            h=History(Path(folder)/'test.db')
            for i in range(9):
                h.record(state(),state(True),['认证'],True,datetime(2026,1,1+i))
            self.assertEqual(len(h.report()['days']),7)
            self.assertEqual(h.report()['days'][0][-1],0)

    def test_unplug_reauth(self):
        profile=dict(id='wifi',ssid='campus',username='demo',portalUrl=URL,encryptedPortalPassword='dummy')
        with patch.object(e,'load',return_value=dict(profiles=[profile],preferred='wifi',autoSubmit=True)):
            app=e.Engine()
        lost=dict(state(False,''),wired=False,adapter={})
        wifi=dict(state(),wired=False,ssid='campus',adapter=dict(name='Wi-Fi',gateway='10.0.0.1'))
        with patch.object(e.net,'inspect',side_effect=[state(True),lost,wifi,dict(wifi,online=True)]),patch.object(e,'enable_radio',return_value=True),patch.object(e.net,'links',side_effect=[({},''),({},'campus')]),patch.object(e.net,'run',return_value='ok') as run,patch.object(e.time,'sleep'),patch.object(e,'authenticate',return_value='已提交认证') as auth:
            app.check()
            app.check()
            self.assertTrue(app.s['online'])
            run.assert_called_once_with('netsh','wlan','connect','name=campus')
            auth.assert_called_once()
            self.assertEqual(app.s['ssid'],'campus')
