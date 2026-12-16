import sys,unittest,tempfile,threading,json,urllib.request,urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from agent import Session
class HTTPTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);cls.port=cls.http.server_port;threading.Thread(target=cls.http.serve_forever,daemon=True).start()
 @classmethod
 def tearDownClass(cls): cls.http.shutdown();cls.http.server_close()
 def request(self,path,data,token=server.TOKEN):
  req=urllib.request.Request(f'http://127.0.0.1:{self.port}/api/'+path,json.dumps(data).encode(),{'Content-Type':'application/json','X-Lyre-Token':token})
  try:
   with urllib.request.urlopen(req) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:
   code=e.code;body=json.load(e);e.close();return code,body
 def test_no_token(self):self.assertEqual(self.request('config',{},'bad')[0],403)
 def test_save_confirmation_revision_and_original(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'README.md').write_text('# Original\n');s=Session(root);s.draft='# Draft\n';s.revision=1;server.sessions['test']=s
   self.assertEqual(self.request('save',{'session':'test','revision':1})[0],400)
   self.assertEqual(self.request('save',{'session':'test','revision':0,'confirm':True})[0],400)
   code,d=self.request('save',{'session':'test','revision':1,'confirm':True});self.assertEqual(code,200);self.assertEqual(Path(d['path']).read_text(),'# Draft\n')
   code,d2=self.request('save',{'session':'test','revision':1,'confirm':True});self.assertNotEqual(d['path'],d2['path']);self.assertEqual((root/'README.md').read_text(),'# Original\n')
 def test_path_escape_http(self):
  with tempfile.TemporaryDirectory() as tmp:
   server.sessions['test']=Session(tmp);self.assertEqual(self.request('source',{'session':'test','path':'/etc/passwd'})[0],400)
if __name__=='__main__':unittest.main()
