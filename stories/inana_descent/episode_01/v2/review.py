from pathlib import Path
import cv2 as cv,numpy as np
cv.setNumThreads(1)
tests=[1.7,8,14,24,29.6,38,55,83.86,89.94,139,141.44,217.8,232.14,244,256.38,265.23,271.1,277.37,286.6,292,307,309,310.17,317.8,332.84,343,376,394,406.5,441,443,473,499.89,502.31,521.99,528.76,541.55,565.95,574.8,586,595,610.7,631,642.26,648.89,658.4,672,690,705.97,718.5,737,750,755,770.37]
def sheet(inputs,name):
 imgs=[]
 for t,f in inputs:
  thumb=cv.resize(f,(320,180),interpolation=cv.INTER_AREA)
  cv.putText(thumb,'%02d:%05.2f'%(int(t//60),t%60),(7,173),cv.FONT_HERSHEY_SIMPLEX,.4,(255,230,185),1,cv.LINE_AA)
  imgs.append(thumb)
 for i in range((-len(imgs))%3):imgs.append(np.zeros_like(imgs[0]))
 if imgs:cv.imwrite('review/'+name+'.jpg',np.vstack([np.hstack(imgs[i:i+3]) for i in range(0,len(imgs),3)]))
def read():
 out=[]
 for line in sorted(set(Path('completed.log').read_text().splitlines()),key=lambda z:int(z.split()[0])):
  a,b=map(int,line.split());cap=cv.VideoCapture('shots/%05d.mp4'%a)
  assert cap.get(cv.CAP_PROP_FRAME_COUNT)==b-a
  for t in tests:
   i=round(24*t)
   if a<=i<b:
    cap.set(cv.CAP_PROP_POS_FRAMES,i-a);ok,f=cap.read();assert ok
    out.append((t,f))
  cap.release()
 for i in range(0,len(out),18):sheet(out[i:i+18],'check%d'%(i//18))
 print(len(out))
if __name__=='__main__':read()
