import render as r,sys
r.W,r.HEIGHT=320,180
for spec in sys.argv[1:]:
 n=int(spec);a=int(r.rows[n]['frame_in'])
 r.cv.imwrite('review/%03d.jpg'%n,r.draw((a+r.ends[n])//2))
