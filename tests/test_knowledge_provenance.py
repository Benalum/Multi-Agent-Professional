import tempfile
from pathlib import Path
import unittest
import hashlib
from map_core.knowledge_provenance import packet, assess
from map_core.shared_knowledge import KnowledgeStore
from map_core.source_manifest import load_manifest, validate

ROOT=Path(__file__).resolve().parents[1]/'examples'


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store=KnowledgeStore(Path(tmp.name)/'knowledge.sqlite')
        self.spec=load_manifest(ROOT/'expansion_sources.json')['classical_conditioning']
        self.raw=b'<p>Classical conditioning: synthetic evidence for testing only.</p>'
        self.record={'concept':'classical_conditioning','kind':'definition','source':validate(self.spec),
                     'source_sha256':hashlib.sha256(self.raw).hexdigest(),'content':{'statement':'Synthetic research fixture'}}
        self.version=self.publish(self.record)

    def publish(self, record):
        return self.store.publish([record],{'psychology':['classical_conditioning']})['snapshot']

    def packet(self, **changes):
        args=dict(store=self.store,snapshot=self.version,profession='psychology',concept='classical_conditioning',spec=self.spec,raw=self.raw)
        return packet(**dict(args,**changes))

    def assess(self, reviews, **changes):
        args=dict(store=self.store,snapshot=self.version,profession='psychology',concept='classical_conditioning',spec=self.spec,raw=self.raw,reviews=reviews)
        return assess(**dict(args,**changes))

    def review(self,role='scientific',reviewer='reviewer_a',decision='accept'):
        return {'packet_sha256':self.packet()['packet_sha256'],'role':role,'reviewer':reviewer,'decision':decision,'reference':'synthetic test assertion, not real approval'}

    def test_binding_and_repeatability(self):
        p=self.packet()
        self.assertEqual(p,self.packet())
        self.assertEqual(p['source_sha256'],self.record['source_sha256'])
        self.assertFalse(p['training_authorized'])
        self.assertEqual(self.assess([])['missing_roles'],['rights','scientific'])
        self.assertEqual(self.assess([self.review()])['status'],'review_required')
        r=self.assess([self.review(),self.review('rights','reviewer_b')])
        self.assertEqual(r['status'],'review_assertions_complete')
        self.assertFalse(r['reviewer_identity_verified'])
        self.assertFalse(r['scientific_correctness_verified'])
        self.assertFalse(r['license_permission_verified'])
        self.assertFalse(r['training_authorized'])
        self.assertFalse(r['promotion_authorized'])

    def test_stale_review(self):
        review=self.review()
        new=self.publish(dict(self.record,content={'statement':'Changed fixture'}))
        self.assertNotEqual(self.packet(snapshot=new)['packet_sha256'],review['packet_sha256'])
        with self.assertRaisesRegex(ValueError,'packet mismatch'): self.assess([review],snapshot=new)
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'): self.packet(raw=self.raw+b' ')
        with self.assertRaisesRegex(ValueError,'packet mismatch'): self.assess([review],spec=dict(self.spec,marker='conditioning'))

    def test_missing_or_mismatched_evidence(self):
        for record in (dict(self.record,source_sha256=None),dict(self.record,source='https://example.org/')):
            with self.assertRaisesRegex(ValueError,'fingerprint mismatch'): self.packet(snapshot=self.publish(record))
        with self.assertRaisesRegex(ValueError,'associated'): self.packet(profession='physics')
        with self.assertRaisesRegex(ValueError,'invalid knowledge'): self.packet(snapshot='bad')
        with self.assertRaisesRegex(ValueError,'no candidate evidence'): self.packet(raw=b'<p>unrelated</p>')
        with self.assertRaisesRegex(ValueError,'not in snapshot'): self.packet(concept='other',spec=dict(self.spec,concepts=['other']))

    def test_review_validation(self):
        a=self.review()
        b=self.review('rights','reviewer_b')
        self.assertEqual(self.assess([a,dict(b,decision='reject')])['status'],'review_rejected')
        for reviews in (None,[a,a,a],[{}],[a,a],[a,dict(b,reviewer=a['reviewer'])],[dict(a,role='unknown')],[dict(a,decision='maybe')],[dict(a,reference='')],[dict(a,packet_sha256='bad')]):
            with self.subTest(reviews=reviews), self.assertRaises(ValueError): self.assess(reviews)
