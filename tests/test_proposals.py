import unittest
from map_core.proposals import propose
from map_core.relationships import relationship_graph
from test_relationships import report

class ProposalTests(unittest.TestCase):
    def test_pipeline(self):
        g=relationship_graph({'a':report(['correct','incorrect']),'b':report(['incorrect','correct']),'c':report(['correct','incorrect'])})
        p=propose(g,limit=1)
        self.assertEqual(p['proposals'][0]['professionals'],['a','b'])
        self.assertEqual(p['proposals'][0]['oracle_gain'],.5)
        self.assertFalse(p['promotion_authorized'])
    def test_threshold(self):
        g=relationship_graph({'a':report(['correct']),'b':report(['correct'])})
        self.assertEqual(propose(g)['proposals'],[])
    def test_limits(self):
        for kwargs in ({'limit':0},{'minimum_gain':float('nan')}):
            with self.assertRaises(ValueError): propose({},**kwargs)
    def test_configured_threshold(self):
        g=relationship_graph({'a':report(['correct','incorrect']),'b':report(['incorrect','correct'])})
        p=propose(g,limits={'proposal_gain_basis_points':6000})
        self.assertEqual(p['proposals'],[])
        self.assertEqual(p['effective_minimum_gain'],.6)
    def test_configured_limit(self):
        g=relationship_graph({'a':report(['correct','incorrect']),'b':report(['incorrect','correct']),'c':report(['correct','incorrect'])})
        self.assertEqual(len(propose(g,limits={'proposal_limit':1})['proposals']),1)
