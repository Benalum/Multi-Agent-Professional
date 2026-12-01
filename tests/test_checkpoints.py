import tempfile
import unittest
from pathlib import Path
from map_core.checkpoints import CheckpointStore

class CheckpointTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.s=CheckpointStore(self.root)
    def test_restore(self):
        a=self.s.capture('organic','base',b'old')
        b=self.s.capture('organic','base',b'new',a)
        self.assertEqual(self.s.manifest(b)['parent'],a)
        self.assertEqual(CheckpointStore(self.root).restore(a),b'old')
        self.assertEqual(self.s.restore(b),b'new')
    def test_dedup(self):
        a=self.s.capture('organic','base',b'old')
        self.assertEqual(self.s.capture('organic','base',b'old'),a)
        self.s.capture('math','base',b'old')
        self.assertEqual(len(list(self.root.glob('*.adapter'))),1)
    def test_parent(self):
        a=self.s.capture('organic','base',b'old')
        with self.assertRaises(ValueError): self.s.capture('math','base',b'new',a)
    def test_tamper(self):
        a=self.s.capture('organic','base',b'old')
        (self.root/(self.s.manifest(a)['blob']+'.adapter')).write_bytes(b'bad')
        with self.assertRaises(ValueError): self.s.restore(a)
    def test_limit(self):
        with self.assertRaises(ValueError): CheckpointStore(self.root,1).capture('math','base',b'large')
    def test_invalid_id(self):
        with self.assertRaises(ValueError): self.s.restore('../secret')
