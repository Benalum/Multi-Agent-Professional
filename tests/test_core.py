import unittest
from map_core import Expert, Registry, Network

class Mock:
    def __init__(self): self.calls = []
    def answer(self, expert, question, peer_notes, max_tokens):
        self.calls.append((expert.name, peer_notes, max_tokens))
        if expert.name == 'broken': raise RuntimeError('failure')
        return expert.name + ' finding'

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.r = Registry()
        self.p = Mock()
    def add(self, name, score=0):
        self.r.register(Expert(name, frozenset({'chemistry'}), score))
    def test_routing(self):
        self.add('z', .8); self.add('a', .8); self.add('b', .9)
        self.assertEqual([e.name for e in self.r.route('Chemistry?')], ['b','a','z'])
    def test_duplicate_and_remove(self):
        self.add('a')
        with self.assertRaises(ValueError): self.add('a')
        self.r.remove('a'); self.assertEqual(self.r.route('chemistry'), [])
    def test_unknown(self):
        self.add('a'); self.assertEqual(Network(self.r,self.p).ask('history').status,'abstain')
        self.assertEqual(self.p.calls, [])
    def test_budget_and_communication(self):
        for name in ('a','b','c'): self.add(name)
        result = Network(self.r,self.p,2,32).ask('chemistry')
        self.assertEqual(self.p.calls,[('a',(),32),('b',('a finding',),32)])
        self.assertEqual(result.status,'unverified'); self.assertFalse(any(f.verified for f in result.findings))
    def test_failure(self):
        self.add('broken',1); self.add('ok')
        result = Network(self.r,self.p).ask('chemistry')
        self.assertEqual(result.errors,('broken',)); self.assertEqual(len(result.findings),1)
    def test_all_fail(self):
        self.add('broken'); self.assertEqual(Network(self.r,self.p).ask('chemistry').status,'abstain')
    def test_invalid(self):
        with self.assertRaises(ValueError): Expert('a',frozenset({'x'}),2)
        with self.assertRaises(ValueError): Network(self.r,self.p,0)
