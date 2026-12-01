import unittest
from map_core.evaluation import ExamItem,evaluate
from map_core.statistics import paired

class StatisticsTests(unittest.TestCase):
    def reports(self):
        items=[ExamItem(str(i),str(i),'yes') for i in range(10)]
        return (evaluate(items,lambda q:'yes' if int(q)<3 else 'no',model='mock',mode='base'),
                evaluate(items,lambda q:'yes' if int(q)<8 else 'no',model='mock',mode='candidate'))
    def test_gain(self):
        a,b=self.reports()
        r=paired(a,b,resamples=100)
        self.assertEqual((r['gains'],r['losses'],r['both_not_correct']),(5,0,2))
        self.assertEqual(r['accuracy_delta'],.5)
        self.assertEqual(r['mcnemar_exact_p'],.0625)
    def test_identical(self):
        a,_=self.reports()
        r=paired(a,a,resamples=100)
        self.assertEqual(r['bootstrap_95_interval'],[0,0])
        self.assertEqual(r['mcnemar_exact_p'],1)
    def test_reproducible(self):
        a,b=self.reports()
        self.assertEqual(paired(a,b,resamples=100),paired(a,b,resamples=100))
    def test_mismatch(self):
        a,b=self.reports()
        b['exam_sha256']='different'
        with self.assertRaises(ValueError): paired(a,b)
