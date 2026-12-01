import json
from pathlib import Path
import tempfile
import unittest
from map_core.local_app import LocalMAP
from map_core.numerical_audit import audit, rule_answer

ROOT=Path(__file__).resolve().parents[1]/'examples'


class NumericalAuditTests(unittest.TestCase):
    def test_all_professions(self):
        with tempfile.TemporaryDirectory() as d:
            app=LocalMAP(d,ROOT)
            for name in app.curricula:
                student,_=app.numerical(name)
                r=audit(student,ROOT/('numerical_exam_'+name+'.json'))
                self.assertEqual(r['missing_coverage'],[])
                self.assertFalse(r['competency_verified'])
                self.assertFalse(r['promotion_authorized'])
                self.assertGreater(r['groups']['unsupported']['total'],0)
                self.assertEqual(sum(g['total'] for g in r['groups'].values()),len(r['results']))
            student,_=app.numerical('mathematics')
            self.assertEqual(rule_answer(student,{'a':2,'b':3,'c':11})['status'],'abstain')
            student,_=app.numerical('chemistry')
            self.assertEqual(rule_answer(student,{'mass_g':54,'volume_ml':20})['value'],2.7)
            self.assertEqual(rule_answer(student,{'mass_g':54,'volume_ml':0})['status'],'abstain')

    def test_invalid_and_incomplete_exam(self):
        with tempfile.TemporaryDirectory() as d:
            app=LocalMAP(d,ROOT)
            student,_=app.numerical('chemistry')
            p=Path(d)/'exam.json'
            row={'id':'x','question':'Unknown question','values':{},'expected':None}
            p.write_text(json.dumps([row]))
            self.assertEqual(audit(student,p)['status'],'education_required')
            self.assertEqual(len(audit(student,p)['missing_coverage']),8)
            for rows in ([dict(row,question='volume mass density')],[row,dict(row,id='y',question='question unknown')],[dict(row,expected={'concept':'wrong','value':1,'unit':'s'})]):
                p.write_text(json.dumps(rows))
                with self.assertRaises(ValueError): audit(student,p)
