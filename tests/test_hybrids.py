import unittest
from map_core import Expert, Registry
from map_core.hybrids import propose_hybrids, HybridNetwork

class Provider:
    def __init__(self): self.calls=[]
    def answer(self,e,q,notes,tokens):
        self.calls.append((e.name,notes))
        return e.name

class HybridTests(unittest.TestCase):
    def setUp(self):
        self.r=Registry()
        self.r.register(Expert('mathematics',frozenset({'optimization'})))
        self.r.register(Expert('organic chemistry',frozenset({'reaction'})))
    def test_proposal(self):
        h,=propose_hybrids(self.r,'reaction optimization')
        self.assertEqual(h.parents,('mathematics','organic chemistry'))
        self.assertEqual(h.expert.competency,0)
        self.assertEqual(h.expert.topics,{'reaction','optimization'})
        self.assertEqual(len(self.r.experts),2)
    def test_single_topic(self):
        self.assertEqual(propose_hybrids(self.r,'reaction'),())
    def test_limit(self):
        self.assertEqual(propose_hybrids(self.r,'reaction optimization',0),())
        with self.assertRaises(ValueError): propose_hybrids(self.r,'reaction',-1)
    def test_bidirectional(self):
        p=Provider()
        result=HybridNetwork(self.r,p).ask('reaction optimization')
        self.assertEqual(result.calls,6)
        self.assertTrue(all(not notes for _,notes in p.calls[:3]))
        h=p.calls[2][0]
        self.assertEqual(p.calls[3][1],(h+': '+h,))
        self.assertEqual(p.calls[4][1],(h+': '+h,))
        self.assertEqual(len(p.calls[5][1]),2)
        self.assertEqual(len(self.r.experts),2)
        self.assertFalse(any(f.verified for f in result.independent+result.reviews))
    def test_budget(self):
        for budget in range(1,7):
            result=HybridNetwork(self.r,Provider(),budget).ask('reaction optimization')
            self.assertLessEqual(result.calls,budget)
    def test_explicit_interdisciplinary_parents(self):
        self.r.register(Expert('general chemistry',frozenset({'chemistry','reaction','yield','kinetics'})))
        h,=propose_hybrids(self.r,'Explain how mathematics and organic chemistry use optimization and kinetics to improve reaction yield.')
        self.assertEqual(h.parents,('mathematics','organic chemistry'))
    def test_explicit_name_without_keyword(self):
        h,=propose_hybrids(self.r,'Mathematics and organic chemistry')
        self.assertEqual(h.parents,('mathematics','organic chemistry'))
