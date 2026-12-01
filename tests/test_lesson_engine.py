import json
import tempfile
import unittest
from pathlib import Path
from map_core.lesson_engine import load, Student, expression


def lesson(name, phrases, fields, expr, unit):
    return dict(id=name,unit=unit,source='hand-authored development fixture',assumptions='idealized model',phrases=phrases,fields=fields,expression=expr)


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'lessons.json'
        self.lessons=[lesson('density',['density mass volume','calculate density of material'],{'mass_g':[0,1000],'volume_ml':[.001,1000]},['div','mass_g','volume_ml'],'g/mL'),lesson('moles',['moles molar mass','amount in moles from mass'],{'mass_g':[0,1000],'molar_mass':[.001,1000]},['div','mass_g','molar_mass'],'mol')]
    def student(self):
        self.path.write_text(json.dumps(self.lessons))
        return Student(load(self.path))
    def test_learn_density(self):
        self.assertEqual(self.student().answer('material density given mass and volume',{'mass_g':12,'volume_ml':4})['value'],3)
    def test_learn_moles(self):
        self.assertEqual(self.student().answer('moles from molar mass',{'mass_g':18,'molar_mass':18})['value'],1)
    def test_unknown(self):
        self.assertEqual(self.student().answer('Who wrote Hamlet?',{})['status'],'abstain')
    def test_wrong_fields(self):
        self.assertEqual(self.student().answer('density mass volume',{'mass_g':12})['status'],'abstain')
    def test_out_of_range(self):
        self.assertEqual(self.student().answer('density mass volume',{'mass_g':12,'volume_ml':0})['status'],'abstain')
    def test_no_code_execution(self):
        self.lessons[0]['expression']=['__import__','os']
        with self.assertRaises(ValueError): self.student()
    def test_unknown_variable(self):
        self.lessons[0]['expression']='missing'
        with self.assertRaises(ValueError): self.student()
    def test_div_zero(self):
        with self.assertRaises(ValueError): expression(['div',1,0],{})
    def test_duplicate(self):
        self.lessons.append(self.lessons[0])
        with self.assertRaises(ValueError): self.student()
    def test_multi_step(self):
        self.assertAlmostEqual(expression(['sub',-40,['div',['mul',300,-100],1000]],{}),-10)
