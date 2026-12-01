import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from map_core import knowledge_cycle as kc


class CycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.raw = b'<p>molarity evidence</p><math><mi>M</mi><mo>=</mo><mi>x</mi></math>'

    def test_single_download(self):
        with patch.object(kc,'download',return_value=self.raw) as fetch:
            kc.collect('molarity',self.root)
        fetch.assert_called_once_with('molarity')
        a = json.loads((self.root/'molarity.source.json').read_text())
        b = json.loads((self.root/'molarity.equations.json').read_text())
        self.assertEqual(a['sha256'],b['sha256'])
        self.assertEqual(b['equation_candidates'],['M=x'])

    def test_no_overwrite(self):
        kc.write_json(self.root/'report.json',{'x':1})
        with self.assertRaises(FileExistsError): kc.write_json(self.root/'report.json',{'x':2})

    def test_failed_tests_stop_downloads(self):
        calls=[]
        def run(args,**kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args,1)
        report = kc.cycle(self.root,'unused',runner=run)
        self.assertEqual(report['status'],'tests_failed')
        self.assertEqual(len(calls),1)
        self.assertFalse(report['training_authorized'])

    def test_timed_out_tests(self):
        def run(args,**kwargs): raise subprocess.TimeoutExpired(args,120)
        self.assertEqual(kc.cycle(self.root,'unused',runner=run)['status'],'tests_timed_out')

    def test_complete_cycle(self):
        calls=[]
        def run(args,**kwargs):
            calls.append(args)
            if '--worker' in args:
                with patch.object(kc,'download',return_value=self.raw):
                    kc.collect(args[args.index('--worker')+1],Path(args[-1]))
            return subprocess.CompletedProcess(args,0)
        with patch.object(kc,'review',return_value={'concepts_with_candidate_evidence':1}):
            report=kc.cycle(self.root,'unused',runner=run)
        self.assertEqual(len(calls),1+len(kc.SECTIONS))
        self.assertEqual(report['equations_found'],len(kc.SECTIONS))
        self.assertEqual(report['status'],'review_required')
        self.assertFalse(report['promotion_authorized'])
        self.assertTrue((Path(report['directory'])/'summary.json').is_file())

    def test_partial_cycle(self):
        def run(args,**kwargs):
            if '--worker' in args:
                if 'molarity' in args: raise subprocess.TimeoutExpired(args,60)
                return subprocess.CompletedProcess(args,2)
            return subprocess.CompletedProcess(args,0)
        report=kc.cycle(self.root,'unused',runner=run)
        self.assertEqual(report['status'],'attention_required')
        self.assertEqual(report['sections']['molarity']['status'],'timed_out')
        self.assertEqual(report['sections']['density']['status'],'failed')
        self.assertEqual(report['equations_found'],0)

    def test_missing_report(self):
        def run(args,**kwargs): return subprocess.CompletedProcess(args,0)
        report=kc.cycle(self.root,'unused',runner=run)
        self.assertEqual(report['status'],'attention_required')
        self.assertEqual(report['sections']['molarity']['status'],'invalid_report')

    def test_index_error(self):
        def run(args,**kwargs):
            if '--worker' in args:
                with patch.object(kc,'download',return_value=self.raw):
                    kc.collect(args[args.index('--worker')+1],Path(args[-1]))
            return subprocess.CompletedProcess(args,0)
        with patch.object(kc,'review',side_effect=ValueError('invalid curriculum')):
            report=kc.cycle(self.root,'unused',runner=run)
        self.assertEqual(report['status'],'attention_required')
        self.assertEqual(report['evidence_error_type'],'ValueError')
