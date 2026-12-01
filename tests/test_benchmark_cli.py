import unittest
from map_core.benchmark import benchmark
from map_core.benchmark_cli import strategies,summarize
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
    def test_summary(self):
        r=benchmark([ExamItem('1','reaction optimization','A')],MockProvider(),strategies(),model='mock')
        summary=summarize(r)
        self.assertEqual(len(summary['comparisons']),4)
        self.assertFalse(summary['promotion_authorized'])
        for result in summary['comparisons'].values():
            self.assertEqual(result['accuracy_delta'],0)
            self.assertEqual(result['adjusted_p'],1)
            self.assertIsNone(result['input_token_delta'])
    def test_complete_usage(self):
        class Metered:
            def answer(self,*args):
                self.last_usage={'input_tokens':10,'output_tokens':2}
                return 'A'
        r=benchmark([ExamItem('1','reaction optimization','A')],Metered(),strategies(),model='mock')
        result=summarize(r)['comparisons']['single__hybrid']
        self.assertEqual(result['input_token_delta'],60)
        self.assertEqual(result['output_token_delta'],12)
