import unittest
from map_core.sweep import plan_sweep,run_sweep
from map_core.evaluation import ExamItem

class Provider:
    def answer(self,*args): return 'A'

class SweepTests(unittest.TestCase):
    def test_plan(self):
        p=plan_sweep(10,[1,3,7])
        self.assertEqual(p['max_provider_calls'],360)
        self.assertEqual(p['max_reserved_output_tokens'],360*256)
    def test_reject_budget(self):
        with self.assertRaises(ValueError): plan_sweep(10,[7],max_total_calls=219)
    def test_duplicate(self):
        with self.assertRaises(ValueError): plan_sweep(1,[3,3])
    def test_run(self):
        r=run_sweep([ExamItem('1','reaction optimization','A')],Provider(),[1,7],model='mock')
        self.assertEqual(len(r['runs']),2)
        self.assertFalse(r['promotion_authorized'])
        self.assertLessEqual(sum(p['provider_calls'] for run in r['runs'] for p in run['result']['reports'].values()),r['plan']['max_provider_calls'])
