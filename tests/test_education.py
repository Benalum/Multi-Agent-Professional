import tempfile
import unittest
from pathlib import Path
from dataclasses import replace
from map_core import Expert
from map_core.literature import Publication
from map_core.education import EducationStore,plan_curriculum

class EducationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'education.db'
        self.s=EducationStore(self.path)
        self.p=Publication('https://openalex.org/W1','Organic reaction','10.1234/test','cc-by','https://example.org/p.pdf','license_review_required','test')
    def test_plan_persists(self):
        self.s.plan('organic',self.p,'reaction')
        self.s.plan('organic',self.p,'reaction')
        self.assertEqual(len(EducationStore(self.path).transcript('organic')),1)
        self.assertEqual(self.s.transcript('organic')[0].status,'planned')
    def test_excluded(self):
        with self.assertRaises(ValueError): self.s.plan('organic',replace(self.p,status='excluded'),'reaction')
    def test_hash_and_duplicate(self):
        self.s.plan('organic',self.p,'reaction')
        digest=self.s.fingerprint('organic',self.p,'reaction',b'test')
        self.assertEqual(len(digest),64)
        self.assertEqual(self.s.fingerprint('organic',self.p,'reaction',b'test'),digest)
        self.assertEqual(self.s.unique_content('organic'),{digest})
        self.assertEqual(self.s.transcript('organic')[0].status,'fingerprinted')
    def test_changed_content(self):
        self.s.plan('organic',self.p,'reaction')
        self.s.fingerprint('organic',self.p,'reaction',b'old')
        with self.assertRaises(ValueError): self.s.fingerprint('organic',self.p,'reaction',b'new')
    def test_missing_assignment(self):
        with self.assertRaises(ValueError): self.s.fingerprint('organic',self.p,'reaction',b'test')
    def test_metadata_only(self):
        p=replace(self.p,status='metadata_only')
        self.s.plan('organic',p,'reaction')
        with self.assertRaises(ValueError): self.s.fingerprint('organic',p,'reaction',b'test')
    def test_curriculum(self):
        e=Expert('organic',frozenset({'reaction'}))
        self.assertEqual(plan_curriculum(self.s,e,[replace(self.p,status='excluded'),self.p]),1)
        self.assertEqual(len(self.s.transcript('organic')),1)
    def test_limit(self):
        e=Expert('organic',frozenset({'reaction'}))
        self.assertEqual(plan_curriculum(self.s,e,[self.p],0),0)
        with self.assertRaises(ValueError): plan_curriculum(self.s,e,[self.p],51)
