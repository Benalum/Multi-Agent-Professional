import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.candidate_cache import get_candidate
from map_core.definition_exam import evaluate
from map_core.education_feedback import objectives, main
from map_core.recruitment import load_definitions

ROOT=Path(__file__).resolve().parents[1]/'examples'
CAT=ROOT/'psychology_definitions.json'
EXAM=ROOT/'definition_development_exam.json'


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        records,professions=load_definitions(CAT)
        get_candidate(self.root,'psychology',records,professions['psychology'])
        self.report=evaluate(CAT,'psychology',self.root,EXAM)

    def test_aggregate_feedback(self):
        result=objectives(self.report,CAT)
        self.assertEqual(result,objectives(self.report,CAT))
        self.assertFalse(result['promotion_authorized'])
        self.assertFalse(result['training_authorized'])
        jobs=result['objectives']
        self.assertEqual(jobs[0]['action'],'improve_scope_rejection')
        self.assertEqual(jobs[0]['counts'],{'tested':5,'false_accepts':2})
        self.assertEqual(sum(j['counts']['abstained']+j['counts']['confused'] for j in jobs[1:]),7)
        self.assertTrue(all(j['source_reference'] for j in jobs[1:]))
        self.assertTrue(all(not j['execution_authorized'] for j in jobs))
        encoded=json.dumps(result)
        self.assertNotIn('unknown_d',encoded)
        self.assertNotIn('question',encoded)

    def test_report_validation(self):
        for change in ({'protected_exam':True},{'promotion_authorized':True},{'profession':'unknown'}, {'curriculum_sha256':'0'*64},{'exam_sha256':'bad'},{'total':True},{'results':[]},{'groups':{}},{'lexical_correct':99}):
            with self.subTest(change=change), self.assertRaises(ValueError): objectives(dict(self.report,**change),CAT)
        for changes in ({'id':'BAD'},{'expected':'unknown'},{'learned_correct':None},{'group':'unknown'},{'question':'do not disclose'}):
            report=copy.deepcopy(self.report)
            report['results'][0].update(changes)
            with self.assertRaises(ValueError): objectives(report,CAT)
        report=copy.deepcopy(self.report)
        report['results'][1]['id']=report['results'][0]['id']
        with self.assertRaises(ValueError): objectives(report,CAT)

    def test_perfect_report_has_no_objectives(self):
        report=copy.deepcopy(self.report)
        for row in report['results']:
            row['learned']=row['expected']
            row['learned_correct']=True
        for group in report['groups'].values(): group['learned']=group['total']
        report['learned_correct']=report['total']
        self.assertEqual(objectives(report,CAT)['objectives'],[])

    def test_cli(self):
        path=self.root/'report.json'
        path.write_text(json.dumps(self.report))
        with patch('sys.argv',['feedback','--report',str(path),'--catalog',str(CAT)]),contextlib.redirect_stdout(io.StringIO()) as out:
            main()
        self.assertEqual(json.loads(out.getvalue()),objectives(self.report,CAT))
