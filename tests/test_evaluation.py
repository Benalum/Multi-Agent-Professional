import unittest
from map_core.evaluation import ExamItem,evaluate,compare

class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.items=[ExamItem('1','first','A'),ExamItem('2','second','B')]
    def run_exam(self,answer,**kwargs):
        return evaluate(self.items,answer,model='mock',mode='test',**kwargs)
    def test_accuracy(self):
        r=self.run_exam(lambda q:' a ')
        self.assertEqual(r['accuracy'],.5)
        self.assertEqual(r['coverage'],1)
    def test_abstain(self):
        r=self.run_exam(lambda q:None)
        self.assertEqual(r['abstained'],2)
        self.assertEqual(r['accuracy'],0)
    def test_errors(self):
        def fail(q): raise RuntimeError()
        r=self.run_exam(fail)
        self.assertEqual(r['errors'],2)
    def test_question_only(self):
        seen=[]
        self.run_exam(lambda q:seen.append(q))
        self.assertEqual(seen,['first','second'])
    def test_comparison(self):
        a=self.run_exam(lambda q:None)
        b=self.run_exam(lambda q:'A')
        self.assertEqual(compare(a,b)['accuracy_delta'],.5)
        self.assertFalse(compare(a,b)['promotion_authorized'])
    def test_budget_mismatch(self):
        a=self.run_exam(lambda q:'A')
        b=self.run_exam(lambda q:'A',limits={'max_calls':9})
        with self.assertRaises(ValueError): compare(a,b)
    def test_duplicate(self):
        self.items*=2
        with self.assertRaises(ValueError): self.run_exam(lambda q:'A')
    def test_digest(self):
        a=self.run_exam(lambda q:'A')
        self.items[0]=ExamItem('1','first','C')
        b=self.run_exam(lambda q:'A')
        with self.assertRaises(ValueError): compare(a,b)
    def test_capture_answers_opt_in(self):
        baseline=self.run_exam(lambda q:'A.')
        audited=self.run_exam(lambda q:'A.',capture_answers=True)
        self.assertNotIn('answers',baseline)
        self.assertEqual(audited['accuracy'],baseline['accuracy'])
        self.assertEqual(audited['answers'][0],{'identifier':'1','answer':'A.','outcome':'incorrect'})
    def test_capture_does_not_reuse_failed_answer(self):
        def answer(q):
            if q=='second': raise RuntimeError('failure')
            return 'A'
        report=self.run_exam(answer,capture_answers=True)
        self.assertEqual(report['answers'][1],{'identifier':'2','answer':None,'outcome':'error'})
