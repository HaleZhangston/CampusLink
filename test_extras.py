import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from extras import protect,backup,restore,Usage,advise
import engine

class Extras(unittest.TestCase):
    def test_integrity(self):
        key='example-data-only'
        blob=protect(b'example',key)
        self.assertEqual(protect(blob,key,True),b'example')
        with self.assertRaises(ValueError):protect(blob[:-1]+bytes([blob[-1]^1]),key,True)
        with self.assertRaises(ValueError):protect(blob,key+'wrong',True)
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as root,patch.object(engine,'CONFIG',Path(root)/'settings.json'):
            app=engine.Engine()
            cfg=dict(profiles=[dict(id='fixture',username='test',encryptedPortalPassword=engine.crypt('fixture-only'))],preferred='',autoSubmit=False)
            data=backup(cfg,'example-data-only')
            self.assertNotIn(b'fixture-only',data)
            restore(app,data,'example-data-only')
            self.assertEqual(engine.crypt(app.cfg['profiles'][0]['encryptedPortalPassword'],True),'fixture-only')
    def test_usage(self):
        with tempfile.TemporaryDirectory() as root:
            u=Usage(Path(root)/'test.sqlite')
            u.add([dict(physical=True,delta=[10,20]),dict(physical=False,delta=[5,5])])
            u.flush()
            self.assertEqual(u.totals(),[(10,20)]*3)
    def test_advice(self):
        self.assertIn('DNS',advise(dict(online=False,adapter=dict(ip='x',gateway='y'),gateway_ok=True,dns_ok=False)))
