import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.profession_discovery import discover, load_taxonomy
from map_core.profession_gaps import GapStore, main
from map_core.recruitment import recruit

ROOT=Path(__file__).resolve().parents[1]/'examples'


class GapTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'profession_gaps.sqlite'
        self.store=GapStore(self.path)
        self.nodes=load_taxonomy(ROOT/'profession_taxonomy.json')

    def test_distinct_requests_and_restart(self):
        a=discover('Explain neuroscience',self.nodes,[])
        b=discover('What is synaptic transmission?',self.nodes,[])
        for proposal in (a,a,b):
            r=self.store.record(proposal,['biology','neuroscience'])
        self.assertEqual(r['total_observations'],4)
        rows=GapStore(self.path).priorities()['historical_gaps']
        self.assertEqual([(r['profession'],r['distinct_requests']) for r in rows],[('biology',2),('neuroscience',2)])
        self.assertFalse(self.store.priorities()['promotion_authorized'])
        self.assertEqual(self.store.priorities('a'*64)['historical_gaps'],[])
        self.assertEqual(len(self.store.priorities(a['taxonomy_sha256'],1)['historical_gaps']),1)

    def test_unknown_and_budget(self):
        a=discover('Who wrote Hamlet?',self.nodes,[])
        self.store.record(a,[])
        b=discover('classical conditioning',self.nodes,[],1)
        self.store.record(b,['behavioral_sciences'])
        rows=self.store.priorities()['historical_gaps']
        self.assertEqual({(r['profession'],r['reason']) for r in rows},{('unclassified','taxonomy_gap'),('behavioral_sciences','coordination_required'),('psychology','budget_deferred'),('behavioral_psychology','budget_deferred')})

    def test_invalid_and_quota(self):
        a=discover('Explain neuroscience',self.nodes,[])
        for proposal,missing in [(dict(a,question_sha256='bad'),[]),(a,['unknown']),(dict(a,deferred=['BAD']),[]),(dict(a,requested=[{'id':'biology','status':'approved'}]),['biology'])]:
            with self.assertRaises(ValueError): self.store.record(proposal,missing)
        for taxonomy,limit in [('bad',1),(None,0),(None,True)]:
            with self.assertRaises(ValueError): self.store.priorities(taxonomy,limit)
        with patch('map_core.profession_gaps.MAX_OBSERVATIONS',1):
            with self.assertRaisesRegex(ValueError,'quota'): self.store.record(a,['biology','neuroscience'])
        self.assertEqual(self.store.priorities()['historical_gaps'],[])

    def test_recruitment_records_unresolved_only(self):
        args=(ROOT/'profession_taxonomy.json',['chemistry','mathematics','physics'],ROOT/'psychology_definitions.json',self.root)
        r=recruit('How does classical conditioning associate stimuli?',*args)
        self.assertEqual(r['gap_observations']['new_observations'],1)
        r=recruit('Explain neuroscience and synaptic transmission',*args)
        self.assertEqual(r['gap_observations']['new_observations'],4)
        self.assertEqual(r['candidates']['psychology']['origin'],'restored')
        rows=self.store.priorities()['historical_gaps']
        self.assertEqual(rows[0]['profession'],'behavioral_sciences')
        self.assertEqual(rows[0]['distinct_requests'],2)
        self.assertNotIn('psychology',[r['profession'] for r in rows])

    def test_cli(self):
        out=io.StringIO()
        with patch('sys.argv',['gaps','--database',str(self.path)]),contextlib.redirect_stdout(out): main()
        self.assertEqual(json.loads(out.getvalue())['historical_gaps'],[])
        with patch('sys.argv',['gaps','--database',str(self.root/'missing.sqlite')]),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit): main()
