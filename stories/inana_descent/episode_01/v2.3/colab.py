"""V2.3 audition batch for the creator's dedicated L4 High RAM or T4 Colab."""
from pathlib import Path
import os,sys,time,hashlib,subprocess as sp,threading,zipfile,json,shutil,urllib.request
from google.colab import files
from getpass import getpass
from urllib.error import HTTPError
from IPython.display import Audio,display
rev='4007b6f2987bcb760626c2b4ae3e3541753984e9'
jobs=[("A_clay",30,2101,"00:28–00:49","Original instrumental archaeological mystery underscore. Warm low bowed strings, isolated muted lyre plucks and distant breathy reed tone. Long spacious rests, slow unresolved harmony, restrained dynamics. No percussion, vocals or climax."),
("B_gates",80,2102,"03:37–04:49","Original instrumental suspense underscore. Low sustained bowed strings, slowly shifting dissonance, faint wooden resonance in an enclosed chamber. Gradually thin to a single unresolved tone, fading to silence. No beat, impacts, drums or vocals."),
("C_lament",25,2103,"11:45–12:03","Original instrumental lament. One soft bowed string, distant delicate plucked strings, sparse descending phrases and long rests. Fragile unresolved grief, natural room resonance. No percussion, voices or orchestral swell."),
("drum",5,2110,"05:32.84","One muted palm strike on a large animal skin frame drum. Deep soft thud with short natural room decay, then silence."),
("orchard",20,2111,"10:24–10:40","Continuous quiet orchard air, broad leaves rustling softly and irregularly in a light breeze. Steady perspective, no gusts or birds."),
("bolt",6,2112,"03:37 / 03:49 / 12:44","One heavy timber bolt sliding through wooden brackets. Dry friction ending in one solid wooden stop."),
("stylus",6,2113,"00:50–00:53","Reed stylus pressing into damp clay three times, tiny uneven soft scrapes, close microphone."),
("stone",4,2114,"02:21","Small dry stone cracking once under pressure, crisp mineral snap and tiny settling fragments."),
("turban",5,2115,"03:52","A folded linen turban being lifted away, close soft fabric friction, slight flutter as it clears."),
("beads",5,2116,"04:16 / 04:25","Short string of polished stone beads shifting once against linen, quiet individual clicks."),
("ring",4,2117,"04:37","Single small gold ring sliding off a finger, soft skin friction and one delicate metal tick."),
("cord",4,2118,"04:46","One taut braided fibre cord pulled free, quick dry tension release and soft trailing fibres."),
("linen",5,2119,"05:03","Heavy linen robe falling to a stone floor in one loose fold, soft low cloth rustle."),
("water",5,2120,"08:19–08:22","Three small water drops striking wet stone in a quiet chamber, short natural reflections.")]
jobs[2]=("C_lament",41,2103,"11:39–12:12",jobs[2][-1])
music=jobs[:3]+[
("D_promise",38,2304,"01:37–02:06","Original instrumental historical underscore. A low bowed viola sustains a warm quiet tone. A distant reed answers a muted lyre. Long rests and intimate tension. No beat, vocals or climax."),
("E_return",25,2305,"08:12–08:29","Original sparse instrumental chamber score. Tender low strings open into a warmer interval, a single soft lyre pluck. A momentary lift then quiet resolution. No drums or voices."),
("F_price",36,2306,"08:40–09:08","Original instrumental suspense underscore. Dark soft bowed bass and distant viola harmonics, restrained slowly rising tension and a quiet unresolved finish. No drums, pulse, voices or trailer impacts.")]
fx=jobs[3:]+[
("drum_b",5,2321,"05:32.84","One padded mallet impact on a large cloth-damped hide drum outdoors. Very short low thump without ringing."),
("bolt_b",6,2322,"03:49.91 / gates","One rough wooden latch drawn back with half a second of grainy friction followed by a solid stop, no metal."),
("orchard_b",25,2323,"10:22–10:41","Quiet outdoor air beneath a tree. Irregular tiny leaf flutters close by, steady soft canopy behind. No insects, gusts or birds."),
("milk",5,2324,"10:48.81","Small clay jug tips, a soft glug and a brief splash of milk onto dry earth. No breakage.")]
fx=[(*x[:-1],"Isolated natural sound effect. "+x[-1]+" No music, speech or unrelated background noise.") for x in fx]
jobs=fx+music
worker=r"""
import json, torch, numpy as np, soundfile as sf, time, hashlib, sys, subprocess
from pathlib import Path
from stable_audio_3 import StableAudioModel
from stable_audio_3.model_configs import all_models
model,device,items,rev=json.loads(sys.argv[1])
torch.set_num_threads(2)
assert device=='cpu' or torch.cuda.is_available()
m=StableAudioModel.from_pretrained(model,device=device,model_half=False)
rate=m.model.sample_rate
cfg,ckpt=all_models[model].resolve()
for num,(name,dur,seed,at,prompt) in enumerate(items,1):
 print(f'[{num}/{len(items)}] {model} {name} • {dur}s',flush=True)
 path=Path(name+'.wav')
 meta=dict(model=model,device=device,source=rev,checkpoint=Path(ckpt).parent.name,prompt=prompt,duration=dur,seed=seed,at=at,steps=8,cfg_scale=1.0,sample_rate=rate,precision="float32",batch=1)
 side=path.with_suffix('.json')
 if path.exists() and side.exists() and json.loads(side.read_text())==dict(meta,sha256=hashlib.sha256(path.read_bytes()).hexdigest()):
  print('Verified existing',name);continue
 print('Generating',name,at,flush=True)
 t=time.monotonic()
 with torch.inference_mode():
  a=m.generate(prompt=prompt,duration=dur,steps=8,cfg_scale=1.0,seed=seed,batch_size=1)[0].float().cpu().numpy().T
 assert len(a)==dur*rate and np.isfinite(a).all() and np.max(abs(a))>1e-5,name
 sf.write(path,a,rate,subtype='PCM_24')
 assert sf.info(path).frames==len(a)
 tmp=side.with_suffix('.tmp');tmp.write_text(json.dumps(dict(meta,sha256=hashlib.sha256(path.read_bytes()).hexdigest()),indent=2));tmp.replace(side)
 print(name,round(time.monotonic()-t,1),'sec',round(torch.cuda.max_memory_allocated()/2**30,2),'peak GPU GiB')
"""
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 start=time.monotonic()
 def gpu():return sp.check_output(['nvidia-smi','--query-gpu=name,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip()
 name,free,_=gpu().split(',')
 print("GPU, free MiB, use %",gpu())
 if not name.endswith((' L4',' T4')) or int(free)<6500:raise RuntimeError('Use an available L4 or T4 with 6500 MiB free.')
 root=Path('/content/inana-v23');root.mkdir(exist_ok=True)
 out=root/'audio';out.mkdir(exist_ok=True)
 for attempt in range(3):
  token=getpass("Hugging Face read token (hidden) — paste and press Enter: ").strip()
  if not token:
   print("Empty input. Stopped before installation.")
   return
  if not token.startswith("hf_") or any(c.isspace() for c in token):
   print("Paste just the token, beginning with hf_.")
   continue
  for variant in ('small-sfx','small-music'):
   req=urllib.request.Request('https://huggingface.co/stabilityai/stable-audio-3-'+variant+'/resolve/main/model_config.json')
   req.add_unredirected_header('Authorization','Bearer '+token)
   try:
    with urllib.request.urlopen(req,timeout=35) as res:json.load(res)
   except HTTPError as e:
    if e.code not in (401,403):raise RuntimeError(f'{variant} check returned HTTP {e.code}. Retry later.') from None
    print(f'Access denied ({e.code}). Check read access and accept the terms at https://huggingface.co/stabilityai/stable-audio-3-{variant}')
    break
   except Exception as e:raise RuntimeError('Model check failed for '+variant+' ('+type(e).__name__+'). Retry the cell.') from None
   print('Access OK',variant)
  else:break
 else:raise RuntimeError("Access check failed. Check both model permissions and rerun this cell.")
 if shutil.disk_usage(root).free<20*2**30 and not (root/'ready').exists():raise RuntimeError('Need 20 GiB free disk.')
 done=threading.Event()
 def monitor():
  while not done.wait(20):
   print(f'Elapsed {(time.monotonic()-start)/60:.1f} min • {len(list(out.glob("*.json")))}/{len(jobs)} saved • GPU {gpu()} • {shutil.disk_usage(root).free/2**30:.1f} GiB disk free',flush=True)
 threading.Thread(target=monitor,daemon=True).start()
 def run(args,where,env=None):
  with sp.Popen(args,cwd=where,env=env,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace') as proc:
   try:
    for line in proc.stdout:print(line.replace(token,'[hidden]'),end='',flush=True)
    if proc.wait():raise RuntimeError('See output above. Rerun this cell in the same runtime to resume.')
   except BaseException:
    if proc.poll() is None:proc.terminate()
    raise
 try:
  print('1/3 • Installing pinned environment')
  src=root/('stable-audio-3-'+rev)
  if not (root/'ready').exists():
   uv=root/'tool/bin/uv'
   if not uv.exists():run([sys.executable,'-m','pip','install','-q','--target',str(root/'tool'),'uv'],root)
   run(['curl','-fsSL','--retry','3','https://codeload.github.com/Stability-AI/stable-audio-3/tar.gz/'+rev,'-o','sa.tar.gz'],root)
   assert sha(root/'sa.tar.gz')=='db5770798bf673f9421e22df5627b951b9c7cdb15815c38e27b433633b6f5723','Source digest changed. Stop and check.'
   run(['tar','xzf','sa.tar.gz'],root)
   run([str(uv),'sync','--frozen','--no-dev','--python','3.11'],src)
   (root/'ready').touch()
  script=root/'worker.py';script.write_text(worker)
  for model,items in [('small-sfx',fx),('small-music',music)]:
   print('2/3 •',model)
   run([str(src/'.venv/bin/python'),'-u',str(script),json.dumps([model,'cuda',items,rev])],out,dict(os.environ,HF_TOKEN=token,HF_HUB_DOWNLOAD_TIMEOUT='120',PYTHONPATH=str(src)))
 finally:done.set()
 print('3/3 • Checking and packaging')
 archive=root/'Inana-v2.3-audio.zip'
 with zipfile.ZipFile(archive,'w') as z:
  for key,*_ in jobs:
   wav=out/(key+'.wav');side=wav.with_suffix('.json')
   assert sha(wav)==json.loads(side.read_text())['sha256']
   for p in (wav,side):z.write(p,p.name)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None and len(z.namelist())==2*len(jobs)
 print(archive,archive.stat().st_size,'bytes • SHA256',sha(archive),f'• {(time.monotonic()-start)/60:.1f} min')
 files.download(str(archive))
 for key,*_ in jobs:
  print(key);display(Audio(filename=str(out/(key+'.wav'))))
if __name__=='__main__':main()
