import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from map_core.mac_validation import run, main


class ValidationTests(unittest.TestCase):
    def test_offline(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def runner(args,**kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args,0)
            r=run(d,runner=runner)
            self.assertEqual(len(calls),1)
            self.assertEqual(r['status'],'development_checks_passed')
            self.assertEqual(r['knowledge']['unique_records'],13)
            self.assertEqual(r['physics']['answer']['value'],14)
            self.assertFalse(r['promotion_authorized'])

    def test_failed_gate(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(d,runner=lambda args,**kw:subprocess.CompletedProcess(args,1))
            self.assertEqual(r['status'],'tests_failed')
            self.assertNotIn('models',r)
        with tempfile.TemporaryDirectory() as d:
            def timeout(args,**kw): raise subprocess.TimeoutExpired(args,120)
            self.assertEqual(run(d,runner=timeout)['status'],'tests_failed')

    def test_live_failure(self):
        with tempfile.TemporaryDirectory() as d:
            def runner(args,**kwargs):
                if 'classical_conditioning' in args: return subprocess.CompletedProcess(args,1)
                return subprocess.CompletedProcess(args,0)
            r=run(d,True,runner=runner)
            self.assertEqual(r['status'],'acquisition_attention_required')
            self.assertEqual(len(r['additional_acquisitions']),5)

    def test_live_success(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(d,True,runner=lambda args,**kw:subprocess.CompletedProcess(args,0))
            self.assertEqual(r['status'],'development_checks_passed')
            self.assertEqual(len(r['additional_acquisitions']),5)

    def test_cli(self):
        for status,code in [('development_checks_passed',0),('tests_failed',1)]:
            with patch('map_core.mac_validation.run',return_value={'status':status}),patch('sys.argv',['validation']),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(),code)
                self.assertEqual(json.loads(out.getvalue())['status'],status)
