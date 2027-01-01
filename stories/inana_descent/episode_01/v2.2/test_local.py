"""Isolated simulation of generation, checkpoint reuse and delivery checks. No inference."""
import os,sys,tempfile,types,zipfile,json,wave,io,contextlib
from pathlib import Path
import generate,validate
from types import SimpleNamespace
class Stub:
 calls=0
 @classmethod
 def from_pretrained(cls,*a,**kw):
  assert kw==dict(device='cuda:0',text_normalization=False)
  return cls()
 def generate(self,**kw):
  assert (kw['task'],kw['speed'],kw['pitch'],kw['volume'],kw['seed'])==('basic','中速','中','中',1234)
  Stub.calls+=1
  with wave.open(kw['output_path'],'wb') as w:
   w.setparams((1,2,44100,0,'NONE','NONE'));w.writeframes(b'\x01\x00'*44100)
  return SimpleNamespace(stopped=True)
sys.modules['ming_tiny']=SimpleNamespace(MingTinyTTS=Stub)
sys.modules['torch']=SimpleNamespace(cuda=SimpleNamespace(max_memory_allocated=lambda:0))
cwd=Path.cwd()
with tempfile.TemporaryDirectory() as t:
 try:
  os.chdir(t)
  Path('pickups.json').write_bytes((cwd/'pickups.json').read_bytes())
  Path('installed.txt').write_text('simulated')
  with contextlib.redirect_stdout(io.StringIO()):
   generate.run();generate.run()
   assert Stub.calls==18 and len(validate.validate('Inana-v2.2-takes.zip'))==18
   Path('P006.wav').write_bytes(b'invalid')
   generate.run();assert Stub.calls==19
   validate.validate('Inana-v2.2-takes.zip')
 finally:os.chdir(cwd)
print('PASS simulated batch, resume, damaged-take retry, archive verification')
