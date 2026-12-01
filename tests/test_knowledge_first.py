import math
import unittest
from map_core.knowledge_first import Router, answer, demo, solve, TRAIN, DEVELOPMENT

class KnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.router=Router()
    def test_reproducible(self):
        self.assertEqual(self.router.weights,Router().weights)
    def test_disjoint(self):
        self.assertFalse({q for qs in TRAIN.values() for q in qs}&{q for _,q,_,_ in DEVELOPMENT})
    def test_development(self):
        report=demo(self.router)
        self.assertEqual(report['correct'],len(DEVELOPMENT))
        self.assertFalse(report['promotion_authorized'])
    def test_unknown(self):
        self.assertEqual(answer(self.router,'Who wrote Hamlet?',{})['status'],'abstain')
    def test_units(self):
        self.assertEqual(solve('gibbs',{'enthalpy_kj_mol':20,'entropy_j_mol_k':100,'temperature_k':300})['value'],-10)
    def test_invalid(self):
        for v in ({'moles':1,'temperature_k':300,'volume_l':0},{'moles':True,'temperature_k':300,'volume_l':1},{'moles':1,'temperature_k':float('nan'),'volume_l':1}):
            with self.assertRaises(ValueError): solve('ideal_gas',v)
    def test_invalid_fields(self):
        self.assertEqual(answer(self.router,'gibbs free energy from entropy',{'temperature_c':25})['status'],'invalid_quantities')
    def test_budget(self):
        with self.assertRaises(ValueError): Router(epochs=1001)
    def test_decay(self):
        self.assertAlmostEqual(solve('first_order',{'rate_per_s':.25,'time_s':4})['value'],math.exp(-1))
