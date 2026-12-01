import unittest
from map_core.optimization import frontier

def report(a,t,complete=True):
    return {'accuracy':a,'provider_calls':1,'measured_input_calls':int(complete),'measured_output_calls':1,'reported_input_tokens':t,'reported_output_tokens':0}

class OptimizationTests(unittest.TestCase):
    def test_dominance(self):
        r=frontier({'a':report(.7,100),'b':report(.8,100),'c':report(.9,200)})
        self.assertEqual(r['frontier'],['b','c'])
        self.assertFalse(r['promotion_authorized'])
    def test_missing(self):
        r=frontier({'a':report(.9,10,False)})
        self.assertEqual(r['frontier'],[])
        self.assertIn('a',r['excluded'])
    def test_ties(self):
        self.assertEqual(frontier({'a':report(.8,100),'b':report(.8,100)})['frontier'],['a','b'])
    def test_invalid(self):
        with self.assertRaises(ValueError): frontier({'a':report(float('nan'),100)})
