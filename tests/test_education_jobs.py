import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.education_jobs import plan, main
from map_core.profession_discovery import discover, load_taxonomy
from map_core.profession_gaps import GapStore

ROOT = Path(__file__).resolve().parents[1] / 'examples'
TAX = ROOT / 'profession_taxonomy.json'
MANIFEST = ROOT / 'expansion_sources.json'


class EducationJobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'gaps.sqlite'
        self.store = GapStore(self.path)
        self.nodes = load_taxonomy(TAX)

    def record(self, question, available=()):
        p = discover(question, self.nodes, available)
        self.store.record(p, [r['id'] for r in p['requested']])

    def test_parent_order_and_candidate(self):
        self.record('Explain neuroscience')
        result = plan(self.store, TAX, MANIFEST, ['psychology'])
        jobs = {j['profession']: j for j in result['jobs']}
        names = list(jobs)
        for name, job in jobs.items():
            self.assertTrue(all(names.index(p) < names.index(name) for p in job['parents']))
            self.assertFalse(job['execution_authorized'])
        self.assertEqual(jobs['psychology']['action'], 'evaluate_research_candidate')
        self.assertEqual(jobs['neuroscience']['action'], 'discover_academic_sources')
        self.assertEqual(jobs['neuroscience']['parents'], ['biology','psychology'])
        self.assertEqual(jobs['biology']['source_candidates'], [])
        self.assertFalse(result['training_authorized'])
        self.assertFalse(result['promotion_authorized'])

    def test_sources_budget_and_stable_ids(self):
        self.record('classical conditioning')
        result = plan(self.store, TAX, MANIFEST)
        jobs = result['jobs']
        self.assertEqual([j['profession'] for j in jobs], ['behavioral_sciences','psychology','behavioral_psychology'])
        self.assertEqual(jobs[1]['action'], 'acquire_and_review_sources')
        self.assertIn('psychology_learning', jobs[1]['source_candidates'])
        self.assertEqual(jobs[2]['source_candidates'], ['classical_conditioning','operant_conditioning'])
        self.record('classical conditioning and reinforcement')
        next_run = plan(self.store, TAX, MANIFEST, max_jobs=2)
        self.assertEqual(next_run['deferred'], ['behavioral_psychology'])
        self.assertEqual([j['job_id'] for j in next_run['jobs']], [j['job_id'] for j in jobs[:2]])

    def test_empty_and_unclassified(self):
        self.assertEqual(plan(self.store, TAX, MANIFEST)['jobs'], [])
        self.record('Who wrote Hamlet?')
        r = plan(self.store, TAX, MANIFEST)
        self.assertEqual(r['jobs'], [])
        self.assertEqual(r['unclassified_requests'], 1)

    def test_invalid_input(self):
        for n in (0, 33, True):
            with self.assertRaises(ValueError): plan(self.store, TAX, MANIFEST, max_jobs=n)
        with self.assertRaises(ValueError): plan(self.store, TAX, MANIFEST, ['BAD'])

    def test_cli(self):
        out = io.StringIO()
        with patch('sys.argv',['jobs','--database',str(self.path),'--taxonomy',str(TAX),'--manifest',str(MANIFEST)]), contextlib.redirect_stdout(out): main()
        self.assertEqual(json.loads(out.getvalue())['jobs'], [])
        with patch('sys.argv',['jobs','--database',str(self.path)+'missing']), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): main()
