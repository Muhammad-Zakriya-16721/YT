from pathlib import Path
import subprocess as sp,json,shutil,wave
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-y','-xerror',*args],check=True)
if __name__=='__main__':
 shutil.copyfile('../v2.1/chapters.txt','chapters.txt')
 ff('-i','01-silent.mp4','-i','dialogue.wav','-i','Inana.en.srt','-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-aac_coder','fast','-b:a','192k','-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata:s:a:0','language=eng','-disposition:s:0','0','-movflags','+faststart','02-dialogue.mp4')
