import unittest
from map_core import Expert, Registry
from map_core.collaboration import CollaborativeNetwork

class Provider:
    def __init__(self, fail=()):
        self.calls = []
        self.fail = fail
    def answer(self, expert, question, peer_notes, max_tokens):
        self.calls.append((expert.name, peer_notes, max_tokens))
        if expert.name in self.fail:
            raise RuntimeError('offline')
        return expert.name + ' answer'

class CollaborationTests(unittest.TestCase):
    def setUp(self):
        self.r = Registry()
        for name in ('a', 'b', 'c'):
            self.r.register(Expert(name, frozenset({'gas'})))
    def test_independent_then_review(self):
        p = Provider()
        result = CollaborativeNetwork(self.r,p,4,32).ask('gas')
        self.assertEqual(p.calls,[('a',(),32),('b',(),32),('a',('b: b answer',),32),('b',('a: a answer',),32)])
        self.assertEqual(result.calls,4)
        self.assertEqual(result.status,'unverified')
        self.assertFalse(any(f.verified for f in result.independent + result.reviews))
    def test_one_call(self):
        p = Provider()
        result = CollaborativeNetwork(self.r,p,1).ask('gas')
        self.assertEqual(result.calls,1)
        self.assertEqual(result.reviews,())
    def test_failure(self):
        result = CollaborativeNetwork(self.r,Provider(('a',)),4).ask('gas')
        self.assertEqual(result.errors,('independent:a',))
        self.assertEqual(result.calls,2)
        self.assertEqual(result.reviews,())
    def test_unknown(self):
        result = CollaborativeNetwork(self.r,Provider()).ask('history')
        self.assertEqual(result.status,'abstain')
        self.assertEqual(result.calls,0)
    def test_all_fail(self):
        result = CollaborativeNetwork(self.r,Provider(('a','b','c'))).ask('gas')
        self.assertEqual(result.status,'abstain')
        self.assertEqual(result.calls,3)
    def test_invalid(self):
        with self.assertRaises(ValueError): CollaborativeNetwork(self.r,Provider(),0)
