import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.local_app import LocalMAP, main

ROOT=Path(__file__).resolve().parents[1]/'examples'


class LocalAppTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.app=LocalMAP(self.root,ROOT)

    def test_numerical_persistence(self):
        q='Find density from sample mass and volume'
        values={'mass_g':81,'volume_ml':30}
        a=self.app.ask(q,values)
        self.assertEqual(a['answer']['value'],2.7)
        self.assertEqual(a['numerical_models']['chemistry']['origin'],'trained')
        with patch('map_core.local_app.save',side_effect=AssertionError('retraining')):
            b=LocalMAP(self.root,ROOT).ask(q,values)
        self.assertEqual(b['numerical_models']['chemistry']['origin'],'restored')
        self.assertEqual(a['answer'],b['answer'])
        self.assertEqual(self.app.ask(q)['status'],'research_required')

    def test_recruit_and_cycle(self):
        a=self.app.ask('How does classical conditioning associate stimuli?')
        self.assertEqual(a['answer']['concept'],'classical_conditioning')
        b=LocalMAP(self.root,ROOT).ask('Explain neuroscience and synaptic transmission')
        self.assertEqual(b['status'],'research_required')
        self.assertIsNone(b['answer'])
        self.assertEqual(b['recruitment']['candidates']['psychology']['origin'],'restored')
        state=self.app.status()
        self.assertEqual(set(state['definition_candidates']),{'psychology','behavioral_psychology'})
        r=self.app.cycle()
        self.assertEqual(r['status'],'research_cycle_complete')
        self.assertEqual(set(r['numerical_evaluations']),{'chemistry','mathematics','physics'})
        self.assertTrue(all(not e['promotion_authorized'] for e in r['numerical_evaluations'].values()))
        self.assertEqual(r['evaluations']['psychology']['benchmark']['learned_correct'],7)
        self.assertEqual(r['evaluations']['psychology']['revision']['status'],'retain_baseline_for_research')
        self.assertTrue(Path(r['report_path']).is_file())
        self.assertFalse(r['promotion_authorized'])
        r2=self.app.cycle()
        self.assertEqual(r2['evaluations']['psychology']['revision']['candidate_origin'],'restored')

    def test_unknown_and_invalid(self):
        self.assertEqual(self.app.ask('Who wrote Hamlet?')['status'],'research_required')
        self.assertEqual(self.app.cycle()['evaluations'],{})
        for question,values in (('',None),('density',[]),('x'*2001,None)):
            with self.assertRaises(ValueError): self.app.ask(question,values)
        self.app.numerical('chemistry')
        folder=next((self.root/'numerical'/'chemistry').iterdir())
        (folder/'lessons.json').write_text('[]')
        with self.assertRaisesRegex(ValueError,'curriculum mismatch'): self.app.numerical('chemistry')

    def test_cli(self):
        for args in (['ask','How does classical conditioning associate stimuli?'],['status'],['cycle'],['demo']):
            with patch('sys.argv',['app','--root',str(self.root),'--examples',str(ROOT),*args]),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(),0)
            self.assertIsInstance(json.loads(out.getvalue()),dict)
