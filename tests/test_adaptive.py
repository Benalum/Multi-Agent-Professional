import unittest
from map_core.adaptive import choose
from map_core.benchmark_cli import strategies,summarize
from map_core.benchmark import benchmark
from map_core.evaluation import ExamItem

class AdaptiveTests(unittest.TestCase):
    def test_explicit_names(self):
        self.assertEqual(choose('mathematics and organic chemistry',['mathematics','organic chemistry'],7),'hybrid')
    def test_single_or_low_budget(self):
        self.assertEqual(choose('organic chemistry',['mathematics','organic chemistry'],7),'single')
        self.assertEqual(choose('mathematics and organic chemistry',['mathematics','organic chemistry'],6),'single')
    def test_word_boundary(self):
        self.assertEqual(choose('mathematics and biochemistry',['mathematics','chemistry'],7),'single')
    def test_invalid_budget(self):
        with self.assertRaises(ValueError): choose('x',['x'],0)
    def test_selected_modes(self):
        class Provider:
            def answer(self,*args): return 'yes'
        items=[ExamItem('1','entropy','yes'),ExamItem('2','mathematics and organic chemistry','yes')]
        reports=benchmark(items,Provider(),strategies(['single','adaptive']),model='fixture')
        self.assertEqual(reports['single']['provider_calls'],2)
        self.assertEqual(reports['adaptive']['provider_calls'],8)
        self.assertEqual(reports['adaptive']['correct'],2)
        result=summarize(reports)
        self.assertEqual(set(result['comparisons']),{'single__adaptive'})
        self.assertFalse(result['promotion_authorized'])
