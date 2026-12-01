import unittest
import tempfile
from pathlib import Path
from map_core.config import load_limits,DEFAULTS

class ConfigTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(load_limits(),DEFAULTS)
    def test_file_and_override(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'limits.json'
            p.write_text('{"max_calls":12,"max_tokens":512}')
            self.assertEqual(load_limits(p,{'max_calls':9})['max_calls'],9)
            self.assertEqual(load_limits(p)['max_tokens'],512)
    def test_invalid(self):
        for v in (0,-1,True,129,1.5):
            with self.assertRaises(ValueError): load_limits(overrides={'max_calls':v})
    def test_unknown(self):
        with self.assertRaises(ValueError): load_limits(overrides={'disable_verification':1})
