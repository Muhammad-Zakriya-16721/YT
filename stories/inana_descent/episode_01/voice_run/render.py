"""Run from the private package directory in the isolated Ming environment."""
from pathlib import Path
from hashlib import sha256
import csv, json, time, wave, zipfile, os
import numpy as np
from ming_tiny import MingTinyTTS

def digest(p):
    return sha256(p.read_bytes()).hexdigest()

def verify(wav):
    with wave.open(str(wav)) as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (44100,1,2):
            raise ValueError(f"Unexpected format {wav}")
        pcm = np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
        if len(pcm)!=f.getnframes() or not pcm.any():
            raise ValueError(f"Empty or incomplete {wav}")
        return len(pcm)/44100

def main():
    out=Path('takes')
    out.mkdir(exist_ok=True)
    rows=list(csv.DictReader(Path('segments.csv').open()))
    script=Path("narration.txt").read_text()
    texts=['\n\n'.join(script.strip().split('\n\n')[int(r['first_paragraph'])-1:int(r['last_paragraph'])]) for r in rows]
    if len(rows)!=23 or '\n\n'.join(texts)+'\n'!=script:
        raise ValueError("Segment ordering changed")
    for r,text in zip(rows,texts):
        if sha256(text.encode()).hexdigest()!=r['text_sha256']:
            raise ValueError(r['id'])
    model=None
    review=[]
    for r,text in zip(rows,texts):
        k=r['id']
        wav=out/(k+'.wav')
        log=out/(k+'.json')
        if log.exists():
            record=json.loads(log.read_text())
            if digest(wav)!=record['sha256'] or record['text']!=text:
                raise ValueError("Checkpoint mismatch "+k)
            verify(wav)
            print(k,"verified existing take")
        else:
            start=time.monotonic()
            tmp=out/(k+'.part.wav')
            if r['audio'].startswith("reuse "):
                tmp.write_bytes(Path(r['audio'][6:]).read_bytes())
                stopped=None
            else:
                if model is None:
                    model=MingTinyTTS.from_pretrained("weights",device="cuda:0",text_normalization=False)
                print("Rendering",k,r['words'],"words",flush=True)
                result=model.generate(task="basic",text=text,prompt_wav="ref.wav",
                    speed="中速",pitch="中",volume="中",seed=1234,output_path=str(tmp))
                stopped=bool(result.stopped)
                del result
            duration=verify(tmp)
            record=dict(id=k,text=text,source=r['audio'] if stopped is None else "Ming Tiny basic 1234",
                        seconds=duration,stopped=stopped,sha256=digest(tmp),elapsed=time.monotonic()-start)
            tmp.replace(wav)
            temp=log.with_suffix(".tmp")
            temp.write_text(json.dumps(record,ensure_ascii=False,indent=2))
            temp.replace(log)
            print(k,round(duration,2),"seconds")
        if record["stopped"] is False or not 85 < 60*len(text.split())/record['seconds'] < 255:
            review.append(k)
    print("Priority listening checks",review,". Listen to every take for names and missing words.")
    with wave.open("rough.wav","wb") as full:
        full.setparams((1,2,44100,0,'NONE','not compressed'))
        for r in rows:
            with wave.open(str(out/(r['id']+'.wav')),'rb') as part:
                full.writeframes(part.readframes(part.getnframes()))
    print("Raw assembly",round(verify(Path("rough.wav")),1),"seconds")
    with zipfile.ZipFile("full.tmp","w",zipfile.ZIP_DEFLATED) as z:
        for p in [Path("narration.txt"),Path("segments.csv"),Path("installed.txt"),Path("rough.wav")]:
            z.write(p)
        for r in rows:
            for ext in ('.wav','.json'):
                z.write(out/(r['id']+ext))
    with zipfile.ZipFile('full.tmp') as z:
        if z.testzip() is not None or len(z.namelist())!=50:
            raise ValueError("ZIP failed verification")
    os.replace("full.tmp","Inana-voice.zip")
    print("ZIP SHA256",digest(Path("Inana-voice.zip")))

if __name__=="__main__":
    main()
