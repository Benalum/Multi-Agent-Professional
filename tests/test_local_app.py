import contextlib
import io
import json
from pathlib import Path
import tempfile
import subprocess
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

    def test_expand_curriculum_without_code_changes(self):
        self.app.ask('How does classical conditioning associate stimuli?')
        before=self.app.ask('Explain neuroscience and synaptic transmission')
        self.assertEqual(before['status'],'research_required')
        app=LocalMAP(self.root,ROOT,ROOT/'expanded_definitions.json')
        result=app.ask('Explain neuroscience and synaptic transmission')
        self.assertEqual(result['status'],'candidate_answer')
        self.assertEqual(result['answer']['concept'],'synaptic_transmission')
        candidates=result['recruitment']['candidates']
        self.assertEqual(candidates['psychology']['origin'],'restored')
        self.assertEqual(candidates['biology']['origin'],'trained')
        self.assertEqual(candidates['neuroscience']['origin'],'trained')
        self.assertEqual(app.ask('Explain neuroscience and synaptic transmission')['recruitment']['candidates']['neuroscience']['origin'],'restored')
        r=app.cycle()
        self.assertEqual(set(r['evaluations']),{'psychology','behavioral_psychology','biology','neuroscience'})
        self.assertEqual(r['evaluations']['neuroscience']['benchmark']['total'],4)
        self.assertNotIn('revision',r['evaluations']['neuroscience'])
        self.assertFalse(r['promotion_authorized'])

    def test_cycle_discovery_reuse(self):
        from map_core.education_discovery import run, DiscoveryStore
        from map_core.literature import Publication
        from map_core.profession_gaps import GapStore
        from unittest.mock import Mock
        self.app.ask('Explain neuroscience and synaptic transmission')
        client=Mock()
        client.search.return_value=(Publication('https://openalex.org/W123','Synthetic fixture',None,'cc-by',None,'metadata_only','time'),)
        calls=[]
        def runner(args,**kw):
            calls.append(args)
            def option(flag): return args[args.index(flag)+1]
            candidates=[args[i+1] for i,v in enumerate(args) if v=='--candidate']
            report=run(GapStore(option('--database')),option('--taxonomy'),option('--manifest'),option('--profession'),output=DiscoveryStore(option('--reports')),execute=True,client=client,candidates=candidates)
            json.dump(report,kw['stdout'])
            return subprocess.CompletedProcess(args,0)
        result=self.app.cycle(discover=True,runner=runner)
        self.assertEqual(len(calls),2)
        self.assertEqual({j['profession'] for j in result['discovery_jobs']},{'biology','neuroscience'})
        self.assertTrue(all(j['status']=='review_required' for j in result['discovery_jobs']))
        result=LocalMAP(self.root,ROOT).cycle(discover=True,runner=runner)
        self.assertEqual(len(calls),2)
        self.assertTrue(all(j['origin']=='restored' for j in result['discovery_jobs']))

    def test_cycle_discovery_failure(self):
        self.app.ask('Explain neuroscience and synaptic transmission')
        def runner(args,**kw):
            raise subprocess.TimeoutExpired(args,60)
        result=self.app.cycle(discover=True,runner=runner)
        self.assertEqual(len(result['discovery_jobs']),2)
        self.assertTrue(all(j['status']=='discovery_attention_required' for j in result['discovery_jobs']))

    def test_cli(self):
        for args in (['ask','How does classical conditioning associate stimuli?'],['status'],['cycle'],['demo']):
            with patch('sys.argv',['app','--root',str(self.root),'--examples',str(ROOT),*args]),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(),0)
            self.assertIsInstance(json.loads(out.getvalue()),dict)
