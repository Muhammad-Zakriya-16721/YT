from pathlib import Path
import subprocess as sp,json,shutil,wave
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']
def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-y','-xerror',*args],check=True)
