from finish import *
# Use separate seeks to avoid decoding unrelated scenes.
clips=[]
for pos,(a,b) in enumerate(spans):
 
 out=f'shots/original-{pos}.mp4'
 if not (Path(out).exists() and '--reuse' in sys.argv):ff('-ss',f'{a/24:.9f}','-i','../film/01-picture.mp4','-an','-frames:v',str(b-a),'-vf','scale=960:540:flags=lanczos','-c:v','libx264','-crf','16','-preset','veryfast','-threads','2','-pix_fmt','yuv420p',out)
 assert int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',out]))==b-a
 clips.append("file '"+out+"'")
Path('original.txt').write_text('\n'.join(clips)+'\n')
if '--prepare' in sys.argv:sys.exit(0)
assert Path('02-voice.mp4').exists()
vf="[0:v]setsar=1[v0];[1:v]scale=960:540:flags=lanczos,setsar=1[v1];[v0][v1]hstack=inputs=2,pad=1920:672:0:80:color=0x0b1519,drawtext=fontfile=/usr/share/fonts/opentype/inter/Inter-Medium.otf:text='01    ORIGINAL':fontsize=24:fontcolor=0xf0d5ac:x=46:y=31,drawtext=fontfile=/usr/share/fonts/opentype/inter/Inter-Medium.otf:text='02    MOTION STUDY':fontsize=24:fontcolor=0xf0d5ac:x=1006:y=31,drawbox=x=959:y=80:w=2:h=540:c=0x0b1519:t=fill[out]"
ff('-f','concat','-safe','0','-i','original.txt','-i','02-voice.mp4','-filter_complex',vf,'-map','[out]','-map','1:a','-c:a','copy','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','Compare.mp4')
