import sys, struct; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from cartparse import parse
from fmsong import limit_prio, stream2, install
rom=bytearray(open(sys.argv[1],'rb').read()); out=sys.argv[2]; D=int(sys.argv[3])
SST=0x2C648; at=struct.unpack('>I',rom[SST+0x30*4:SST+0x31*4])[0]
streams={}
for sid in (0x5A,0x34,0x40,0x42,0x49,0x58):
    n,o,t=parse(rom,sid)
    echo=[(s+D,e+D,p,max(8,int(v*0.45)),7) for s,e,p,v,c in n]
    lim=limit_prio(n+echo,{0:9,7:1})
    streams[sid]=(stream2(lim,{0:11,7:11},{}),sum(1 for x in lim if x[4]==7),len(echo))
for sid,(s,k,ne) in streams.items():
    at=install(rom,sid,s,at); print(hex(sid),len(s),'bytes, echo kept',k,'of',ne)
open(out,'wb').write(rom)
