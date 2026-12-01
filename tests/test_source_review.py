import json
import tempfile
import unittest
from pathlib import Path
from map_core.source_intake import inspect, BASE
from map_core.source_review import review, read_report


class SourceReviewTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.report=self.root/'molarity.json'
        self.lessons=self.root/'lessons.json'
        self.data=inspect('molarity',b'<p>molarity describes concentration</p>')
        self.write()
        lessons=[dict(id=name,unit='mol/L',source='OpenStax Chemistry 2e: '+url,
                      assumptions='development fixture',phrases=['molar concentration '+name,'find '+name],
                      fields={'x':[0,10]},expression='x') for name,url in
                 [('molarity',BASE+'3-3-molarity'),('other',BASE+'1-4-measurements')]]
        self.lessons.write_text(json.dumps(lessons))

    def write(self): self.report.write_text(json.dumps(self.data))

    def test_coverage(self):
        r=review(self.lessons,[self.report])
        self.assertEqual(r['concepts_with_candidate_evidence'],1)
        self.assertEqual([c['status'] for c in r['concepts']],['review_required','source_not_acquired'])
        self.assertFalse(r['source_integrity_verified'])
        self.assertFalse(r['training_authorized'])
        self.assertFalse(r['promotion_authorized'])

    def test_empty_evidence(self):
        self.data=inspect('molarity',b'<p>unrelated</p>')
        self.write()
        self.assertEqual(review(self.lessons,[self.report])['concepts'][0]['status'],'no_evidence_found')

    def test_bad_url(self):
        self.data['url']='https://example.com/'
        self.write()
        with self.assertRaisesRegex(ValueError,'URL mismatch'): read_report(self.report)

    def test_forged_approval(self):
        self.data['training_authorized']=True
        self.write()
        with self.assertRaisesRegex(ValueError,'authorization'): read_report(self.report)

    def test_duplicate_source(self):
        with self.assertRaisesRegex(ValueError,'duplicate'): review(self.lessons,[self.report,self.report])

    def test_bad_hash(self):
        self.data['sha256']='not a hash'
        self.write()
        with self.assertRaisesRegex(ValueError,'fingerprint'): read_report(self.report)

    def test_status_mismatch(self):
        self.data['status']='no_evidence_found'
        self.write()
        with self.assertRaisesRegex(ValueError,'inconsistent'): read_report(self.report)

    def test_size(self):
        self.report.write_bytes(b' '*32769)
        with self.assertRaisesRegex(ValueError,'too large'): read_report(self.report)
