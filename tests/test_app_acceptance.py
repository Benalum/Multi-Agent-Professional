import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from map_core.app_acceptance import run, main


class AcceptanceTests(unittest.TestCase):
    def test_real_processes(self):
        # Outer CI already runs the software suite; avoid recursive test execution.
        with tempfile.TemporaryDirectory() as d:
            report=run(d,test_gate=False)
            self.assertEqual(report['status'],'research_application_checks_passed',report)
            self.assertTrue(all(report['checks'].values()))
            self.assertIn('neuroscience',report['expanded_audits'])
            self.assertFalse(report['competency_verified'])
            self.assertFalse(report['promotion_authorized'])
            self.assertTrue((Path(report['directory'])/'summary.json').is_file())

    def test_failed_gate(self):
        with tempfile.TemporaryDirectory() as d:
            report=run(d,runner=lambda args,**kw:subprocess.CompletedProcess(args,1))
            self.assertEqual(report['status'],'acceptance_attention_required')
            self.assertEqual(report['checks'],{})

    def test_cli(self):
        for status,expected in [('research_application_checks_passed',0),('acceptance_attention_required',1)]:
            with patch('sys.argv',['acceptance']),patch('map_core.app_acceptance.run',return_value={'status':status}),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(),expected)
                self.assertEqual(json.loads(out.getvalue())['status'],status)
