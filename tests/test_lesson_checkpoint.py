import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from map_core.lesson_checkpoint import save, restore, digest, MAX_BYTES
from map_core.lesson_engine import Student, load


class LessonCheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lessons = Path(tmp.name)/'lessons.json'
        self.lessons.write_bytes((Path(__file__).resolve().parents[1]/'examples/chemistry_lessons.json').read_bytes())
        self.checkpoint = Path(tmp.name)/'student.json'
        self.report = save(self.lessons,self.checkpoint)

    def alter(self, change, rehash=False):
        data = json.loads(self.checkpoint.read_text())
        change(data['payload'])
        if rehash: data['sha256'] = digest(data['payload'])
        self.checkpoint.write_text(json.dumps(data))

    def test_round_trip_without_training(self):
        original = Student(load(self.lessons))
        with patch.object(Student,'__init__',side_effect=AssertionError('unexpected training')):
            restored = restore(self.lessons,self.checkpoint)
        self.assertEqual(restored.weights,original.weights)
        self.assertEqual(restored.answer('material density mass volume',{'mass_g':81,'volume_ml':30})['value'],2.7)
        self.assertFalse(self.report['promotion_authorized'])

    def test_no_overwrite(self):
        before = self.checkpoint.read_bytes()
        with self.assertRaises(FileExistsError): save(self.lessons,self.checkpoint)
        self.assertEqual(before,self.checkpoint.read_bytes())

    def test_modified_curriculum(self):
        lessons = json.loads(self.lessons.read_text())
        lessons[0]['assumptions'] += ' changed'
        self.lessons.write_text(json.dumps(lessons))
        with self.assertRaisesRegex(ValueError,'curriculum mismatch'): restore(self.lessons,self.checkpoint)

    def test_tampered_weights(self):
        self.alter(lambda p:p['weights'][0].__setitem__(0,0))
        with self.assertRaisesRegex(ValueError,'integrity'): restore(self.lessons,self.checkpoint)

    def test_bad_dimensions(self):
        self.alter(lambda p:p['weights'].pop(),True)
        with self.assertRaisesRegex(ValueError,'dimensions'): restore(self.lessons,self.checkpoint)

    def test_bad_weights(self):
        self.alter(lambda p:p['weights'][0].__setitem__(0,True),True)
        with self.assertRaisesRegex(ValueError,'invalid weights'): restore(self.lessons,self.checkpoint)

    def test_wrong_vocabulary(self):
        self.alter(lambda p:p['vocabulary'].reverse(),True)
        with self.assertRaisesRegex(ValueError,'vocabulary'): restore(self.lessons,self.checkpoint)

    def test_size_limit(self):
        self.checkpoint.write_bytes(b' '* (MAX_BYTES+1))
        with self.assertRaisesRegex(ValueError,'too large'): restore(self.lessons,self.checkpoint)
