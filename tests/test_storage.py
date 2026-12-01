import tempfile
import unittest
from pathlib import Path
from map_core import Expert, Registry
from map_core.storage import RegistryStore

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'registry.sqlite'
        self.store = RegistryStore(self.path)
    def test_empty(self):
        self.assertEqual(self.store.load().experts, {})
    def test_restart(self):
        r = Registry()
        r.register(Expert('chemistry', frozenset({'mole', 'gas'}), .75))
        self.store.save(r)
        loaded = RegistryStore(self.path).load()
        self.assertEqual(loaded.experts, r.experts)
        self.assertEqual(loaded.route('gas')[0].name, 'chemistry')
    def test_remove_persisted(self):
        r = Registry()
        r.register(Expert('a', frozenset({'gas'})))
        self.store.save(r)
        r.remove('a')
        self.store.save(r)
        self.assertEqual(self.store.load().experts, {})
    def test_transaction_rollback(self):
        r = Registry()
        r.register(Expert('a', frozenset({'gas'})))
        self.store.save(r)
        r.experts['duplicate'] = r.experts['a']
        with self.assertRaises(Exception): self.store.save(r)
        self.assertEqual(list(self.store.load().experts), ['a'])
    def test_sql_text(self):
        r = Registry()
        name = "x'); DROP TABLE experts; --"
        r.register(Expert(name, frozenset({'gas'})))
        self.store.save(r)
        self.assertIn(name, self.store.load().experts)
