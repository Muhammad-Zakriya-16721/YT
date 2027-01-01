import subprocess
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i','02-dialogue.mp4','-i','mix.wav','-map','0:v','-map','1:a','-map','0:s','-c','copy','-c:a','aac','-aac_coder','fast','-b:a','256k','-metadata','title=Inana’s Descent','-metadata:s:a:0','language=eng','-movflags','+faststart','Inana-v1.mp4'],check=True)
