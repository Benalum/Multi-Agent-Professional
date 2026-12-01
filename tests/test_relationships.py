import unittest
from map_core.relationships import relationship_graph

def report(outcomes):
    return dict(exam_sha256='fixture',total=len(outcomes),scoring='exact',limits={},seed_label=0,outcomes=outcomes,correct=outcomes.count('correct'))

class RelationshipTests(unittest.TestCase):
    def test_complementary(self):
        g=relationship_graph({'a':report(['correct','incorrect']),'b':report(['incorrect','correct'])})
        self.assertEqual(g['edges'][0]['complementarity'],.5)
        self.assertEqual(g['edges'][0]['shared_failure'],0)
        self.assertFalse(g['promotion_authorized'])
    def test_redundancy(self):
        r=report(['correct','incorrect'])
        e=relationship_graph({'a':r,'b':r})['edges'][0]
        self.assertEqual(e['correctness_jaccard'],1)
        self.assertEqual(e['complementarity'],0)
    def test_no_correct(self):
        r=report(['error'])
        self.assertIsNone(relationship_graph({'a':r,'b':r})['edges'][0]['correctness_jaccard'])
    def test_mismatch(self):
        with self.assertRaises(ValueError): relationship_graph({'a':report(['correct']),'b':report(['correct','correct'])})
    def test_empty(self):
        with self.assertRaises(ValueError): relationship_graph({})
    def test_invalid_outcome(self):
        with self.assertRaises(ValueError): relationship_graph({'a':report(['unknown'])})
    def test_inconsistent_count(self):
        r=report(['correct']); r['correct']=0
        with self.assertRaises(ValueError): relationship_graph({'a':r})
    def test_deterministic_order(self):
        r=report(['correct'])
        self.assertEqual(relationship_graph({'b':r,'a':r}),relationship_graph({'a':r,'b':r}))
