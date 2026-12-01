import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
import json
from map_core.sweep_cli import main
from map_core.sweep import plan_sweep

class SweepCLITests(unittest.TestCase):
    def test_dry_run(self):
        out=StringIO()
        with patch('map_core.sweep_cli.OllamaProvider') as provider,redirect_stdout(out):
            self.assertEqual(main(['--calls','1','3','7','--questions','10']),0)
        provider.assert_not_called()
        self.assertEqual(json.loads(out.getvalue())['max_provider_calls'],360)
    def test_config_budget(self):
        with self.assertRaises(ValueError):
            plan_sweep(10,[7],limits={'sweep_total_calls':100})
    def test_config_count(self):
        with self.assertRaises(ValueError):
            plan_sweep(10,[1,3],limits={'sweep_configurations':1})
    def test_execution_requires_model(self):
        with self.assertRaises(SystemExit):
            main(['--calls','1','--execute'])
