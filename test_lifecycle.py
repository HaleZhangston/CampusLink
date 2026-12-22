import unittest, tempfile, zipfile, hashlib
from unittest.mock import patch, MagicMock
from pathlib import Path
import lifecycle as life

class Lifecycle(unittest.TestCase):
    def test_versions(self):
        self.assertTrue(life.newer('v0.10.0'))
        self.assertFalse(life.newer('v'+life.VERSION))
        with self.assertRaises(ValueError): life.repository('bad/../user')
        with self.assertRaises(ValueError): life.newer('v1.0.0-beta')

    def test_restart_limit(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(life,'CRASH',Path(temp)/'exit.json'):
            run=MagicMock(return_value=1)
            self.assertEqual(life.supervise(run,lambda _:None),1)
            self.assertEqual(run.call_count,3)
            run=MagicMock(side_effect=[1,0])
            self.assertEqual(life.supervise(run,lambda _:None),0)
            self.assertEqual(run.call_count,2)

    def test_export(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'test.zip'
            life.export(path,dict(profiles=[dict(password='SECRET')],ssid='SECRET',user='SECRET'))
            with zipfile.ZipFile(path) as z:
                self.assertEqual(z.namelist(),['diagnostics.json'])
                self.assertNotIn(b'SECRET',z.read('diagnostics.json'))

    @patch('requests.Session')
    def test_update(self,session):
        client=session.return_value.__enter__.return_value
        response=client.get.return_value
        response.status_code=200
        response.json.return_value=dict(tag_name='v9.0.0',assets=[dict(name='CampusLink-9.0.0-Setup.exe',digest='sha256:'+hashlib.sha256(b'demo').hexdigest())])
        update=life.check('example/demo')
        stream=response.__enter__.return_value
        stream.status_code=200
        stream.is_redirect=False
        with tempfile.TemporaryDirectory() as temp, patch('tempfile.mkdtemp',return_value=temp):
            stream.iter_content.return_value=[b'wrong']
            with self.assertRaises(ValueError): life.download(update)
            stream.iter_content.return_value=[b'demo']
            self.assertEqual(life.download(update).read_bytes(),b'demo')
