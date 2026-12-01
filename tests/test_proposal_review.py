import unittest
from map_core.proposal_review import review
from map_core.evaluation import ExamItem,evaluate

class ReviewTests(unittest.TestCase):
    def fixture(self,improved):
        items=[ExamItem(str(i),str(i),'yes') for i in range(20)]
        a=evaluate(items,lambda q:'no',model='fixture',mode='base')
        b=evaluate(items,lambda q:'yes' if improved else 'no',model='fixture',mode='candidate')
        a['provider_calls']=20
        b['provider_calls']=100
        return {'experiments':[{'professionals':['a','b'],'reports':{'first':a,'second':a,'repeated':a,'collaboration':b}}]}
    def test_improvement(self):
        r=review(self.fixture(True))
        self.assertEqual(r['results'][0]['status'],'replication_candidate')
        self.assertFalse(r['promotion_authorized'])
    def test_no_improvement(self):
        self.assertEqual(review(self.fixture(False))['results'][0]['status'],'insufficient_evidence')
    def test_threshold(self):
        with self.assertRaises(ValueError): review({},alpha=0)
    def test_provider_error_invalidates_candidate(self):
        fixture=self.fixture(True)
        baseline=fixture['experiments'][0]['reports']['first']
        baseline['errors']=1
        baseline['outcomes'][0]='error'
        result=review(fixture)['results'][0]
        self.assertEqual(result['status'],'invalid_experiment')
        self.assertIn('first',result['failed_modes'])
