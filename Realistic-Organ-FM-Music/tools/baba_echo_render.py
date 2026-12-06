import sys, struct; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fmsong import limit_prio, stream2, install
notes=eval(open(sys.argv[1]).read())
mode=sys.argv[3]   # 'instr' or 'organ'
CH={10:0,8:1,2:2,1:3,11:4}
P={'synth':'01030102'+'222A0000'+'1F1F1F1F'+'0C0C0A0A'+'04040606'+'89895959'+'00000000'+'2CC0',
   'piano':'01070131'+'1E300006'+'5F5F5F5F'+'080E0505'+'03050202'+'A6F67676'+'00000000'+'1CC0',
   'bass': '01010111'+'18260000'+'1F1F1F1F'+'0A0C0808'+'02020202'+'48483838'+'00000000'+'24C0',
   'guitar':'01010201'+'1A182000'+'1F1F1F1F'+'04030302'+'01010101'+'27272728'+'00000000'+'38C0',
   'kick': '01010101'+'147F0000'+'1F1F1F1F'+'121F0F1F'+'00000000'+'FFFFFFFF'+'00000000'+'34C0',
   'snare':'0F070501'+'00000000'+'1F1F1F1F'+'12141315'+'00000000'+'FFFFFFFF'+'00000000'+'3FC0'}
SLOT={'synth':20,'piano':21,'bass':22,'guitar':23,'kick':24,'snare':25}
rom=bytearray(open(sys.argv[2],'rb').read())
for k,h in P.items():
    b=bytes.fromhex(h); assert len(b)==30,k
    rom[0x2C248+SLOT[k]*32:0x2C248+SLOT[k]*32+30]=b
nn=[]
for s,e,p,v,c in notes:
    if c==9:
        if mode=='organ': continue
        nn.append((s,e,28 if p==36 else 62,v,5 if p==36 else 6))
    else: nn.append((s,e,p,v,CH[c]))
D=round(0.512*60/2)
echo=[(a+D,b+D,p,max(8,int(v*0.45)),7) for a,b,p,v,c in nn if c==0]
nn+=echo
if mode=='instr':
    progs={0:20,1:20,2:21,3:22,4:23,5:24,6:25,7:20}; tr={}
    prio={5:9,6:9,3:8,4:7,0:6,2:5,1:4,7:1}
else:
    progs={c:11 for c in (0,1,2,3,4,7)}; tr={c:-12 for c in (0,1,2,3,4,7)}
    prio={3:8,4:7,0:6,2:5,1:4,7:1}
lim=limit_prio(nn,prio)
s=stream2(lim,progs,tr)
at=struct.unpack('>I',rom[0x2C648+0x30*4:0x2C648+0x31*4])[0]
install(rom,0x40,s,at)
open(sys.argv[4],'wb').write(rom)
print('echo kept',sum(1 for n in lim if n[4]==7),'of',len(echo));print(mode,len(nn),'->',len(lim),'notes',len(s),'bytes')
