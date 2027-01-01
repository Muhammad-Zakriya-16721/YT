from pathlib import Path
import subprocess as sp,json,shutil,wave
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-y','-xerror',*args],check=True)
def main():
 count=0;reel=[]
 for line in Path('ranges.txt').read_text().splitlines():
  a,b=map(int,line.split());assert a==count
  p='shots/%05d.mp4'%a
  s=probe(p)[0]
  assert s['width']==1920 and s['height']==1080 and s['r_frame_rate']=='24/1' and int(s['nb_frames'])==b-a,(p,s['nb_frames'])
  reel.append("file '"+p+"'");reel.append(f"duration {(b-a)/24:.9f}");count=b
 assert count==18581
 Path('reel.txt').write_text('\n'.join(reel)+'\n')
 ff('-f','concat','-safe','0','-i','reel.txt','-c','copy','-movflags','+faststart','01-silent.mp4')
 v,=probe('01-silent.mp4')
 assert int(v['nb_frames'])==count
 speech='../audio/03-review/Inana-dialogue-v1.wav'
 with wave.open(speech) as w:assert abs(w.getnframes()/44100-count/24)<1/24
 for f in ['Inana.en.srt','chapters.txt']:shutil.copyfile('../film/'+f,f)
 # Keep the actual narration as a separate lossless file. Replayable clean pass with selectable captions.
 ff('-i','01-silent.mp4','-i',speech,'-i','Inana.en.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0','-movflags','+faststart','02-dialogue.mp4')
if __name__=='__main__':main()
