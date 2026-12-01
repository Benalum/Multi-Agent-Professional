import unittest
import tempfile
import sqlite3
from pathlib import Path
from map_core.evaluation import ExamItem,evaluate
from map_core.research_records import ExperimentStore,screen_training

class RecordsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'research.db'
        self.items=[ExamItem('1','What is entropy?','A')]
        self.report=evaluate(self.items,lambda q:'A',model='mock',mode='test')
        self.store=ExperimentStore(self.path)
    def test_overlap(self):
        self.assertEqual(screen_training(['unrelated','Prefix WHAT IS   ENTROPY? suffix'],self.items),(1,))
    def test_empty_exam(self):
        with self.assertRaises(ValueError): screen_training(['text'],[])
    def test_persistence(self):
        digest=self.store.append(self.report)
        self.assertEqual(ExperimentStore(self.path).load(digest),self.report)
        self.assertEqual(self.store.append(self.report),digest)
    def test_missing(self):
        with self.assertRaises(KeyError): self.store.load('missing')
    def test_invalid(self):
        with self.assertRaises(ValueError): self.store.append({})
    def test_append_only(self):
        self.store.append(self.report)
        with sqlite3.connect(self.path) as db:
            for sql in ("DELETE FROM experiments","UPDATE experiments SET report='{}'"):
                with self.assertRaises(sqlite3.IntegrityError): db.execute(sql)
    def test_tamper_detection(self):
        digest=self.store.append(self.report)
        with sqlite3.connect(self.path) as db:
            db.execute('DROP TRIGGER experiments_no_update')
            db.execute("UPDATE experiments SET report='{}'")
        with self.assertRaises(ValueError): self.store.load(digest)
