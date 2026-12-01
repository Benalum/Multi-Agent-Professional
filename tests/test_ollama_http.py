import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from map_core import Expert
from map_core.ollama import OllamaProvider

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        self.server.request_data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.request_path=self.path
        if self.server.redirect:
            self.send_response(302)
            self.send_header('Location','http://127.0.0.1:1/')
            self.end_headers()
            return
        body=json.dumps(self.server.reply).encode()
        self.send_response(200)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.server.redirect=False
        self.server.reply={'done':True,'eval_count':2,'prompt_eval_count':15,'message':{'content':'A'}}
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,2)
        self.addCleanup(self.server.shutdown)
        self.provider=OllamaProvider('fixture',port=self.server.server_port,timeout=2)
    def ask(self):
        return self.provider.answer(Expert('chemistry',frozenset({'mole'})),'mole',(),8)
    def test_real_http(self):
        self.assertEqual(self.ask(),'A')
        self.assertEqual(self.server.request_path,'/api/chat')
        self.assertEqual(self.server.request_data['options']['num_predict'],8)
        self.assertEqual(self.provider.last_usage,{'input_tokens':15,'output_tokens':2})
    def test_redirect(self):
        self.server.redirect=True
        with self.assertRaises(HTTPError) as e: self.ask()
        self.assertEqual(e.exception.code,302)
    def test_usage_reset(self):
        self.ask()
        self.server.reply['eval_count']=9
        with self.assertRaises(ValueError): self.ask()
        self.assertIsNone(self.provider.last_usage)
    def test_missing_prompt_count(self):
        del self.server.reply['prompt_eval_count']
        self.ask()
        self.assertIsNone(self.provider.last_usage['input_tokens'])
