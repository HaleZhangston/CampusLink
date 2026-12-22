import tempfile
from pathlib import Path
import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import engine as e
import network_check as n
from traffic import rates
from test_engine import state,URL
from playwright.sync_api import sync_playwright


def form(**updates):
    return dict(dict(profileId='',schoolName='学校',displayName='',ssid='校园',username='student',
        password='fake-only',priority=10,autoConnect=True,useForWired=True,wiredDefault=True,
        authenticationMode='web-form',usernameSelector='',passwordSelector='',submitSelector='',
        autoSubmit=True,portalUrl=URL),**updates)


class Profiles(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data=Path(folder.name)/'app'
        data.mkdir()
        for attr,value in [('DATA',data),('CONFIG',data/'settings.json')]:
            mock=patch.object(e,attr,value)
            mock.start()
            self.addCleanup(mock.stop)
        self.app=e.Engine()

    def test_dpapi_roundtrip_and_no_ui_leak(self):
        self.app.save(form())
        saved=e.load()['profiles'][0]
        self.assertEqual(e.crypt(saved['encryptedPortalPassword'],True),'fake-only')
        self.assertNotIn('fake-only',e.CONFIG.read_text('utf8'))
        self.assertNotIn(saved['encryptedPortalPassword'],json.dumps(self.app.state()))

    def test_blank_password_and_change_of_destination(self):
        key=self.app.save(form())
        self.app.save(form(profileId=key,password='',displayName='new'))
        before=e.CONFIG.read_bytes()
        with self.assertRaises(ValueError): self.app.save(form(profileId=key,portalUrl='https://other.example',password=''))
        self.assertEqual(e.CONFIG.read_bytes(),before)
        self.assertEqual(len(e.load()['profiles']),1)

    def test_corruption_protected(self):
        for data in ['{', 'null', '{"profiles":[{}],"preferred":"","autoSubmit":true}']:
            e.CONFIG.write_text(data)
            app=e.Engine()
            self.assertTrue(app.config_error)
            with self.assertRaises(ValueError):app.save(form())
            self.assertEqual(e.CONFIG.read_text(),data)

    def test_atomic_failure(self):
        self.app.save(form())
        previous=e.CONFIG.read_bytes()
        with patch.object(Path,'replace',side_effect=OSError), self.assertRaises(OSError):
            self.app.save(form(username='new'))
        self.assertEqual(e.CONFIG.read_bytes(),previous)
        self.assertEqual(len(self.app.cfg['profiles']),1)

    def test_ambiguous_and_preferred(self):
        self.app.save(form())
        key=self.app.save(form(schoolName='学校2',username='other'))
        self.assertIsNone(e.choose(self.app.cfg,False,'校园'))
        self.assertEqual(e.choose(self.app.cfg,True,'')['id'],key)
        self.app.cfg['preferred']=''
        self.assertIsNone(e.choose(self.app.cfg,True,''))

    def test_invalid_profile(self):
        for d in [form(priority=-1),form(ssid='网'*11),form(profileId='stale'),form(authenticationMode='wrong'),form(portalUrl='file:///tmp/a')]:
            with self.assertRaises(ValueError):self.app.save(d)

    def test_manual_and_disabled(self):
        for d in [form(authenticationMode='manual',password=''),form(autoSubmit=False),form(autoConnect=False)]:
            e.CONFIG.unlink(missing_ok=True)
            app=e.Engine()
            app.save(d)
            with patch.object(n,'inspect',return_value=state()),patch.object(e,'authenticate') as auth:
                app.check()
                auth.assert_not_called()

    def test_third_success_not_paused(self):
        key=self.app.save(form())
        with patch.object(n,'inspect',side_effect=[state()]*5+[state(True,'')]),patch.object(e,'authenticate',return_value='已提交认证'):
            for _ in range(3): self.app.check(True)
        self.assertNotIn(key,self.app.paused)
        self.assertFalse(self.app.attempts)

    def test_busy_lock(self):
        with self.app.lock,patch.object(n,'inspect') as inspect:
            self.app.check(True)
            inspect.assert_not_called()

    def test_readonly_never_repairs(self):
        self.app.save(form())
        with patch.object(n,'inspect',return_value=state()),patch.object(e,'authenticate') as auth:
            self.app.check(readonly=True)
            auth.assert_not_called()

    def test_missing_startup_key(self):
        with patch.object(e.winreg,'OpenKey',side_effect=FileNotFoundError),patch.object(e.winreg,'CreateKeyEx') as create,patch.object(e.winreg,'SetValueEx'),patch.object(e.winreg,'QueryValueEx',return_value=('x',1)):
            self.assertFalse(e.startup())
            self.assertFalse(e.startup(False))
            create.assert_not_called()
            self.assertTrue(e.startup(True))
            create.assert_called_once()

    def test_startup_uses_mock_registry(self):
        with patch.object(e.winreg,'OpenKey'),patch.object(e.winreg,'SetValueEx') as write,patch.object(e.winreg,'QueryValueEx',return_value=('x',1)),patch.object(e.winreg,'DeleteValue') as delete:
            self.assertTrue(e.startup(True))
            self.assertTrue(write.call_args.args[-1].endswith(' --silent'))
            e.startup(False)
            delete.assert_called_once()

    def test_legacy_import(self):
        old=e.DATA.parent/'CampusNetAutoLogin'
        old.mkdir()
        (old/'config.json').write_text(json.dumps({'Networks':[dict(Ssid='campus',PortalUsername='test',PortalUrl=URL)]}))
        self.assertEqual(e.load()['profiles'][0]['id'],'legacy:campus')

class Monitor(unittest.TestCase):
    def test_rates(self):
        a=SimpleNamespace(bytes_recv=200,bytes_sent=300)
        b=SimpleNamespace(bytes_recv=500,bytes_sent=700)
        self.assertEqual(rates(a,b,2),[150,200])
        for old,new,t in [(b,a,1),(None,b,1),(a,b,60),(a,b,0)]:self.assertIsNone(rates(old,new,t))

    def test_address_guard(self):
        for url in ['javascript:alert(1)','https://a:b@x','http://a/%6cogout','https://a/?%70assword=x','http://a:99999','https://a/\n']:
            self.assertFalse(n.safe(url))
        self.assertEqual(e.origin('https://[::1]:443/login'),'https://[::1]')

    def test_conflicting_probes(self):
        with patch.object(n,'probe',side_effect=[('online',''),('portal',URL)]):
            self.assertEqual(n.internet(),(True,''))


class BrowserForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.play=sync_playwright().start()
        cls.browser=cls.play.chromium.launch(channel='msedge',headless=True,args=['--no-proxy-server'])
        cls.page=cls.browser.new_page()
        cls.page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='<html></html>'))
        cls.page.goto(URL)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()
    def test_forms(self):
        base='<input name=username><input type=password><button type=submit>OK</button>'
        for status,content,opts in [
            *[('submitted',f'<input id="{u}"><input id="{p}" type=password><button id="{b}"></button>',{})
              for u,p,b in [('username','password','login-account'),('loginName','loginPassword','loginButton'),
                            ('userId','passwd','loginBtn'),('schoolAccount','schoolPassword','schoolLogin')]],
            ('submitted',base,{}),('submitted','<input name=DDDDD><input name=upass><input name=0MKKey>',{}),
            ('submitted','<input id=a><input id=b><button id=c></button>',{'custom':dict(user='#a',pass_='#b',submit='#c',**{'pass':'#b'})}),
            ('invalid-selector',base,{'custom':{'pass':'['}}),('server-busy','系统繁忙'+base,{}),
            ('captcha-required',base+'<input name=captcha>',{}),('login-rejected','<div role=alert>密码错误</div>'+base,{}),
            ('fields-not-found','<h1>Welcome</h1>',{}),('filled',base,{'autoSubmit':False}),
            ('untrusted',base,{'origin':'http://school.example'}),
            ('untrusted','<form action="https://else.example">'+base+'</form>',{}),
            ('untrusted','<form>'+base+'<button formaction="https://else.example"></button></form>',{})]:
            with self.subTest(status=status,content=content[:20]):
                self.page.set_content('<body>'+content+'</body>')
                self.page.evaluate("window.clicks=0;document.onclick=e=>{e.preventDefault();window.clicks++};true")
                args=dict(username='demo',password='fixture',autoSubmit=True,custom={},origin=e.origin(URL))
                args.update(opts)
                output=self.page.evaluate((e.ROOT/'login.js').read_text('utf8'),args)
                self.assertEqual(json.loads(output)['status'],status)
                self.assertEqual(self.page.evaluate('window.clicks'),int(status=='submitted'))
                if status=='untrusted':self.assertFalse(self.page.evaluate("Array.from(document.querySelectorAll('input')).some(x=>x.value)"))

