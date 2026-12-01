import unittest
import hashlib
from dataclasses import replace
from map_core.datasets import ReviewedDocument,prepare_manifest,manifest_digest
from map_core.evaluation import ExamItem
from map_core.literature import Publication

class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.content=b'Organic reaction mechanisms'
        self.p=Publication('W1','Organic chemistry',None,'cc-by','https://example.org','license_review_required','test')
        self.review=ReviewedDocument('W1',hashlib.sha256(self.content).hexdigest(),'test reviewer','test permission')
        self.exam=[ExamItem('1','What is entropy?','A')]
    def run_manifest(self,docs,**kwargs):
        return prepare_manifest('organic',docs,{'W1':self.p},self.exam,**kwargs)
    def test_candidate(self):
        m=self.run_manifest([(self.review,self.content)])
        self.assertEqual(len(m['candidates']),1)
        self.assertFalse(m['training_authorized'])
        self.assertEqual(len(manifest_digest(m)),64)
    def test_duplicate(self):
        m=self.run_manifest([(self.review,self.content)]*2)
        self.assertEqual(m['rejected'][0]['reason'],'duplicate_content')
    def test_retraction(self):
        self.p=replace(self.p,status='excluded')
        self.assertEqual(self.run_manifest([(self.review,self.content)])['rejected'][0]['reason'],'metadata_ineligible')
    def test_review(self):
        self.assertEqual(self.run_manifest([(replace(self.review,reviewer=''),self.content)])['rejected'][0]['reason'],'review_missing')
    def test_hash(self):
        self.assertEqual(self.run_manifest([(self.review,b'changed')])['rejected'][0]['reason'],'digest_mismatch')
    def test_overlap(self):
        content=b'What is entropy?'
        review=replace(self.review,sha256=hashlib.sha256(content).hexdigest())
        self.assertEqual(self.run_manifest([(review,content)])['rejected'][0]['reason'],'question_overlap')
    def test_size(self):
        self.assertEqual(self.run_manifest([(self.review,self.content)],limits={'document_bytes':1})['rejected'][0]['reason'],'invalid_content')
    def test_batch(self):
        with self.assertRaises(ValueError): self.run_manifest([(self.review,self.content)]*2,limits={'curriculum_assignments':1})
