import json
import tempfile
import unittest
from pathlib import Path
from map_core.lesson_checkpoint import save, restore
from map_core.lesson_exam import read_cases, compare

ROOT = Path(__file__).resolve().parents[1]/'examples'

class LessonExamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        for attr, name in [('baseline','chemistry_lessons.json'),('candidate','chemistry_lessons_v2.json')]:
            path = ROOT/name
            checkpoint = Path(tmp.name)/(attr+'.json')
            save(path,checkpoint)
            setattr(cls,attr,restore(path,checkpoint))
        cls.cases = read_cases(ROOT/'lesson_development_exam.json')

    def test_retention_and_expansion(self):
        report = compare(self.baseline,self.candidate,self.cases)
        self.assertEqual(report['groups']['retention'],{'total':6,'baseline':6,'candidate':6})
        self.assertEqual(report['groups']['new'],{'total':4,'baseline':0,'candidate':4})
        self.assertEqual(report['groups']['unsupported'],{'total':2,'baseline':2,'candidate':2})
        self.assertEqual(report['lost_previously_correct'],[])
        self.assertFalse(report['promotion_authorized'])

    def test_regression(self):
        report = compare(self.candidate,self.baseline,self.cases)
        self.assertEqual(report['lost_previously_correct'],['n1','n2','n3','n4'])

    def test_training_overlap(self):
        case = dict(self.cases[0],question='  DENSITY MASS VOLUME  ')
        with self.assertRaisesRegex(ValueError,'overlap'):
            compare(self.baseline,self.candidate,[case])

    def test_wrong_unit(self):
        case = dict(self.cases[0],expected=dict(self.cases[0]['expected'],unit='kg'))
        self.assertFalse(compare(self.baseline,self.candidate,[case])['results'][0]['candidate']['correct'])

    def test_duplicate_case(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'exam.json'
            p.write_text(json.dumps([self.cases[0],self.cases[0]]))
            with self.assertRaises(ValueError): read_cases(p)

    def test_invalid_expected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'exam.json'
            p.write_text(json.dumps([dict(self.cases[0],expected={'concept':'density','value':True,'unit':'g/mL'})]))
            with self.assertRaises(ValueError): read_cases(p)
