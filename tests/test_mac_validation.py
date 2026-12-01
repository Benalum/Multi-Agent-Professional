import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from map_core.mac_validation import run, main
from map_core.source_manifest import load_manifest, inspect


class ValidationTests(unittest.TestCase):
    def test_offline(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def runner(args,**kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args,0)
            r=run(d,runner=runner)
            self.assertEqual(len(calls),1)
            self.assertEqual(r['status'],'development_checks_passed')
            self.assertEqual(r['knowledge']['unique_records'],13)
            self.assertEqual(r['physics']['answer']['value'],14)
            self.assertEqual(r['followup_recruitment']['candidates']['psychology']['origin'],'restored')
            self.assertIn('neuroscience',r['followup_recruitment']['unresolved'])
            self.assertEqual(r['gap_priorities']['historical_gaps'][0]['distinct_requests'],2)
            jobs={j['profession']:j for j in r['education_plan']['jobs']}
            self.assertEqual(jobs['neuroscience']['action'],'discover_academic_sources')
            self.assertEqual(jobs['psychology']['action'],'evaluate_research_candidate')
            self.assertEqual(set(r['definition_benchmarks']),{'psychology','behavioral_psychology'})
            self.assertEqual(r['definition_benchmarks']['psychology']['total'],16)
            self.assertEqual(r['education_feedback']['psychology']['objectives'][0]['action'],'improve_scope_rejection')
            self.assertFalse(r['education_feedback']['psychology']['training_authorized'])
            self.assertEqual(set(r['curriculum_revisions']),{'psychology','behavioral_psychology'})
            self.assertTrue(all(not revision['promotion_authorized'] for revision in r['curriculum_revisions'].values()))
            self.assertFalse(r['competency_verified'])
            self.assertFalse(r['promotion_authorized'])

    def test_failed_gate(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(d,runner=lambda args,**kw:subprocess.CompletedProcess(args,1))
            self.assertEqual(r['status'],'tests_failed')
            self.assertNotIn('models',r)
        with tempfile.TemporaryDirectory() as d:
            def timeout(args,**kw): raise subprocess.TimeoutExpired(args,120)
            self.assertEqual(run(d,runner=timeout)['status'],'tests_failed')

    def test_live_failure(self):
        with tempfile.TemporaryDirectory() as d:
            def runner(args,**kwargs):
                if 'classical_conditioning' in args: return subprocess.CompletedProcess(args,1)
                return subprocess.CompletedProcess(args,0)
            r=run(d,True,runner=runner)
            self.assertEqual(r['status'],'acquisition_attention_required')
            self.assertEqual(len(r['additional_acquisitions']),5)

    def test_live_success(self):
        sources=load_manifest('examples/expansion_sources.json')
        def runner(args,**kwargs):
            if '--source' in args:
                spec=sources[args[args.index('--source')+1]]
                evidence=inspect(spec,('<p>'+spec['marker']+'</p>').encode())
                json.dump(evidence,kwargs['stdout'])
            return subprocess.CompletedProcess(args,0)
        with tempfile.TemporaryDirectory() as d:
            r=run(d,True,runner=runner)
            self.assertEqual(r['status'],'development_checks_passed')
            self.assertEqual(len(r['additional_acquisitions']),5)
            self.assertTrue(all(e['matching_paragraphs']==1 for e in r['additional_acquisitions'].values()))

    def test_live_no_evidence(self):
        sources=load_manifest('examples/expansion_sources.json')
        def runner(args,**kwargs):
            if '--source' in args:
                spec=sources[args[args.index('--source')+1]]
                json.dump(inspect(spec,b'<p>unrelated</p>'),kwargs['stdout'])
            return subprocess.CompletedProcess(args,0)
        with tempfile.TemporaryDirectory() as d:
            r=run(d,True,runner=runner)
            self.assertEqual(r['status'],'acquisition_attention_required')
            self.assertEqual(r['additional_acquisitions']['linear_equation']['evidence_status'],'no_evidence_found')

    def test_discovery_failure(self):
        with tempfile.TemporaryDirectory() as d:
            def runner(args,**kw):
                return subprocess.CompletedProcess(args,1 if 'map_core.education_discovery' in args else 0)
            r=run(d,discover=True,runner=runner)
            self.assertEqual(r['status'],'discovery_attention_required')
            self.assertEqual(set(r['literature_discovery']),{'biology','neuroscience'})

    def test_discovery_success(self):
        from map_core.education_jobs import plan
        from map_core.profession_gaps import GapStore
        from map_core.lesson_checkpoint import digest
        def runner(args,**kw):
            if 'map_core.education_discovery' in args:
                name=args[args.index('--profession')+1]
                path=args[args.index('--database')+1]
                jobs=plan(GapStore(path),'examples/profession_taxonomy.json','examples/expansion_sources.json',['psychology'])['jobs']
                job=next(j for j in jobs if j['profession']==name)
                result={'profession':name,'job_id':job['job_id'],'training_authorized':False,'promotion_authorized':False,'status':'review_required','publications':[{'status':'metadata_only'}]}
                json.dump(dict(result,report_sha256=digest(result)),kw['stdout'])
            return subprocess.CompletedProcess(args,0)
        with tempfile.TemporaryDirectory() as d:
            r=run(d,discover=True,runner=runner)
            self.assertEqual(r['status'],'development_checks_passed')
            self.assertEqual(r['literature_discovery']['biology']['publications'],1)

    def test_cli(self):
        for status,code in [('development_checks_passed',0),('tests_failed',1)]:
            with patch('map_core.mac_validation.run',return_value={'status':status}),patch('sys.argv',['validation']),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(),code)
                self.assertEqual(json.loads(out.getvalue())['status'],status)
