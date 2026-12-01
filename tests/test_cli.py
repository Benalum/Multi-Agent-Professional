import io
import json
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from map_core.__main__ import main

class CLIProvider:
    def __init__(self,*args): pass
    def answer(self,e,q,notes,tokens): return e.name

class CLITests(unittest.TestCase):
    def run_cli(self,*args):
        out=io.StringIO()
        with patch('sys.argv',['map_core','--model','test',*args]), patch('map_core.__main__.OllamaProvider',CLIProvider), redirect_stdout(out):
            code=main()
        return code,json.loads(out.getvalue())
    def test_hybrid(self):
        code,result=self.run_cli('--mode','hybrid','reaction optimization')
        self.assertEqual(code,0)
        self.assertEqual(result['calls'],7)
        self.assertTrue(any('hybrid:' in f['expert'] for f in result['network']['independent']))
    def test_budget(self):
        for n in range(1,8):
            code,result=self.run_cli('--mode','hybrid','--max-calls',str(n),'reaction optimization')
            self.assertEqual(code,0)
            self.assertLessEqual(result['calls'],n)
    def test_abstain(self):
        code,result=self.run_cli('unmatched')
        self.assertEqual(code,1)
        self.assertEqual(result['status'],'abstain')
