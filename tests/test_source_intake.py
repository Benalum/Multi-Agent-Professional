import hashlib
import unittest
from unittest.mock import MagicMock
from map_core.source_intake import BASE, MAX_BYTES, acquire, inspect, NoRedirect


class IntakeTests(unittest.TestCase):
    def test_evidence(self):
        raw = b'<p>Example: molarity describes solution concentration.</p>'
        r = inspect('molarity', raw)
        self.assertEqual(r['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(r['status'], 'review_required')
        self.assertFalse(r['training_authorized'])
        self.assertFalse(r['promotion_authorized'])

    def test_no_evidence(self):
        r = inspect('molarity', b'<script>molarity</script><p>other topic</p>')
        self.assertEqual(r['status'], 'no_evidence_found')

    def test_bounds(self):
        with self.assertRaises(ValueError): inspect('molarity', b'x'*(MAX_BYTES+1))
        with self.assertRaises(ValueError): inspect('unknown', b'')

    def test_transport(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = BASE+'3-3-molarity'
        response.headers.get_content_type.return_value = 'text/html'
        response.headers.get.return_value = 'identity'
        response.read.return_value = b'<p>molarity example</p>'
        self.assertEqual(acquire('molarity', opener=opener)['status'], 'review_required')
        response.read.assert_called_once_with(MAX_BYTES+1)
        self.assertEqual(opener.open.call_args.kwargs['timeout'],20)
        response.geturl.return_value = 'https://example.com/'
        with self.assertRaises(ValueError): acquire('molarity', opener=opener)

    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://example.com'))

    def test_excerpt_limit(self):
        r = inspect('molarity', b'<p>molarity '+b'word '*100+b'</p>')
        self.assertLessEqual(len(r['candidate_excerpts'][0].split()),18)
