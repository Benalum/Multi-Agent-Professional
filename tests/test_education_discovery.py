import contextlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import URLError
from map_core.education_discovery import DiscoveryStore, run, main
from map_core.literature import Publication
from map_core.profession_discovery import discover, load_taxonomy
from map_core.profession_gaps import GapStore

ROOT=Path(__file__).resolve().parents[1]/'examples'
TAX=ROOT/'profession_taxonomy.json'
MANIFEST=ROOT/'expansion_sources.json'


class DiscoveryWorkerTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.gaps=GapStore(self.path/'gaps.sqlite')
        p=discover('Explain neuroscience and synaptic transmission',load_taxonomy(TAX),[])
        self.gaps.record(p,[j['id'] for j in p['requested']])
        self.store=DiscoveryStore(self.path/'discovery.sqlite')
        self.client=Mock()
        self.publication=Publication('https://openalex.org/W123','Synthetic example',None,'cc-by','https://example.org/a.pdf','license_review_required','2026-12-01T00:00:00+00:00')
        self.client.search.return_value=(self.publication,)

    def run_job(self,**kwargs):
        return run(self.gaps,TAX,MANIFEST,'neuroscience',**kwargs)

    def test_dry_run(self):
        r=self.run_job(client=self.client)
        self.assertEqual(r['status'],'dry_run')
        self.assertIn('neuroscience',r['query'])
        self.assertNotIn('Explain',r['query'])
        self.client.search.assert_not_called()
        self.assertFalse(r['training_authorized'])

    def test_persistent_result(self):
        r=self.run_job(output=self.store,execute=True,client=self.client)
        self.client.search.assert_called_once_with(r['query'],5)
        self.assertEqual(r['status'],'review_required')
        self.assertFalse(r['promotion_authorized'])
        self.assertEqual(r['publications'][0]['status'],'license_review_required')
        saved=DiscoveryStore(self.path/'discovery.sqlite').read(r['report_sha256'])
        self.assertEqual(saved,{k:v for k,v in r.items() if k!='report_sha256'})
        self.assertEqual(self.store.append(saved),r['report_sha256'])
        with sqlite3.connect(self.path/'discovery.sqlite') as db:
            self.assertEqual(db.execute('SELECT count(*) FROM discovery_reports').fetchone()[0],1)
            with self.assertRaises(sqlite3.IntegrityError): db.execute('DELETE FROM discovery_reports')
            with self.assertRaises(sqlite3.IntegrityError): db.execute("UPDATE discovery_reports SET payload='{}'")
            db.execute('DROP TRIGGER discovery_no_update')
            db.execute("UPDATE discovery_reports SET payload='{}'")
        with self.assertRaisesRegex(ValueError,'integrity'): self.store.read(r['report_sha256'])

    def test_no_candidates_and_transport_failure(self):
        self.client.search.return_value=(Publication('https://openalex.org/W123','Excluded',None,None,None,'excluded','time'),)
        self.assertEqual(self.run_job(output=self.store,execute=True,client=self.client)['status'],'no_candidates')
        self.client.search.side_effect=URLError('network unavailable')
        r=self.run_job(output=self.store,execute=True,client=self.client)
        self.assertEqual(r['status'],'discovery_failed')
        self.assertEqual(r['error_type'],'URLError')
        self.assertNotIn('publications',r)
        self.assertFalse(r['training_authorized'])

    def test_invalid_results(self):
        for found in ([self.publication]*6,[{}],[self.publication,Publication(self.publication.identifier,'Conflicting',None,None,None,'metadata_only','time')],[Publication('id','x',None,None,None,'approved','time')]):
            self.client.search.return_value=found
            self.assertEqual(self.run_job(output=self.store,execute=True,client=self.client)['status'],'discovery_failed')

    def test_not_authorized_and_quota(self):
        for profession in ('psychology','behavioral_sciences','unknown','BAD'):
            with self.assertRaises(ValueError): run(self.gaps,TAX,MANIFEST,profession)
        with self.assertRaises(ValueError): self.run_job(execute=True)
        with self.assertRaises(KeyError): self.store.read('missing')
        with patch('map_core.education_discovery.MAX_REPORTS',0):
            with self.assertRaisesRegex(ValueError,'quota'): self.run_job(output=self.store,execute=True,client=self.client)

    def test_cli(self):
        out=io.StringIO()
        with patch('sys.argv',['discovery','--database',str(self.path/'gaps.sqlite'),'--profession','neuroscience','--taxonomy',str(TAX),'--manifest',str(MANIFEST)]),contextlib.redirect_stdout(out):
            self.assertEqual(main(),0)
        self.assertEqual(json.loads(out.getvalue())['status'],'dry_run')
