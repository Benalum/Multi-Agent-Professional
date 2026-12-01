import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.candidate_cache import get_candidate
from map_core.definition_exam import evaluate, main, lexical
from map_core.recruitment import load_definitions

ROOT=Path(__file__).resolve().parents[1]/'examples'
CAT=ROOT/'psychology_definitions.json'
EXAM=ROOT/'definition_development_exam.json'


class DefinitionExamTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.records,self.professions=load_definitions(CAT)
        self.student,_,_=get_candidate(self.root,'psychology',self.records,self.professions['psychology'])

    def test_restore_only(self):
        with patch('map_core.candidate_cache.Student.__init__',side_effect=AssertionError('retraining')):
            r=evaluate(CAT,'psychology',self.root,EXAM)
            self.assertEqual(r['total'],16)
            self.assertEqual(r['groups']['supported']['total'],11)
            self.assertEqual(r['groups']['unsupported']['total'],5)
            self.assertFalse(r['competency_verified'])
            self.assertFalse(r['promotion_authorized'])
            self.assertFalse(r['protected_exam'])
            self.assertEqual(r['learned_correct'],sum(x['learned_correct'] for x in r['results']))
            self.assertEqual(r,evaluate(CAT,'psychology',self.root,EXAM))
        with self.assertRaises(FileNotFoundError): evaluate(CAT,'behavioral_psychology',self.root,EXAM)

    def test_other_profession(self):
        get_candidate(self.root,'behavioral_psychology',self.records,self.professions['behavioral_psychology'])
        r=evaluate(CAT,'behavioral_psychology',self.root,EXAM)
        self.assertEqual(r['groups']['supported']['total'],9)
        self.assertEqual(r['groups']['unsupported']['total'],7)

    def test_invalid_exam(self):
        p=self.root/'exam.json'
        a={'id':'case_a','question':'unrelated topic','expected':None}
        for cases in ([],[{}],[a,a],[a,dict(a,id='case_b')],[dict(a,expected='unknown')],[dict(a,question='experience from learning define')],[dict(a,question='!!!')]):
            p.write_text(json.dumps(cases))
            with self.assertRaises(ValueError): evaluate(CAT,'psychology',self.root,p)
        with self.assertRaises(ValueError): evaluate(CAT,'unknown',self.root,EXAM)

    def test_lexical_and_cli(self):
        self.assertEqual(lexical(self.student,'classical conditioning neutral stimulus'),'classical_conditioning')
        self.assertIsNone(lexical(self.student,'random unknown words'))
        out=io.StringIO()
        with patch('sys.argv',['exam','--catalog',str(CAT),'--exam',str(EXAM),'--cache',str(self.root),'--profession','psychology']),contextlib.redirect_stdout(out): main()
        self.assertEqual(json.loads(out.getvalue())['total'],16)
