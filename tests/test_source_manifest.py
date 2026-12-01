import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from map_core import source_manifest as sm

ROOT = Path(__file__).resolve().parents[1]/'examples'


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.sources = sm.load_manifest(ROOT/'profession_sources.json')
        self.spec = self.sources['linear_equation']
        self.raw = b'<p>A linear equation example.</p><math><mi>x</mi><mo>=</mo><mn>2</mn></math>'

    def test_multidisciplinary(self):
        self.assertEqual(set(self.sources),{'molarity','linear_equation','constant_acceleration'})
        self.assertEqual(self.sources['constant_acceleration']['professions'],['physics','mathematics'])
        report = sm.inspect(self.spec,self.raw)
        self.assertEqual(report['matching_paragraphs'],1)
        self.assertEqual(report['equation_candidates'],['x=2'])
        self.assertEqual(report['source_sha256'],hashlib.sha256(self.raw).hexdigest())
        self.assertFalse(report['pin_matched'])
        self.assertFalse(report['training_authorized'])
        self.assertFalse(report['scientific_review_completed'])
        self.assertTrue(report['license_review_required'])

    def test_pin(self):
        spec = dict(self.spec,expected_sha256=hashlib.sha256(self.raw).hexdigest())
        self.assertTrue(sm.inspect(spec,self.raw)['pin_matched'])
        with self.assertRaisesRegex(ValueError,'pinned source changed'): sm.inspect(spec,self.raw+b'x')

    def test_empty(self):
        self.assertEqual(sm.inspect(self.spec,b'<p>unrelated</p>')['status'],'no_evidence_found')
        for raw in (b'',b'x'*(sm.MAX_BYTES+1),'text'):
            with self.assertRaises(ValueError): sm.inspect(self.spec,raw)

    def test_invalid(self):
        for change in ({'book':'../private'},{'page':'x?token=secret'},{'id':'BAD'},{'professions':[]},{'concepts':['x','x']},{'marker':''},{'expected_sha256':'bad'},{'training_authorized':True}):
            with self.subTest(change=change), self.assertRaises(ValueError): sm.validate(dict(self.spec,**change))

    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'manifest.json'
            for records in ([],[self.spec,self.spec],[self.spec,dict(self.spec,id='duplicate')]):
                path.write_text(json.dumps(records))
                with self.assertRaises(ValueError): sm.load_manifest(path)

    def test_transport(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = sm.validate(self.spec)
        response.headers.get_content_type.return_value = 'text/html'
        response.headers.get.return_value = 'identity'
        response.read.return_value = self.raw
        self.assertEqual(sm.acquire(self.spec,opener=opener)['status'],'review_required')
        response.read.assert_called_once_with(sm.MAX_BYTES+1)
        response.geturl.return_value = 'https://example.com/'
        with self.assertRaisesRegex(ValueError,'unexpected'): sm.acquire(self.spec,opener=opener)

    def test_cli(self):
        def run(*args):
            out = io.StringIO()
            with patch('sys.argv',['manifest','--manifest',str(ROOT/'profession_sources.json'),*args]),contextlib.redirect_stdout(out): sm.main()
            return json.loads(out.getvalue())
        self.assertEqual(len(run()['sources']),3)
        self.assertEqual(len(run('--source','molarity')['sources']),1)
        with patch.object(sm,'acquire',return_value={'status':'review_required'}):
            self.assertEqual(run('--source','linear_equation','--execute')['status'],'review_required')
        for args in (('--execute',),('--source','unknown')):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): run(*args)
