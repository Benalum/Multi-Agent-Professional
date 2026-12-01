import json
from pathlib import Path
import tempfile
import unittest
from map_core import Expert, Registry
from map_core.profession_network import Professionals, configure, train, read_json

ROOT = Path(__file__).resolve().parents[1]/'examples'


class ProfessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.network,cls.report = train(ROOT/'professions.json',tmp.name)

    def test_shared_knowledge(self):
        _,knowledge,curricula,_ = configure(ROOT/'professions.json')
        self.assertEqual(len(knowledge),11)
        self.assertEqual(sum(map(len,curricula.values())),12)
        self.assertIs(next(l for l in curricula['chemistry'] if l['id']=='first_order'),next(l for l in curricula['mathematics'] if l['id']=='first_order'))

    def test_independent_checkpoints(self):
        a,b = (self.network.students[n] for n in ('chemistry','mathematics'))
        self.assertIsNot(a.weights,b.weights)
        self.assertNotEqual(a.ids,b.ids)
        self.assertEqual(self.report['models']['chemistry']['parameters'],560)
        self.assertEqual(self.report['models']['mathematics']['parameters'],176)
        self.assertFalse(self.report['promotion_authorized'])

    def test_collaboration(self):
        report = self.network.plan(read_json(ROOT/'profession_plan.json'))
        self.assertEqual(report['status'],'candidate_answer')
        self.assertEqual(report['findings']['volume']['value'],30)
        self.assertAlmostEqual(report['answer']['value'],2.7)
        self.assertEqual(report['answer']['unit'],'g/mL')
        self.assertFalse(report['promotion_authorized'])

    def test_math_generalization(self):
        student = self.network.students['mathematics']
        for q,values,expected in [('Determine the unknown variable in a linear equation',{'a':3,'b':2,'c':14},4),('Find arithmetic mean of three numbers',{'a':2,'b':4,'c':9},5),('Determine the box volume using length width height',{'length_cm':4,'width_cm':3,'height_cm':2},24),('Find fraction remaining after first order decay',{'rate_per_s':.2,'time_s':0},1)]:
            with self.subTest(question=q):
                r=student.answer(q,values)
                self.assertEqual(r['status'],'solved',r)
                self.assertAlmostEqual(r['value'],expected)

    def test_route(self):
        report=self.network.ask('Chemistry: determine material density from mass and volume',{'mass_g':12,'volume_ml':4})
        self.assertEqual(report['status'],'candidate_answer')
        self.assertEqual(report['answer']['profession'],'chemistry')
        self.assertEqual(report['answer']['value'],3)

    def test_gap(self):
        r=self.network.ask('Who wrote Hamlet?',{})
        self.assertEqual(r['status'],'abstain')
        self.assertFalse(r['gap_proposal']['approved'])

    def test_budget(self):
        network=Professionals(self.network.registry,self.network.students,self.network.links,max_calls=1)
        with self.assertRaisesRegex(ValueError,'budget'):
            network.plan(read_json(ROOT/'profession_plan.json'))

    def test_forward_dependency(self):
        steps=read_json(ROOT/'profession_plan.json')
        with self.assertRaisesRegex(ValueError,'dependency'): self.network.plan(steps[::-1])

    def test_unapproved_link(self):
        steps=read_json(ROOT/'profession_plan.json')
        steps[1]['values']={'volume_ml':30}
        steps[1]['inputs']={'mass_g':'volume'}
        with self.assertRaisesRegex(ValueError,'unapproved'): self.network.plan(steps)

    def test_wrong_target(self):
        steps=read_json(ROOT/'profession_plan.json')
        steps[0]['concept']='linear_equation'
        r=self.network.plan(steps)
        self.assertEqual(r['status'],'abstain')
        self.assertEqual(r['findings'],{})

    def test_conflict(self):
        class Student:
            def __init__(self,v): self.v=v
            def answer(self,q,v): return {'status':'solved','concept':'x','unit':'mL','value':self.v}
        registry=Registry()
        registry.register(Expert('a',frozenset({'volume'})))
        registry.register(Expert('b',frozenset({'volume'})))
        network=Professionals(registry,{'a':Student(1),'b':Student(2)},set())
        report=network.ask('volume',{})
        self.assertEqual(report['status'],'conflict')
        self.assertIsNone(report['answer'])

    def test_catalog_escape(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config.json'
            config=read_json(ROOT/'professions.json')
            config['catalogs']=['../outside.json']
            p.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError,'local JSON'): configure(p)
