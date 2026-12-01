import tempfile
import unittest
from pathlib import Path
from map_core.checkpoints import CheckpointStore
from map_core.lifecycle import Lifecycle

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.s=CheckpointStore(self.root/'models')
        self.a=self.s.capture('math','base',b'old')
        self.b=self.s.capture('math','base',b'new',self.a)
        self.l=Lifecycle(self.root/'state.db',self.s)
    def select(self,c,previous,**kwargs):
        self.l.select('math',c,expected_current=previous,approval='synthetic operator reference',**kwargs)
    def test_rollback(self):
        self.select(self.a,None)
        self.select(self.b,self.a)
        self.select(self.a,self.b,action='rollback')
        self.assertEqual(Lifecycle(self.root/'state.db',self.s).current('math'),self.a)
        self.assertEqual(len(self.l.history('math')),3)
    def test_stale(self):
        self.select(self.a,None)
        with self.assertRaises(ValueError): self.select(self.b,None)
    def test_approval(self):
        with self.assertRaises(ValueError): self.l.select('math',self.a,expected_current=None,approval='')
    def test_wrong_expert(self):
        c=self.s.capture('organic','base',b'other')
        with self.assertRaises(ValueError): self.select(c,None)
    def test_wrong_base(self):
        self.select(self.a,None)
        c=self.s.capture('math','other',b'other')
        with self.assertRaises(ValueError): self.select(c,self.a)
    def test_invalid_rollback(self):
        self.select(self.a,None)
        with self.assertRaises(ValueError): self.select(self.b,self.a,action='rollback')
    def test_config_limit(self):
        with self.assertRaises(ValueError): CheckpointStore(self.root/'limited',limits={'checkpoint_bytes':1}).capture('math','base',b'large')
