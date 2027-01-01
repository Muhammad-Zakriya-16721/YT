from motion import *
for r in read()[int(sys.argv[1]):int(sys.argv[2])]:
 i,a,b,n=r[:4]
 if not Path('art/%d.png'%(n//4)).exists():continue
 flag=Path(f'cuts/{a:05}.ok')
 if flag.exists():continue
 run(a,b)
 flag.write_text(str(b-a))
