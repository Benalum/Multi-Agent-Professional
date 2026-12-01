import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.recruitment import recruit, load_definitions, main
from map_core.profession_network import train
from map_core.shared_knowledge import KnowledgeStore

ROOT=Path(__file__).resolve().parents[1]/'examples'


class RecruitmentTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output=Path(tmp.name)

    def recruit(self,q):
        return recruit(q,ROOT/'profession_taxonomy.json',['chemistry','mathematics','physics'],ROOT/'psychology_definitions.json',self.output)

    def test_psychology_candidates(self):
        r=self.recruit('How does classical conditioning associate stimuli?')
        self.assertEqual(set(r['candidates']),{'psychology','behavioral_psychology'})
        for c in r['candidates'].values():
            self.assertEqual(c['answer']['concept'],'classical_conditioning')
            self.assertFalse(c['deployment_authorized'])
            self.assertTrue(Path(c['checkpoint']).is_file())
        self.assertIn('behavioral_sciences',r['unresolved'])
        self.assertFalse(r['promotion_authorized'])
        self.assertEqual(r['knowledge']['unique_records'],4)
        store=KnowledgeStore(Path(r['directory'])/'knowledge.sqlite')
        self.assertEqual(len(store.curriculum(r['knowledge']['snapshot'],'psychology')),4)

    def test_unknown_and_unavailable(self):
        for q in ('Who wrote Hamlet?','What is biochemistry?'):
            r=self.recruit(q)
            self.assertEqual(r['candidates'],{})
            self.assertFalse(r['promotion_authorized'])

    def test_missing_subspecialty(self):
        r=self.recruit('Explain cognitive psychology and working memory')
        self.assertIn('cognitive_psychology',r['unresolved'])
        self.assertEqual(r['candidates']['psychology']['answer']['status'],'abstain')

    def test_other_definition(self):
        r=self.recruit('How does operant conditioning use reinforcement and consequences of behavior?')
        self.assertEqual(r['candidates']['behavioral_psychology']['answer']['concept'],'operant_conditioning')

    def test_invalid_catalog(self):
        data=json.loads((ROOT/'psychology_definitions.json').read_text())
        path=self.output/'catalog.json'
        bad=[{},dict(data,records=[]),dict(data,records=[{},{}]),dict(data,professions={'bad':['x','y']})]
        for v in bad:
            path.write_text(json.dumps(v))
            with self.assertRaises(ValueError): load_definitions(path)
        data['records'][0]['phrases']=[]
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError): load_definitions(path)

    def test_cli(self):
        out=io.StringIO()
        with patch('sys.argv',['recruitment','--question','Explain classical conditioning association stimuli','--output',str(self.output)]),contextlib.redirect_stdout(out): main()
        self.assertIn('psychology',json.loads(out.getvalue())['candidates'])

    def test_physics(self):
        network,report=train(ROOT/'professions_extended.json',self.output)
        self.assertEqual(set(report['models']),{'chemistry','mathematics','physics'})
        self.assertEqual(report['shared_concepts'],13)
        values={'initial_velocity_m_s':2,'acceleration_m_s2':3,'time_s':4}
        for q,expected,unit in [('Find final velocity after constant acceleration given initial velocity and time',14,'m/s'),('Determine signed displacement during constant acceleration from initial velocity and elapsed time',32,'m')]:
            answer=network.ask(q,values)['answer']
            self.assertEqual((answer['value'],answer['unit']),(expected,unit))
        self.assertEqual(network.ask('Find final velocity after constant acceleration given initial velocity and time',dict(values,time_s=-1))['status'],'abstain')
        self.assertAlmostEqual(network.plan(json.loads((ROOT/'profession_plan.json').read_text()))['answer']['value'],2.7)
