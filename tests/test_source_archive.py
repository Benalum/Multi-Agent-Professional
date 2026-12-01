import contextlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from map_core.source_archive import SourceArchive
from map_core.source_manifest import acquire, load_manifest, validate, main
from map_core.source_revision import propose
from map_core.shared_knowledge import KnowledgeStore

ROOT=Path(__file__).resolve().parents[1]/'examples'


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'sources.sqlite'
        self.archive=SourceArchive(self.path)
        self.spec=load_manifest(ROOT/'expansion_sources.json')['classical_conditioning']
        self.raw=b'<p>Classical conditioning synthetic evidence for testing.</p>'

    def test_persistence_and_deduplication(self):
        r=self.archive.capture(self.spec,self.raw)
        self.assertEqual(r,self.archive.capture(self.spec,self.raw))
        receipt=r['archive_receipt_sha256']
        self.assertEqual(SourceArchive(self.path).read(self.spec,receipt),self.raw)
        other=dict(self.spec,marker='conditioning')
        second=self.archive.capture(other,self.raw)
        self.assertNotEqual(receipt,second['archive_receipt_sha256'])
        with contextlib.closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM source_bytes').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM source_receipts').fetchone()[0],2)
        with self.assertRaises(ValueError): self.archive.read(other,receipt)
        self.assertFalse(r['training_authorized'])

    def test_quota_rollback(self):
        for name,limit in [('MAX_ARCHIVE_BYTES',1),('MAX_RECEIPTS',0)]:
            with patch('map_core.source_archive.'+name,limit),self.assertRaisesRegex(ValueError,'quota'):
                self.archive.capture(self.spec,self.raw)
        with contextlib.closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM source_bytes').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM source_receipts').fetchone()[0],0)
        with self.assertRaisesRegex(ValueError,'no candidate'): self.archive.capture(self.spec,b'<p>unrelated</p>')
        with self.assertRaises(KeyError): self.archive.read(self.spec,'0'*64)
        with self.assertRaises(ValueError): self.archive.read(self.spec,'bad')

    def test_tampering(self):
        r=self.archive.capture(self.spec,self.raw)
        receipt=r['archive_receipt_sha256']
        with contextlib.closing(sqlite3.connect(self.path)) as db,db:
            for table,column in [('source_bytes','raw'),('source_receipts','payload')]:
                with self.assertRaises(sqlite3.IntegrityError): db.execute(f'DELETE FROM {table}')
                with self.assertRaises(sqlite3.IntegrityError): db.execute(f"UPDATE {table} SET {column}='bad'")
            db.execute('DROP TRIGGER source_bytes_no_update')
            db.execute("UPDATE source_bytes SET raw=X'00'")
        with self.assertRaisesRegex(ValueError,'integrity'): self.archive.read(self.spec,receipt)
        with self.assertRaisesRegex(ValueError,'integrity'): self.archive.capture(self.spec,self.raw)
        with contextlib.closing(sqlite3.connect(self.path)) as db,db:
            db.execute('DROP TRIGGER source_receipts_no_update')
            db.execute("UPDATE source_receipts SET payload='{}'")
        with self.assertRaisesRegex(ValueError,'receipt integrity'): self.archive.read(self.spec,receipt)

    def test_transport_and_revision(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.geturl.return_value=validate(self.spec)
        response.headers.get_content_type.return_value='text/html'
        response.headers.get.return_value='identity'
        response.read.return_value=self.raw
        r=acquire(self.spec,opener=opener,archive=self.archive)
        raw=self.archive.read(self.spec,r['archive_receipt_sha256'])
        store=KnowledgeStore(self.root/'knowledge.sqlite')
        record={'concept':'classical_conditioning','kind':'definition','source':'unreviewed fixture','source_sha256':None,'content':{'statement':'Original fixture'}}
        version=store.publish([record],{'psychology':['classical_conditioning']})['snapshot']
        result=propose(store,version,'psychology','classical_conditioning',self.spec,raw,{'statement':'Synthetic proposed revision'})
        self.assertEqual(result['review_packet']['source_sha256'],r['source_sha256'])
        self.assertFalse(result['training_authorized'])
        self.assertEqual(store.curriculum(version,'psychology'),[record])

    def test_cli_opt_in(self):
        args=['manifest','--manifest',str(ROOT/'expansion_sources.json'),'--source','classical_conditioning','--archive',str(self.path)]
        with patch('sys.argv',args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit): main()
        with patch('sys.argv',args+['--execute']),patch('map_core.source_manifest.acquire',return_value={'status':'review_required'}) as mocked,contextlib.redirect_stdout(io.StringIO()) as out:
            main()
        self.assertIsInstance(mocked.call_args.kwargs['archive'],SourceArchive)
        self.assertEqual(json.loads(out.getvalue())['status'],'review_required')
