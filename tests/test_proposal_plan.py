import unittest
from map_core import Expert,Registry
from map_core.evaluation import ExamItem,exam_digest
from map_core.proposal_plan import plan

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.registry=Registry()
        for n in ('a','b'): self.registry.register(Expert(n,frozenset({'test'})))
        self.items=[ExamItem('1','question','answer')]
        self.p={'exam_sha256':'discovery','proposals':[{'professionals':['a','b'],'action':'evaluate_collaboration'}]}
    def test_budget(self):
        p=plan(self.p,self.items,self.registry)
        self.assertEqual(p['max_provider_calls'],14)
        self.assertEqual(p['max_reserved_output_tokens'],3584)
        self.assertFalse(p['promotion_authorized'])
    def test_same_exam(self):
        self.p['exam_sha256']=exam_digest(self.items)
        with self.assertRaises(ValueError): plan(self.p,self.items,self.registry)
    def test_budget_rejection(self):
        with self.assertRaises(ValueError): plan(self.p,self.items,self.registry,limits={'sweep_total_calls':13})
    def test_unknown(self):
        self.p['proposals'][0]['professionals']=['a','c']
        with self.assertRaises(ValueError): plan(self.p,self.items,self.registry)
