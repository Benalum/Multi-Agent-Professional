import math
import unittest
from map_core.knowledge_first import Router
from map_core.knowledge_text import ask, parse

class TextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.router=Router()
    def check(self, question, expected):
        result=ask(self.router,question)
        self.assertEqual(result['status'],'solved',result)
        self.assertAlmostEqual(result['value'],expected)
    def test_gibbs(self):
        self.check('Calculate Gibbs free energy given enthalpy = -40 kJ/mol, entropy = -100 J/mol/K and temperature = 300 K.',-10)
    def test_unit_conversion(self):
        self.check('Find Gibbs free energy given enthalpy -40000 J/mol, entropy -0.1 kJ/mol/K, temperature 26.85 °C',-10)
    def test_dilution(self):
        self.check('Find final molarity of a diluted stock solution given initial molarity 2 M, initial volume 0.025 L, final volume 100 mL',.5)
    def test_gas(self):
        self.check('Calculate ideal gas pressure given amount 1 mol, temperature 300 K, volume 10000 mL',2.49433878)
    def test_decay(self):
        self.check('Calculate remaining fraction after first-order decay given rate constant 6 1/min and time 10 s',math.exp(-1))
    def test_missing(self):
        self.assertEqual(ask(self.router,'Calculate Gibbs free energy given enthalpy -40 kJ/mol')['status'],'abstain')
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse('Calculate Gibbs free energy given enthalpy -40 kJ/mol, entropy -100 J/mol/K, temperature 300 K, temperature 400 K')
    def test_wrong_units(self):
        with self.assertRaises(ValueError): parse('Calculate ideal gas pressure given amount 1 g, temperature 300 K, volume 10 L')
    def test_unknown_or_extra(self):
        for q in ('Who wrote Hamlet?', 'Calculate gas density given amount 1 mol, temperature 300 K, volume 10 L', 'Calculate ideal gas pressure given amount 1 mol, temperature 300 K, volume 10 L assuming nonideal behavior'):
            self.assertEqual(ask(self.router,q)['status'],'abstain')
    def test_nonphysical(self):
        self.assertEqual(ask(self.router,'Calculate ideal gas pressure given amount 1 mol, temperature 300 K, volume 0 L')['status'],'invalid_quantities')
    def test_disagreement(self):
        class Incorrect:
            def predict(self,q): return 'dilution',.99
        self.assertEqual(ask(Incorrect(),'Calculate ideal gas pressure given amount 1 mol, temperature 300 K, volume 10 L')['status'],'abstain')
    def test_molality_not_molarity(self):
        with self.assertRaises(ValueError): parse('Find diluted concentration given initial molarity 2 m, initial volume 25 mL, final volume 100 mL')
