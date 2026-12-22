import unittest
from insights import assess
class HealthTests(unittest.TestCase):
    def setUp(self):
        self.state=dict(online=True,dns_ok=True,adapter={'gateway':'192.0.2.1'})
    def test_gap(self):
        h=assess(self.state,[1,3,None,20])
        self.assertEqual(h['jitter'],2)
        self.assertEqual(h['loss'],25)
        self.assertLess(h['score'],100)
    def test_filtered_gateway(self):
        h=assess(self.state,[None]*10)
        self.assertIsNone(h['delay'])
        self.assertEqual(h['score'],100)
        self.assertIn('样本不足',h['reason'])
    def test_disconnected(self):
        self.assertEqual(assess(dict(online=False,dns_ok=False),[])['score'],0)
        self.assertIsNone(assess({},[])['score'])
