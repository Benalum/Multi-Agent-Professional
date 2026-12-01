import unittest
from map_core import Expert,Registry
from map_core.evaluation import ExamItem
from map_core.evolution_cycle import cycle

class Fixture:
    def __init__(self): self.calls=0
    def answer(self,e,q,notes,tokens):
        self.calls+=1
        return 'yes' if (q=='d1' and e.name=='a') or (q=='d2' and e.name=='b') or notes else 'no'

class CycleTests(unittest.TestCase):
    def setUp(self):
        self.registry=Registry()
        for n in ('a','b'): self.registry.register(Expert(n,frozenset({'topic'})))
        self.d=[ExamItem('1','d1','yes'),ExamItem('2','d2','yes')]
        self.e=[ExamItem('3','new','yes')]
        self.p=Fixture()
    def test_cycle(self):
        r=cycle(self.d,self.e,self.registry,self.p,model='fixture')
        self.assertEqual(r['status'],'reviewed')
        self.assertEqual(r['provider_calls'],18)
        self.assertEqual(self.p.calls,18)
        self.assertFalse(r['promotion_authorized'])
    def test_budget(self):
        with self.assertRaises(ValueError): cycle(self.d,self.e,self.registry,self.p,model='fixture',limits={'sweep_total_calls':17})
        self.assertEqual(self.p.calls,0)
    def test_overlap(self):
        with self.assertRaises(ValueError): cycle(self.d,[ExamItem('new',' D1 ','yes')],self.registry,self.p,model='fixture')
        self.assertEqual(self.p.calls,0)
    def test_discovery_failure(self):
        class Broken:
            def answer(self,e,q,notes,tokens): raise RuntimeError('offline')
        r=cycle(self.d,self.e,self.registry,Broken(),model='fixture')
        self.assertEqual(r['status'],'discovery_failed')
        self.assertEqual(r['provider_calls'],4)
        self.assertEqual(set(r['failed_experts']),{'a','b'})
        self.assertFalse(r['promotion_authorized'])
