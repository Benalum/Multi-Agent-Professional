import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.candidate_cache import get_candidate
from map_core.curriculum_revision import validate_revision, compare, experiment, main
from map_core.recruitment import load_definitions

ROOT=Path(__file__).resolve().parents[1]/'examples'
OLD=ROOT/'psychology_definitions.json'
NEW=ROOT/'psychology_definitions_v2.json'
REGRESSION=ROOT/'definition_development_exam.json'
CHALLENGE=ROOT/'definition_revision_challenge.json'


class RevisionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        records,roles=load_definitions(OLD)
        _,self.base,_=get_candidate(self.root,'psychology',records,roles['psychology'])

    def test_reject_regression_and_preserve_baseline(self):
        original=self.base.read_bytes()
        r=experiment(OLD,NEW,'psychology',self.root,REGRESSION,CHALLENGE)
        self.assertEqual(r['status'],'retain_baseline_for_research')
        self.assertEqual(r['comparisons']['regression']['baseline_correct'],7)
        self.assertEqual(r['comparisons']['regression']['candidate_correct'],11)
        self.assertEqual(r['comparisons']['challenge']['lost'],['classical_d'])
        self.assertNotEqual(r['baseline_checkpoint'],r['candidate_checkpoint'])
        self.assertEqual(self.base.read_bytes(),original)
        self.assertFalse(r['competency_verified'])
        self.assertFalse(r['promotion_authorized'])
        with patch('map_core.candidate_cache.Student.__init__',side_effect=AssertionError('retraining')):
            self.assertEqual(experiment(OLD,NEW,'psychology',self.root,REGRESSION,CHALLENGE)['candidate_origin'],'restored')

    def test_bad_revision(self):
        p=self.root/'revision.json'
        for change in ('content','phrases','duplicate','roles'):
            data=json.loads(NEW.read_text())
            if change=='content': data['records'][0]['statement']='changed'
            elif change=='phrases': data['records'][0]['phrases'].reverse()
            elif change=='duplicate': data['records'][0]['phrases'].append(data['records'][0]['phrases'][0])
            else: data['professions']['psychology'].reverse()
            p.write_text(json.dumps(data))
            with self.assertRaises(ValueError): validate_revision(OLD,p)
        with self.assertRaises(ValueError): validate_revision(OLD,OLD)

    def test_incomparable_and_overlap(self):
        before={'profession':'p','exam_sha256':'x','total':1,'results':[{'id':'x','expected':None,'group':'unsupported','learned_correct':True}]}
        with self.assertRaises(ValueError): compare(before,dict(before,total=2))
        with self.assertRaises(ValueError): compare(before,dict(before,results=[]))
        with self.assertRaises(ValueError): compare(before,dict(before,results=[dict(before['results'][0],id='y')]))
        with self.assertRaisesRegex(ValueError,'overlap'): experiment(OLD,NEW,'psychology',self.root,REGRESSION,REGRESSION)
        p=self.root/'exam.json'
        for cases in ([],[{}],[{'question':'define learning from experience'}]):
            p.write_text(json.dumps(cases))
            with self.assertRaises(ValueError): experiment(OLD,NEW,'psychology',self.root,REGRESSION,p)
        with self.assertRaises(ValueError): experiment(OLD,NEW,'unknown',self.root,REGRESSION,CHALLENGE)

    def test_cli(self):
        with patch('sys.argv',['revision','--profession','psychology','--cache',str(self.root)]),contextlib.redirect_stdout(io.StringIO()) as out:
            main()
        self.assertFalse(json.loads(out.getvalue())['promotion_authorized'])
