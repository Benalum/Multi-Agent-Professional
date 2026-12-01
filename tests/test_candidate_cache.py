import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from map_core.candidate_cache import get_candidate
from map_core.lesson_checkpoint import digest
from map_core.recruitment import load_definitions, recruit

ROOT = Path(__file__).resolve().parents[1]/'examples'


class CandidateCacheTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.records,self.professions = load_definitions(ROOT/'psychology_definitions.json')
        self.keys = self.professions['psychology']

    def get(self, records=None):
        return get_candidate(self.root,'psychology',self.records if records is None else records,self.keys)

    def test_restore_without_training(self):
        a,path,origin = self.get()
        self.assertEqual(origin,'trained')
        with patch('map_core.candidate_cache.Student.__init__',side_effect=AssertionError('retraining')):
            b,path2,origin = self.get()
        self.assertEqual((path,origin),(path2,'restored'))
        self.assertEqual(a.weights,b.weights)

    def test_changed_content_creates_new_version(self):
        _,a,_ = self.get()
        records = copy.deepcopy(self.records)
        records[self.keys[0]][0]['content']['statement'] += ' Updated.'
        _,b,origin = self.get(records)
        self.assertNotEqual(a,b)
        self.assertEqual(origin,'trained')
        self.assertTrue(a.exists())

    def test_invalid_cache_fails_closed(self):
        _,path,_ = self.get()
        original = json.loads(path.read_text())
        for bad in ({},dict(original,sha256='bad')):
            path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError): self.get()
        for weights in ([],[[0]]*len(self.keys),[[True]*33]*len(self.keys)):
            data = copy.deepcopy(original)
            data['payload']['weights'] = weights
            data['sha256'] = digest(data['payload'])
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError): self.get()

    def test_recruit_across_questions(self):
        args = (ROOT/'profession_taxonomy.json',['chemistry','mathematics','physics'],ROOT/'psychology_definitions.json',self.root)
        first = recruit('How does classical conditioning associate stimuli?',*args)
        second = recruit('Explain neuroscience and synaptic transmission',*args)
        a,b = first['candidates']['psychology'],second['candidates']['psychology']
        self.assertEqual((a['origin'],b['origin']),('trained','restored'))
        self.assertEqual(a['checkpoint'],b['checkpoint'])
        self.assertEqual(b['answer']['status'],'abstain')
        self.assertIn('neuroscience',second['unresolved'])
        self.assertFalse(b['deployment_authorized'])
