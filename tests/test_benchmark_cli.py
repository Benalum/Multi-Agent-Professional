import unittest
from map_core.benchmark import benchmark
from map_core.benchmark_cli import strategies
from map_core.evaluation import ExamItem

class MockProvider:
    def answer(self,expert,question,peer_notes,max_tokens):
        return 'A'

class BenchmarkIntegrationTests(unittest.TestCase):
    def test_all_modes(self):
        r=benchmark([ExamItem('1','reaction optimization','A')],MockProvider(),strategies(),model='mock')
        self.assertEqual(set(r),{'single','repeated','collaborative','hybrid'})
        for report in r.values():
            self.assertEqual(report['accuracy'],1)
            self.assertLessEqual(report['provider_calls'],7)
        self.assertEqual(r['hybrid']['provider_calls'],7)
    def test_budget_range(self):
        for n in range(1,8):
            r=benchmark([ExamItem('1','reaction optimization','A')],MockProvider(),strategies(),model='mock',limits={'max_calls':n})
            for report in r.values(): self.assertLessEqual(report['provider_calls'],n)
    def test_unknown(self):
        r=benchmark([ExamItem('1','unmatched','A')],MockProvider(),strategies(),model='mock')
        self.assertEqual(r['hybrid']['abstained'],1)
        self.assertEqual(r['collaborative']['provider_calls'],0)
