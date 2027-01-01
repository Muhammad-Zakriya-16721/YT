# Inana V2.1. Run this as one cell on a fresh Colab CPU or T4 runtime.
from pathlib import Path
import sys, subprocess as sp, os, time, hashlib, json, zipfile
from google.colab import files, userdata
start=time.monotonic()
gpu=sp.getoutput("nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null").strip()
if gpu and 'T4' not in gpu: raise RuntimeError("Select CPU or T4 in Runtime > Change runtime type.")
print("Hardware",gpu or "CPU",flush=True)
rev="4007b6f2987bcb760626c2b4ae3e3541753984e9"
jobs=[
("A_clay",30,2101,"00:28–00:49","Original instrumental archaeological mystery underscore. Warm low bowed strings, isolated muted lyre plucks and distant breathy reed tone. Long spacious rests, slow unresolved harmony, restrained dynamics. No percussion, vocals or climax."),
("B_gates",80,2102,"03:37–04:49","Original instrumental suspense underscore. Low sustained bowed strings, slowly shifting dissonance, faint wooden resonance in an enclosed chamber. Gradually thin to a single unresolved tone, fading to silence. No beat, impacts, drums or vocals."),
("C_lament",25,2103,"11:45–12:03","Original instrumental lament. One soft bowed string, distant delicate plucked strings, sparse descending phrases and long rests. Fragile unresolved grief, natural room resonance. No percussion, voices or orchestral swell."),
("drum",5,2110,"05:32.84","One muted palm strike on a large animal skin frame drum. Deep soft thud with short natural room decay, then silence."),
("orchard",20,2111,"10:24–10:40","Continuous quiet orchard air, broad leaves rustling softly and irregularly in a light breeze. Steady perspective, no gusts or birds."),
("bolt",6,2112,"03:37 / 03:49 / 12:44","One heavy timber bolt sliding through wooden brackets. Dry friction ending in one solid wooden stop."),
("stylus",6,2113,"00:50–00:53","Reed stylus pressing into damp clay three times, tiny uneven soft scrapes, close microphone."),
("stone",4,2114,"02:21","Small dry stone cracking once under pressure, crisp mineral snap and tiny settling fragments."),
("crown",5,2115,"03:52","Heavy metal crown lifted from cloth, one dull brass contact, soft fabric brushing."),
("beads",5,2116,"04:16 / 04:25","Short string of polished stone beads shifting once against linen, quiet individual clicks."),
("ring",4,2117,"04:37","Single small gold ring sliding off a finger, soft skin friction and one delicate metal tick."),
("cord",4,2118,"04:46","One taut braided fibre cord pulled free, quick dry tension release and soft trailing fibres."),
("linen",5,2119,"05:01","Heavy linen robe falling to a stone floor in one loose fold, soft low cloth rustle."),
("water",5,2120,"08:19–08:22","Two separate small water drops striking wet stone in a quiet chamber, short natural reflections.")]
root=Path('/content/Inana-v2.1-audio')
root.mkdir(exist_ok=True)
env=os.environ.copy()
try: env['HF_TOKEN']=userdata.get('HF_TOKEN')
except Exception: pass
env['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
if env.get('HF_TOKEN'): env.pop('HF_HUB_DISABLE_IMPLICIT_TOKEN')
uv=Path('/content/inana21-tools')
if not (uv/'bin/uv').exists():
 sp.check_call([sys.executable,'-m','pip','install','-q','--target',str(uv),'uv'])
cmd=[str(uv/'bin/uv'),'run','--no-project','--python','3.11','--torch-backend','cu126' if gpu else 'cpu','--with','git+https://github.com/Stability-AI/stable-audio-3.git@'+rev,'python','-u','-']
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
for name,dur,seed,at,prompt in items:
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
 side.write_text(json.dumps(dict(meta,sha256=hashlib.sha256(path.read_bytes()).hexdigest()),indent=2))
 print(name,round(time.monotonic()-t,1),'sec',round(torch.cuda.max_memory_allocated()/2**30,2),'peak GPU GiB')
"""
for model,items in [('small-sfx',jobs[3:]),('small-music',jobs[:3])]:
 if model=='small-sfx': items=[(*x[:-1],"Isolated realistic field recording. "+x[-1]+" No music, speech or background noise.") for x in items]
 for device in (['cuda','cpu'] if gpu else ['cpu']):
  r=sp.run(cmd+[json.dumps([model,device,items,rev])],input=worker,text=True,cwd=root,env=env)
  if r.returncode==0:break
  if device=='cpu':raise RuntimeError("See first error above. For gated weights, accept both model terms and grant Colab Secrets HF_TOKEN access. Rerun in this runtime.")
  print('T4 attempt failed. Retrying on CPU.')
archive=Path('/content/Inana-v2.1-audio.zip')
with zipfile.ZipFile(archive,'w') as z:
 for name,*_ in jobs:
  for ext in ['.wav','.json']:z.write(root/(name+ext),name+ext)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None and len(z.namelist())==28
print(archive,archive.stat().st_size,'bytes SHA256',hashlib.sha256(archive.read_bytes()).hexdigest(),round((time.monotonic()-start)/60,1),'minutes')
files.download(str(archive))
