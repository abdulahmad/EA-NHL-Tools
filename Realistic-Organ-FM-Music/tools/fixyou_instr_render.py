import sys, struct; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fmsong import limit_prio, stream2, install
rows=[list(map(float,r.split(','))) for r in open(sys.argv[1]).read().strip().split(';') if r]
mode=sys.argv[3]
FPS_STEP=60/138/4*60
P={'piano':'01070131'+'1E300006'+'5F5F5F5F'+'080E0505'+'03050202'+'A6F67676'+'00000000'+'1CC0',
   'synth':'01310171'+'181C0000'+'1F1F1F1F'+'05050404'+'02020101'+'27271717'+'00000000'+'34C0',
   'bass': '01010111'+'18260000'+'1F1F1F1F'+'0A0C0808'+'02020202'+'48483838'+'00000000'+'24C0',
   'guitar':'01010201'+'1A182000'+'1F1F1F1F'+'04030302'+'01010101'+'27272728'+'00000000'+'38C0',
   'kick': '01010101'+'147F0000'+'1F1F1F1F'+'121F0F1F'+'00000000'+'FFFFFFFF'+'00000000'+'34C0',
   'snare':'0F070501'+'00000000'+'1F1F1F1F'+'12141315'+'00000000'+'FFFFFFFF'+'00000000'+'3FC0'}
SLOT={'piano':21,'synth':20,'bass':22,'guitar':23,'kick':24,'snare':25}
rom=bytearray(open(sys.argv[2],'rb').read())
for k,h in P.items():
    b=bytes.fromhex(h); assert len(b)==30,k
    rom[0x2C248+SLOT[k]*32:0x2C248+SLOT[k]*32+30]=b
CH={32:0,57:1,44:2,48:3,58:4}
notes=[]
for t,l,p,v,i in rows:
    i=int(i); p=int(p)
    if l<=0: continue
    s=round(t*FPS_STEP); e=max(s+2,round((t+l)*FPS_STEP)); vel=min(127,int(0x10+v*0.8))
    if i in (53,42):
        if mode=='organ': continue
        if (i,p)==(53,39): notes.append((s,s+8,28,vel,5))
        elif (i,p)==(53,44): notes.append((s,s+8,62,vel,6))
        continue
    notes.append((s,e,p,vel,CH[i]))
def thin(ns,ch,keep):
    from collections import defaultdict
    g=defaultdict(list)
    for n in ns:
        if n[4]==ch: g[n[0]].append(n)
    out=[n for n in ns if n[4]!=ch]
    for t,l in g.items():
        l.sort(key=lambda n:n[2])
        out+= [l[-1]] if keep==1 or len(l)==1 else [l[0],l[-1]]
    return out
notes=thin(notes,0,1); notes=thin(notes,1,2); notes=thin(notes,4,2)
# FM echo: the lead (flute/guitar line) again an eighth later, quieter, on midi channel 7
D=round(4*FPS_STEP)
echo=[(s+D,e+D,p,max(8,int(v*0.45)),7) for s,e,p,v,c in notes if c==0]
notes+=echo
if mode=='instr':
    progs={0:20,1:21,2:23,3:22,4:21,5:24,6:25,7:20}; tr={}
    prio={5:10,6:10,3:9,0:8,2:7,1:6,7:5.5,4:5}
else:
    progs={c:11 for c in (0,1,2,3,4,7)}; tr={c:-12 for c in (0,1,2,3,4,7)}
    prio={3:9,0:8,2:7,1:6,4:5,7:1}
lim=limit_prio(notes,prio)
s=stream2(lim,progs,tr)
at=struct.unpack('>I',rom[0x2C648+0x30*4:0x2C648+0x31*4])[0]
install(rom,0x40,s,at)
open(sys.argv[4],'wb').write(rom)
print(mode,len(notes),'->',len(lim),'notes',len(s),'bytes; echo kept',sum(1 for n in lim if n[4]==7),'of',len(echo),'; end frame',max(n[1] for n in lim))
