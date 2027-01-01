import render as r,sys
args=list(map(int,sys.argv[1:]))
for a,b in zip(args[::2],args[1::2]):r.render(a,b)
