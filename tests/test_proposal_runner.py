import unittest
from map_core import Expert,Registry
from map_core.evaluation import ExamItem
from map_core.proposal_runner import run

class Fixture:
    def __init__(self): self.calls=[]
    def answer(self,e,q,notes,tokens):
        self.calls.append((e.name,notes))
        return 'yes'

class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.registry=Registry()
        for n in ('a','b'): self.registry.register(Expert(n,frozenset({'unmatched'})))
        self.items=[ExamItem('1','question','yes')]
        self.p={'exam_sha256':'discovery','proposals':[{'professionals':['a','b'],'action':'evaluate_collaboration'}]}
        self.provider=Fixture()
    def test_full_pipeline(self):
        r=run(self.p,self.items,self.registry,self.provider,model='fixture')
        self.assertEqual(r['provider_calls'],14)
        self.assertEqual(len(self.provider.calls),14)
        self.assertEqual(r['experiments'][0]['reports']['collaboration']['accuracy'],1)
        self.assertFalse(r['promotion_authorized'])
        self.assertEqual([x[0] for x in self.provider.calls[-5:-1]],['a','b','a','b'])
        self.assertEqual(self.provider.calls[-5][1],())
        self.assertEqual(self.provider.calls[-4][1],())
    def test_reject_before_calls(self):
        with self.assertRaises(ValueError):
            run(self.p,self.items,self.registry,self.provider,model='fixture',limits={'sweep_total_calls':13})
        self.assertEqual(self.provider.calls,[])
