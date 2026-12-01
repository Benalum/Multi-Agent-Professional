import unittest
from map_core import Expert, Registry
from map_core.hybrids import HybridNetwork
from map_core.synthesis import synthesize

class Provider:
    def __init__(self, fail=False): self.calls=[]; self.fail=fail
    def answer(self,e,q,notes,tokens):
        self.calls.append((e.name,notes,tokens))
        if self.fail and e.name.startswith('generalist'): raise RuntimeError()
        return 'finding'

class SynthesisTests(unittest.TestCase):
    def setUp(self):
        self.r=Registry()
        for name in ('a','b'): self.r.register(Expert(name,frozenset({'gas'})))
    def test_synthesis(self):
        p=Provider()
        x=synthesize(HybridNetwork(self.r,p,6),p,'gas',40)
        self.assertEqual(x.calls,7)
        self.assertEqual(x.status,'unverified')
        self.assertEqual(len(p.calls[-1][1]),6)
        self.assertEqual(p.calls[-1][2],40)
    def test_abstain(self):
        p=Provider()
        x=synthesize(HybridNetwork(self.r,p),p,'unknown')
        self.assertEqual(x.calls,0)
        self.assertIsNone(x.answer)
    def test_failure(self):
        p=Provider(True)
        x=synthesize(HybridNetwork(self.r,p),p,'gas')
        self.assertEqual(x.status,'synthesis_failed')
        self.assertEqual(len(x.network.independent),3)
    def test_invalid_budget(self):
        p=Provider()
        with self.assertRaises(ValueError): synthesize(HybridNetwork(self.r,p),p,'gas',0)
        self.assertEqual(p.calls,[])
