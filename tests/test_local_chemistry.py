import json
import unittest
from unittest.mock import MagicMock
from map_core.chemistry import chemistry_registry
from map_core.ollama import OllamaProvider

class ChemistryTests(unittest.TestCase):
    def test_roles(self):
        registry = chemistry_registry()
        self.assertEqual(len(registry.experts), 7)
        self.assertTrue(all(e.competency == 0 for e in registry.experts.values()))
        self.assertEqual(registry.route('enzyme')[0].name, 'biochemistry')
        self.assertEqual(registry.route('orbital')[0].name, 'quantum chemistry')

class OllamaTests(unittest.TestCase):
    def setUp(self):
        self.provider = OllamaProvider('test-model')
        self.expert = chemistry_registry().experts['general chemistry']
        self.provider.opener = MagicMock()
        self.response = self.provider.opener.open.return_value.__enter__.return_value
    def respond(self, **overrides):
        data = {'done': True, 'eval_count': 3, 'message': {'content': 'example'}}
        data.update(overrides)
        self.response.read.return_value = json.dumps(data).encode()
    def ask(self):
        return self.provider.answer(self.expert, 'mole', ('peer note',), 8)
    def test_request(self):
        self.respond()
        self.assertEqual(self.ask(), 'example')
        req = self.provider.opener.open.call_args.args[0]
        self.assertEqual(req.full_url, 'http://127.0.0.1:11434/api/chat')
        payload = json.loads(req.data)
        self.assertEqual(payload['options']['num_predict'], 8)
        self.assertFalse(payload['stream'])
        self.assertEqual(json.loads(payload['messages'][1]['content'])['unverified_peer_notes'], ['peer note'])
    def test_over_budget(self):
        self.respond(eval_count=9)
        with self.assertRaises(ValueError): self.ask()
    def test_missing_count(self):
        self.respond(eval_count=None)
        with self.assertRaises(ValueError): self.ask()
    def test_incomplete(self):
        self.respond(done=False)
        with self.assertRaises(ValueError): self.ask()
    def test_context_limit(self):
        self.provider.max_context_chars = 1
        with self.assertRaises(ValueError): self.ask()
        self.provider.opener.open.assert_not_called()
    def test_oversize(self):
        self.response.read.return_value = b'x' * 1048577
        with self.assertRaises(ValueError): self.ask()
    def test_invalid_config(self):
        with self.assertRaises(ValueError): OllamaProvider('x', port=0)
        with self.assertRaises(ValueError): OllamaProvider('x', timeout=float('nan'))
    def test_critical_peer_review_prompt(self):
        self.respond()
        self.ask()
        payload=json.loads(self.provider.opener.open.call_args.args[0].data)
        self.assertIn('Critically assess',payload['messages'][0]['content'])
        self.provider.answer(self.expert,'mole',(),8)
        payload=json.loads(self.provider.opener.open.call_args.args[0].data)
        self.assertNotIn('Critically assess',payload['messages'][0]['content'])
    def test_synthesis_respects_answer_format(self):
        from map_core import Expert
        self.respond()
        expert=Expert('generalist synthesizer',frozenset({'synthesis'}))
        self.provider.answer(expert,'Answer only yes or no.',('peer note',),8)
        payload=json.loads(self.provider.opener.open.call_args.args[0].data)
        instruction=payload['messages'][0]['content']
        self.assertIn('Follow its requested answer format exactly',instruction)
        self.assertNotIn('Critically assess',instruction)
