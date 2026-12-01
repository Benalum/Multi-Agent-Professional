import unittest
from map_core import Expert
from map_core.evaluation import ExamItem
from map_core.overlap import profile

class Provider:
    def answer(self,e,q,notes,tokens):
        return 'yes' if e.name==q else 'no'

class OverlapTests(unittest.TestCase):
    def setUp(self):
        self.items=[ExamItem('1','a','yes'),ExamItem('2','b','yes')]
        self.experts=[Expert(n,frozenset({'test'})) for n in ('a','b')]
    def test_complementarity(self):
        r=profile(self.items,Provider(),self.experts,model='fixture')
        self.assertEqual(r['oracle_accuracy'],1)
        self.assertEqual(r['pairs'][0]['only_first_correct'],1)
        self.assertEqual(r['pairs'][0]['only_second_correct'],1)
        self.assertEqual(r['reports']['a']['accuracy'],.5)
        self.assertFalse(r['promotion_authorized'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): profile(self.items,Provider(),self.experts*2,model='fixture')
    def test_budget(self):
        with self.assertRaises(ValueError): profile(self.items,Provider(),self.experts,model='fixture',limits={'sweep_total_calls':3})
