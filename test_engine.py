import unittest
from unittest.mock import patch
import engine as e
import network_check as n

URL='https://school.example/login'
A=dict(ip='10.0.0.2',gateway='10.0.0.1',wired=True,name='Ethernet')
def state(up=False,url=URL):
    return dict(adapter=A,wired=True,ssid='',online=up,portal=url,detail='test',status='online' if up else 'offline')

class Test(unittest.TestCase):
    def setUp(self):
        self.profile=dict(id='a',ssid='campus',username='fixture',portalUrl=URL,encryptedPortalPassword='dummy')
        with patch.object(e,'load',return_value=dict(profiles=[self.profile],preferred='a',autoSubmit=True)):
            self.app=e.Engine()
    def test_layers(self):
        self.assertIn('DNS',n.classify(A,False,'',False,True))
        self.assertIn('网关',n.classify(A,False,'',True,False))
        self.assertIn('正常',n.classify(A,True,'',False,False))
        self.assertIn('DHCP',n.classify(dict(A,ip='169.254.1.5'),False,'',False,False))
        self.assertIn('网卡',n.classify({},False,'',False,False))
    def test_redirects(self):
        from requests import Response
        def response(code,body='',headers={}):
            from io import BytesIO
            from urllib3.response import HTTPResponse
            r=Response()
            r.status_code=code
            r.headers.update(headers)
            r.raw=HTTPResponse(body=BytesIO(body.encode()),preload_content=False)
            return r
        for first in [response(302,headers={'location':URL}),response(200,'<script>location.href="'+URL+'"</script>')]:
            with patch('requests.Session.get',side_effect=[first,response(200,'<input type=password>')]):
                self.assertEqual(n.trace(next(iter(n.PROBES))),('portal',URL))
    @patch('engine.authenticate',return_value='已提交认证')
    def test_recheck(self,auth):
        with patch.object(n,'inspect',side_effect=[state(),state(True,'')]):
            self.app.check()
            self.assertTrue(self.app.s['online'])
            auth.assert_called_once()
    @patch('engine.authenticate',return_value='账号或密码被拒绝')
    def test_pause(self,auth):
        with patch.object(n,'inspect',return_value=state()):
            self.app.check()
            self.app.next_retry=0
            self.app.check()
            auth.assert_called_once()
            self.assertFalse(self.app.s['online'])
    @patch('engine.authenticate')
    def test_untrusted(self,auth):
        with patch.object(n,'inspect',return_value=state(False,'https://other.example/login')):
            self.app.check()
            auth.assert_not_called()
    @patch('engine.time.sleep')
    def test_wifi(self,sleep):
        with patch('engine.enable_radio',return_value=True),patch.object(n,'links',side_effect=[({},''),({},'campus')]),patch.object(n,'inspect',side_effect=[dict(state(False,''),wired=False,adapter={}),state(True,'')]),patch.object(n,'run',return_value='ok') as run:
            self.app.check()
            run.assert_called_once_with('netsh','wlan','connect','name=campus')
            self.assertTrue(self.app.s['online'])

    @patch('network_check.subprocess.run')
    def test_dns_and_dhcp(self,run):
        run.return_value.returncode=0
        r=dict(state(False,''),gateway_ok=True,dns_ok=False)
        self.assertIn('DNS',n.repair_local(r))
        self.assertEqual(run.call_args.args[0],['ipconfig.exe','/flushdns'])
        r.update(adapter=dict(A,dhcp=True,ip='169.254.1.2',gateway=''))
        self.assertIn('DHCP',n.repair_local(r))
        self.assertEqual(run.call_args.args[0],['ipconfig.exe','/renew','Ethernet'])
        r['adapter']['dhcp']=False
        r['gateway_ok']=False
        self.assertFalse(n.repair_local(r))
        self.assertEqual(run.call_count,2)

    @patch('engine.authenticate',return_value='已提交认证')
    def test_wifi_then_portal(self,auth):
        disconnected=dict(state(False,''),wired=False,adapter={})
        wireless=dict(state(),wired=False,ssid='campus')
        with patch.object(n,'inspect',side_effect=[disconnected,wireless,dict(wireless,online=True,portal='')]),patch('engine.enable_radio',return_value=False),patch.object(n,'links',return_value=({},'campus')):
            self.app.check()
            auth.assert_called_once()
            self.assertTrue(self.app.s['online'])
