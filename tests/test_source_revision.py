from pathlib import Path
import tempfile
import unittest
from map_core.shared_knowledge import KnowledgeStore
from map_core.source_manifest import load_manifest
from map_core.source_revision import propose

ROOT=Path(__file__).resolve().parents[1]/'examples'


class SourceRevisionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store=KnowledgeStore(Path(tmp.name)/'knowledge.sqlite')
        self.spec=load_manifest(ROOT/'expansion_sources.json')['classical_conditioning']
        self.record={'concept':'classical_conditioning','kind':'definition','source':'unreviewed original','source_sha256':None,'content':{'statement':'Original fixture'}}
        self.other=dict(self.record,concept='other')
        self.snapshot=self.store.publish([self.record,self.other],{'psychology':['classical_conditioning','other'],'behavioral_psychology':['classical_conditioning']})['snapshot']
        self.raw=b'<p>Classical conditioning synthetic evidence for tests.</p>'

    def run_revision(self,**changes):
        args=dict(store=self.store,snapshot=self.snapshot,profession='psychology',concept='classical_conditioning',spec=self.spec,raw=self.raw,content={'statement':'Proposed fixture'})
        return propose(**dict(args,**changes))

    def test_shared_immutable_revision(self):
        r=self.run_revision()
        self.assertEqual(r,self.run_revision())
        self.assertNotEqual(r['previous_snapshot'],r['candidate_snapshot'])
        self.assertEqual(r['affected_professions'],['behavioral_psychology','psychology'])
        self.assertEqual(self.store.curriculum(self.snapshot,'psychology'),[self.record,self.other])
        updated=self.store.curriculum(r['candidate_snapshot'],'psychology')
        self.assertEqual(updated[0]['content'],{'statement':'Proposed fixture'})
        self.assertEqual(updated[1],self.other)
        self.assertEqual(self.store.curriculum(r['candidate_snapshot'],'behavioral_psychology'),updated[:1])
        self.assertEqual(r['review_packet']['record_sha256'],r['candidate_record_sha256'])
        self.assertFalse(r['training_authorized'])
        self.assertFalse(r['promotion_authorized'])
        with self.assertRaisesRegex(ValueError,'unchanged'): self.run_revision(snapshot=r['candidate_snapshot'])

    def test_rejections(self):
        for changes in ({'profession':'BAD'},{'profession':'physics'},{'concept':'other'},{'raw':b'<p>unrelated</p>'},{'content':{'statement':''}},{'content':{'training_authorized':True}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.run_revision(**changes)
