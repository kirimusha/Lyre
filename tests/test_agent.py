import sys,tempfile,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent import Repo,Session
class Fake:
 def __init__(self): self.i=iter([{'action':'read_file','args':{'path':'main.py'}},{'action':'draft','message':'Готово','readme':'# Test\n','evidence':[{'claim':'ok','path':'main.py','start':1,'end':1},{'claim':'invented','path':'other.py','start':1,'end':1}]}])
 def call(self,m): return next(self.i)
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/'main.py').write_text('print("hello")\n');(self.root/'.env').write_text('SECRET=x');(self.root/'escape.py').symlink_to('/etc/passwd');self.repo=Repo(self.root)
 def tearDown(self): self.tmp.cleanup()
 def test_escape_and_secrets(self):
  for p in ['../passwd','/etc/passwd','.env','escape.py']:
   with self.assertRaises(ValueError): self.repo.read(p)
  self.assertEqual(self.repo.files(),['main.py'])
 def test_evidence_from_read_files_only(self):
  s=Session(self.root,Fake());s.run('Создай README');self.assertFalse(s.error);self.assertEqual(len(s.evidence),1);self.assertEqual(s.revision,1);self.assertFalse(s.busy)
 def test_search_lines(self): self.assertEqual(self.repo.search('hello')[0]['line'],1)
if __name__=='__main__':unittest.main()
