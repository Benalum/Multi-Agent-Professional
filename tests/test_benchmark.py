import unittest
from map_core.benchmark import benchmark,single,repeated
from map_core.evaluation import ExamItem

class Provider:
    def answer(self,expert,question,peer_notes,max_tokens): return 'A'

class BenchmarkTests(unittest.TestCase):
    def test_baselines(self):
        r=benchmark([ExamItem('1','question','A')],Provider(),{'single':single,'repeated':repeated},model='mock',limits={'max_calls':3,'max_tokens':10})
        self.assertEqual(r['single']['accuracy'],1)
        self.assertEqual(r['repeated']['provider_calls'],3)
        self.assertEqual(r['repeated']['reserved_output_tokens'],30)
        self.assertEqual(r['single']['exam_sha256'],r['repeated']['exam_sha256'])
    def test_budget(self):
        def excessive(p,q,s):
            for _ in range(4): single(p,q,s)
        r=benchmark([ExamItem('1','question','A')],Provider(),{'excess':excessive},model='mock',limits={'max_calls':2})
        self.assertEqual(r['excess']['provider_calls'],2)
        self.assertEqual(r['excess']['errors'],1)
    def test_tie(self):
        class Alternating:
            n=0
            def answer(self,*args):
                self.n+=1
                return str(self.n)
        r=benchmark([ExamItem('1','question','A')],Alternating(),{'repeat':repeated},model='mock',limits={'max_calls':2})
        self.assertEqual(r['repeat']['abstained'],1)
