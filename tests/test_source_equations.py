import hashlib
import unittest
from map_core.source_equations import inspect_equations, LIMIT
from map_core.source_intake import SECTIONS, MAX_BYTES


class EquationTests(unittest.TestCase):
    def test_fraction(self):
        raw=b'<math><mi>M</mi><mo>=</mo><mfrac><mi>n</mi><mi>V</mi></mfrac></math>'
        r=inspect_equations('molarity',raw)
        self.assertEqual(r['equation_candidates'],['M=(n)/(V)'])
        self.assertEqual(r['sha256'],hashlib.sha256(raw).hexdigest())
        self.assertFalse(r['training_authorized'])
        self.assertFalse(r['scientific_review_completed'])
    def test_subscript_and_power(self):
        raw=b'<math><msub><mi>t</mi><mn>1</mn></msub><mo>=</mo><msup><mi>x</mi><mn>2</mn></msup></math>'
        self.assertEqual(inspect_equations('half_life',raw)['equation_candidates'],['(t)_(1)=(x)^(2)'])
    def test_unsupported(self):
        raw=b'<math><mi>x</mi><mo>=</mo><unknown><mi>y</mi></unknown></math>'
        self.assertEqual(inspect_equations('density',raw)['status'],'no_equations_found')
    def test_ignore_hidden(self):
        raw=b'<template><math><mi>x</mi><mo>=</mo><mi>y</mi></math></template><p>x=y</p>'
        self.assertFalse(inspect_equations('density',raw)['equation_candidates'])
    def test_limit(self):
        raw=b''.join(f'<math><mi>x</mi><mo>=</mo><mn>{i}</mn></math>'.encode() for i in range(50))
        self.assertEqual(len(inspect_equations('molarity',raw)['equation_candidates']),LIMIT)
    def test_deduplication(self):
        raw=b'<math><mi>x</mi><mo>=</mo><mi>y</mi></math>'*2
        self.assertEqual(len(inspect_equations('molarity',raw)['equation_candidates']),1)
    def test_bounds(self):
        with self.assertRaises(ValueError): inspect_equations('molarity',b'x'*(MAX_BYTES+1))
        with self.assertRaises(ValueError): inspect_equations('unknown',b'')
    def test_sections(self):
        self.assertEqual(set(SECTIONS),{'density','moles','gibbs','ideal_gas','molarity','calorimetry','half_life'})
