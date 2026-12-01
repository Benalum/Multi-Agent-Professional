import contextlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from map_core.shared_knowledge import KnowledgeStore, import_network, validate, main

ROOT = Path(__file__).resolve().parents[1]/'examples'


def definition(text='A scalar quantity'):
    return {'concept':'scalar','kind':'definition','source':'original development fixture',
            'source_sha256':None,'content':{'statement':text}}


class SharedKnowledgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'knowledge.sqlite'
        self.store = KnowledgeStore(self.path)

    def test_shared_import_and_restart(self):
        report = import_network(self.store,ROOT/'professions.json')
        self.assertEqual((report['unique_records'],report['curriculum_references']),(11,12))
        self.assertFalse(report['training_authorized'])
        restarted = KnowledgeStore(self.path)
        a,b = (restarted.curriculum(report['snapshot'],n) for n in ('chemistry','mathematics'))
        self.assertEqual(len(a),8)
        self.assertEqual(len(b),4)
        self.assertEqual(next(r for r in a if r['concept']=='first_order'),next(r for r in b if r['concept']=='first_order'))
        self.assertEqual(import_network(restarted,ROOT/'professions.json'),report)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM knowledge_records').fetchone()[0],11)

    def test_versions(self):
        old = self.store.publish([definition()],{'physics':['scalar']})
        new = self.store.publish([definition('A magnitude without direction')],{'physics':['scalar']})
        self.assertNotEqual(old['snapshot'],new['snapshot'])
        self.assertEqual(self.store.curriculum(old['snapshot'],'physics'),[definition()])
        self.assertEqual(self.store.curriculum(new['snapshot'],'physics'),[definition('A magnitude without direction')])

    def test_typed_records(self):
        records = [definition()]
        for kind, content in [('rule',{'condition':'if x','conclusion':'then y'}),('procedure',{'steps':'first check x'}),('algorithm',{'description':'iterate'}),('empirical_claim',{'statement':'observed x','scope':'sample only'})]:
            records.append(dict(definition(),concept=kind,kind=kind,content=content))
        report = self.store.publish(records,{'science':[r['concept'] for r in records]})
        self.assertEqual(self.store.curriculum(report['snapshot'],'science'),records)
        self.assertFalse(report['promotion_authorized'])

    def test_invalid_records(self):
        for changes in [{'kind':'invalid'},{'concept':'BAD'},{'source':''},{'source_sha256':'bad'},{'content':[]},{'content':{}},{'content':{'statement':'x'*4001}},{'kind':'equation'},{'training_authorized':True}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError): validate(dict(definition(),**changes))
        oversized = dict(definition(),kind='equation',content={'unit':'x'*17000,'assumptions':'x','phrases':[],'fields':{},'expression':1})
        with self.assertRaisesRegex(ValueError,'too large'): validate(oversized)

    def test_bad_references_no_write(self):
        for records,professions in [([],{}),([definition(),definition()],{'a':['scalar']}),([definition()],{}),([definition()],{'a':['missing']}),([definition()],{'a':['scalar','scalar']})]:
            with self.assertRaises(ValueError): self.store.publish(records,professions)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM knowledge_records').fetchone()[0],0)

    def test_append_only_and_tampering(self):
        report = self.store.publish([definition()],{'physics':['scalar']})
        with sqlite3.connect(self.path) as db:
            for table in ('knowledge_records','knowledge_snapshots'):
                for sql in (f'DELETE FROM {table}',f"UPDATE {table} SET payload='{{}}'"):
                    with self.assertRaises(sqlite3.IntegrityError): db.execute(sql)
            db.execute('DROP TRIGGER knowledge_records_no_update')
            db.execute("UPDATE knowledge_records SET payload='{}'")
        with self.assertRaisesRegex(ValueError,'integrity'): self.store.curriculum(report['snapshot'],'physics')
        with self.assertRaises(KeyError): self.store.record('missing')

    def test_cli(self):
        output = io.StringIO()
        with patch('sys.argv',['shared_knowledge','--database',str(self.path),'--config',str(ROOT/'professions.json')]),contextlib.redirect_stdout(output): main()
        self.assertEqual(json.loads(output.getvalue())['unique_records'],11)
