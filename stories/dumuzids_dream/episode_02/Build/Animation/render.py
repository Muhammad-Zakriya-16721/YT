import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from dream import *
from time import monotonic
def render(start,end,path,w=1920,h=1080):
 data=json.loads(P('../Work/timeline.json').read_text());a=plan(data['words']);seconds=data['duration'];keys=[r[0] for r in a]
 if not end:end=round(seconds*24)
 print(start,end,w,h,path,flush=True)
 proc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{w}x{h}','-framerate','24','-i','-','-an','-filter_threads','1','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-g','96','-bf','2','-video_track_timescale','24000',str(path)],stdin=sp.PIPE)
 before=monotonic()
 for frame in range(start,end):
  sec=frame/24;j=max(0,bisect.bisect_right(keys,sec)-1);s,i,b,m=a[j];e=keys[j+1] if j+1<len(a) else seconds
  unit=(sec-s)/(e-s)
  fadein=1-E(sec,10,10.27) if sec<11 else E(sec,seconds-1.9,seconds-.27) if i==181 else 0
  if i in (7,15,29,34,56,70,104,114,131,157,168,177) and (not j or a[j-1][1]!=i):fadein=max(fadein,1-E(sec,s,s+.19))
  if j+1<len(a) and a[j+1][1]!=i and a[j+1][1] in (7,15,29,34,56,70,104,114,131,157,168,177):fadein=max(fadein,E(sec,e-.14,e))
  surf=paint(sec,unit,i,b,m,(w,h),fadein);proc.stdin.write(surf.get_data())
  if (frame-start)%480==479:print(frame,round((frame-start+1)/(monotonic()-before),2),'fps',flush=True)
 proc.stdin.close()
 assert proc.wait()==0
 print('done',end,round((end-start)/(monotonic()-before),2),flush=True)
if __name__=='__main__':render(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],*map(int,sys.argv[4:]))
