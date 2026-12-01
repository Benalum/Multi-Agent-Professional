import tempfile
import unittest
from pathlib import Path
from map_core.training_plan import plan_mlx

class TrainingPlanTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.model=self.root/'model'
        self.model.mkdir()
        self.data=self.root/'data'
        self.data.mkdir()
        for name in ('train.jsonl','valid.jsonl'): (self.data/name).write_text('{}\n')
        self.output=self.root/'output'
    def plan(self,**kw):
        return plan_mlx(str(self.model),self.data,self.output,**kw)
    def test_dry_run(self):
        p=self.plan(iterations=20)
        self.assertEqual(p.iterations,20)
        self.assertFalse(self.output.exists())
    def test_remote(self):
        with self.assertRaises(ValueError): plan_mlx('remote/model',self.data,self.output)
    def test_missing_validation(self):
        (self.data/'valid.jsonl').unlink()
        with self.assertRaises(ValueError): self.plan()
    def test_existing_output(self):
        self.output.mkdir()
        with self.assertRaises(ValueError): self.plan()
    def test_nested_output(self):
        with self.assertRaises(ValueError): plan_mlx(str(self.model),self.data,self.data/'out')
    def test_limits(self):
        for kw in ({'iterations':0},{'batch_size':33},{'learning_rate':float('nan')}):
            with self.assertRaises(ValueError): self.plan(**kw)
    def test_config(self):
        p=self.plan(limits={'training_iterations':42,'training_batch_size':2,'training_lr_millionths':50})
        self.assertEqual((p.iterations,p.batch_size,p.learning_rate),(42,2,0.00005))
    def test_model_output(self):
        with self.assertRaises(ValueError): plan_mlx(str(self.model),self.data,self.model/'adapter')
