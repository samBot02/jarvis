import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from core import Store, Client, context

class Tests(unittest.TestCase):
    def test_store_isolation_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Store(Path(directory)/'test.db')
            a,b=db.new(),db.new()
            db.add(a,'user',"What's next?"); db.add(a,'assistant','A plan')
            self.assertEqual(db.messages(b),[])
            self.assertEqual(db.messages(a)[0]['content'],"What's next?")
            db.delete(a); self.assertEqual(db.messages(a),[])
            self.assertEqual(len(db.chats()),1); db.db.close()
    def test_context_preserves_newest_user(self):
        messages=[dict(role='user',content='old'*100),dict(role='assistant',content='answer'),dict(role='user',content='new')]
        result=context(messages,budget=12)
        self.assertEqual(result[-1]['content'],'new')
        self.assertEqual(len(result),2)
    def test_stream_and_error(self):
        captured=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"models":[{"name":"test"}]}')
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length']))); captured.append(payload)
                self.send_response(200); self.end_headers()
                if payload['model']=='error': self.wfile.write(b'{"error":"model missing"}\n'); return
                self.wfile.write(b'{"message":{"content":"Hello "},"done":false}\n{"message":{"content":"world"},"done":true}\n')
        server=HTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            client=Client(server.server_port)
            self.assertEqual(client.models(),['test'])
            messages=[dict(role='user',content='Hello')]
            self.assertEqual(''.join(client.stream(messages,'test')),'Hello world')
            self.assertFalse(captured[0]['think']); self.assertEqual(captured[0]['options']['num_ctx'],4096)
            self.assertEqual(list(client.stream(messages,'test',lambda:True)),[])
            with self.assertRaisesRegex(RuntimeError,'model missing'): list(client.stream(messages,'error'))
        finally: server.shutdown(); server.server_close(); thread.join()

if __name__=='__main__': unittest.main()
