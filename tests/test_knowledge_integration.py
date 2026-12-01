"""Regression coverage of local CLI contracts and rejected inputs; no live network."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core import (knowledge_cycle, knowledge_first, knowledge_text, lesson_checkpoint,
                      lesson_engine, lesson_exam, profession_network, source_equations,
                      source_intake, source_review)

ROOT = Path(__file__).resolve().parents[1] / 'examples'
LESSONS = ROOT / 'chemistry_lessons.json'
V2 = ROOT / 'chemistry_lessons_v2.json'
EXAM = ROOT / 'lesson_development_exam.json'


def cli(module, *args):
    output = io.StringIO()
    with patch('sys.argv', [module.__name__, *map(str, args)]), contextlib.redirect_stdout(output):
        code = module.main()
    return code, json.loads(output.getvalue())


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value))
        return path

    def test_original_cli(self):
        _, report = cli(knowledge_first)
        self.assertEqual(report['correct'], 8)
        _, report = cli(knowledge_first, '--question', 'gibbs free energy from entropy and enthalpy',
                        '--values', '{"enthalpy_kj_mol":-40,"entropy_j_mol_k":-100,"temperature_k":300}')
        self.assertEqual(report['value'], -10)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            cli(knowledge_first, '--question', 'incomplete')
        self.assertEqual(error.exception.code, 2)

    def test_text_cli(self):
        code, report = cli(knowledge_text, 'Calculate Gibbs free energy given enthalpy -40 kJ/mol, entropy -100 J/mol/K and temperature 300 K.')
        self.assertEqual((code, report['value']), (0, -10))
        self.assertEqual(cli(knowledge_text, 'Unknown')[0], 1)

    def test_lesson_cli(self):
        args = ('--lessons', LESSONS, '--question', 'material density mass volume', '--values')
        code, report = cli(lesson_engine, *args, '{"mass_g":81,"volume_ml":30}')
        self.assertEqual((code, report['value']), (0, 2.7))
        self.assertEqual(cli(lesson_engine, *args, '{}')[0], 1)

    def test_checkpoint_and_exam_cli(self):
        a, b = self.root/'a.json', self.root/'b.json'
        args = ('--lessons', LESSONS, '--checkpoint', a)
        self.assertEqual(cli(lesson_checkpoint, 'train', *args)[1]['parameters'], 78)
        ask = ('ask', *args, '--question', 'material density mass volume', '--values')
        self.assertEqual(cli(lesson_checkpoint, *ask, '{"mass_g":81,"volume_ml":30}')[1]['value'], 2.7)
        self.assertEqual(cli(lesson_checkpoint, *ask, '{}')[0], 1)
        cli(lesson_checkpoint, 'train', '--lessons', V2, '--checkpoint', b)
        _, report = cli(lesson_exam, '--baseline-lessons', LESSONS, '--baseline-checkpoint', a,
                        '--candidate-lessons', V2, '--candidate-checkpoint', b, '--exam', EXAM)
        self.assertEqual(report['groups']['new']['candidate'], 4)
        self.assertFalse(report['promotion_authorized'])

    def test_profession_cli(self):
        code, report = cli(profession_network, '--config', ROOT/'professions.json', '--output', self.root,
                           '--plan', ROOT/'profession_plan.json')
        self.assertEqual(code, 0)
        self.assertEqual(report['collaboration']['answer']['value'], 2.7)
        self.assertTrue((Path(report['directory'])/'summary.json').is_file())

    def test_source_clis(self):
        raw = b'<p>molarity evidence</p><math><mi>M</mi><mo>=</mo><mi>x</mi></math>'
        self.assertEqual(cli(source_intake, 'molarity')[1]['status'], 'dry_run')
        self.assertEqual(cli(source_equations, 'molarity')[1]['status'], 'dry_run')
        with patch.object(source_intake, 'download', return_value=raw):
            _, evidence = cli(source_intake, 'molarity', '--execute')
        with patch.object(source_equations, 'download', return_value=raw):
            _, equations = cli(source_equations, 'molarity', '--execute')
        self.assertEqual(evidence['sha256'], equations['sha256'])
        path = self.write('source.json', evidence)
        _, report = cli(source_review, '--lessons', ROOT/'chemistry_lessons_v3.json', '--reports', path)
        self.assertEqual(report['concepts_with_candidate_evidence'], 1)
        self.assertFalse(report['training_authorized'])

    def test_cycle_cli(self):
        self.assertEqual(cli(knowledge_cycle)[1]['status'], 'dry_run')
        with patch.object(knowledge_cycle, 'collect') as collect, patch('sys.argv', ['cycle','--worker','molarity','--output',str(self.root)]):
            self.assertEqual(knowledge_cycle.main(), 0)
            collect.assert_called_once_with('molarity', self.root)
        for status, code in [('review_required',0),('attention_required',1)]:
            with patch.object(knowledge_cycle, 'cycle', return_value={'status':status}):
                self.assertEqual(cli(knowledge_cycle, '--execute')[0], code)

    def test_bad_lesson_schema(self):
        original = json.loads(LESSONS.read_text())
        changes = [('id',''),('phrases',['one']),('fields',{}),('fields',{'X':[0,1]}),('expression',True)]
        for key, value in changes:
            with self.subTest(key=key, value=value):
                data = copy.deepcopy(original)
                data[0][key] = value
                with self.assertRaises(ValueError): lesson_engine.load(self.write('lessons.json',data))
        for data in [[],[{},{}]]:
            with self.assertRaises(ValueError): lesson_engine.load(self.write('lessons.json',data))
        path = self.root/'large.json'
        path.write_bytes(b' '*65537)
        with self.assertRaises(ValueError): lesson_engine.load(path)

    def test_expression_rejections(self):
        for node in ['unknown', [], ['div',1], ['exp',1000], True]:
            with self.subTest(node=node), self.assertRaises(ValueError):
                lesson_engine.expression(node,{})
        node = 1
        for _ in range(14): node = ['add',node,1]
        with self.assertRaises(ValueError): lesson_engine.expression(node,{})
        with self.assertRaises(ValueError): lesson_engine.Student(lesson_engine.load(LESSONS),epochs=0)
        student = lesson_engine.Student(lesson_engine.load(LESSONS))
        with self.assertRaises(ValueError): student.answer(None,{})

    def test_exam_rejections(self):
        original = json.loads(EXAM.read_text())
        for key, value in [('id',''),('question',''),('values',[]),('expected',{}),('expected',{'concept':'','unit':'x','value':1})]:
            with self.subTest(key=key,value=value):
                case = dict(original[0], **{key:value})
                with self.assertRaises(ValueError): lesson_exam.read_cases(self.write('exam.json',[case]))
        with self.assertRaises(ValueError): lesson_exam.read_cases(self.write('exam.json',[]))
        with self.assertRaises(ValueError): lesson_exam.read_cases(self.write('exam.json',[{}]))
        path = self.root/'large.json'
        path.write_bytes(b' '*65537)
        with self.assertRaises(ValueError): lesson_exam.read_cases(path)

    def test_invalid_checkpoint_schema(self):
        path = self.root/'weights.json'
        lesson_checkpoint.save(LESSONS,path)
        envelope = json.loads(path.read_text())
        for obj in [{}, {'payload':{},'sha256':'invalid'}]:
            path.write_text(json.dumps(obj))
            with self.assertRaises(ValueError): lesson_checkpoint.restore(LESSONS,path)
        for key,value in [('epochs',0),('weights',[[0]])]:
            data = copy.deepcopy(envelope)
            data['payload'][key] = value
            data['sha256'] = lesson_checkpoint.digest(data['payload'])
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError): lesson_checkpoint.restore(LESSONS,path)
        data = copy.deepcopy(envelope)
        data['payload']['weights'][0].pop()
        data['sha256'] = lesson_checkpoint.digest(data['payload'])
        path.write_text(json.dumps(data))
        with self.assertRaises(ValueError): lesson_checkpoint.restore(LESSONS,path)

    def test_invalid_source_reports(self):
        evidence = source_intake.inspect('molarity',b'<p>molarity evidence</p>')
        for key,value in [('bytes',0),('observed_at','2026-01-01'),('license_review_required',False),('candidate_excerpts',[123])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                source_review.read_report(self.write('source.json',dict(evidence,**{key:value})))
        with self.assertRaises(ValueError): source_review.read_report(self.write('source.json',{}))
        with self.assertRaises(ValueError): source_review.review(LESSONS,[])

    def test_invalid_profession_configs(self):
        config = profession_network.read_json(ROOT/'professions.json')
        for name in config['catalogs']:
            (self.root/name).write_bytes((ROOT/name).read_bytes())
        for key,value in [('catalogs',[]),('professions',[]),('professions',[{}]),('professions',[{'id':'BAD','topics':['x'],'concepts':['density','moles']}]),('professions',[{'id':'a','topics':['x'],'concepts':['missing','moles']}]),('links',None),('links',[{}]),('links',[{'from':'density','to':'moles','field':'mass_g','unit':'bad'}])]:
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                profession_network.configure(self.write('network.json',dict(config,**{key:value})))
        with self.assertRaises(ValueError): profession_network.configure(self.write('network.json',{}))
        other = json.loads((ROOT/'mathematics_lessons.json').read_text())
        other[0]['id'] = 'density'
        self.write('mathematics_lessons.json',other)
        with self.assertRaisesRegex(ValueError,'conflicting'): profession_network.configure(self.write('network.json',config))

    def test_invalid_profession_requests(self):
        network,_ = profession_network.train(ROOT/'professions.json',self.root)
        with self.assertRaises(ValueError): network.ask('',{})
        with self.assertRaises(ValueError): profession_network.Professionals(network.registry,network.students,network.links,0)
        with self.assertRaises(ValueError): network.plan([{}])
        steps = profession_network.read_json(ROOT/'profession_plan.json')
        steps[0]['profession'] = 'unknown'
        with self.assertRaises(ValueError): network.plan(steps)
        steps = profession_network.read_json(ROOT/'profession_plan.json')
        steps[1]['values']['volume_ml'] = 30
        with self.assertRaises(ValueError): network.plan(steps)
