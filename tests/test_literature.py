import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import MagicMock
from map_core.literature import parse_work, OpenAlex, LiteratureStore

def work(**kwargs):
    w={'id':'https://openalex.org/W123','title':'Synthetic test article','doi':'https://doi.org/10.1234/TEST','is_retracted':False,'is_pulled':False,'best_oa_location':{'is_oa':True,'license':'cc-by','pdf_url':'https://example.org/test.pdf'}}
    w.update(kwargs)
    return w

class LiteratureTests(unittest.TestCase):
    def test_candidate(self):
        p=parse_work(work())
        self.assertEqual(p.status,'license_review_required')
        self.assertEqual(p.doi,'10.1234/test')
    def test_retracted(self):
        self.assertEqual(parse_work(work(is_retracted=True)).status,'excluded')
        self.assertEqual(parse_work(work(is_pulled=True)).status,'excluded')
    def test_missing_flags(self):
        self.assertEqual(parse_work(work(is_pulled=None)).status,'metadata_only')
    def test_no_license(self):
        self.assertEqual(parse_work(work(best_oa_location={'is_oa':True})).status,'metadata_only')
    def test_invalid_id(self):
        with self.assertRaises(ValueError): parse_work(work(id='invalid'))
    def test_store(self):
        with tempfile.TemporaryDirectory() as t:
            s=LiteratureStore(Path(t)/'papers.db')
            s.save([parse_work(work())])
            s.save([parse_work(work(is_retracted=True))])
            self.assertEqual(len(s.load()),1)
            self.assertEqual(s.load()[0].status,'excluded')
    def test_search(self):
        a=OpenAlex()
        a.opener=MagicMock()
        a.opener.open.return_value.__enter__.return_value.read.return_value=json.dumps({'results':[work()]}).encode()
        self.assertEqual(len(a.search('organic chemistry',1)),1)
        self.assertIn('search=organic+chemistry',a.opener.open.call_args.args[0].full_url)
    def test_limits(self):
        a=OpenAlex()
        with self.assertRaises(ValueError): a.search('x',51)
        with self.assertRaises(ValueError): a.search('')
