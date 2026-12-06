import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fmsong import limit, stream, install
txt=open(sys.argv[1]).read().strip().split(';')
STEP=0.220588235*60          # frames per sequencer step (68 BPM 16ths)
notes=[]
for r in txt:
    t,l,p,v=map(float,r.split(','))
    if l<=0: continue
    s=round(t*STEP); e=round((t+l)*STEP)
    if e<=s: e=s+2
    notes.append((s,e,int(p),min(127,int(v/100*0x50)+0x10),0))
lim=limit(notes)
print(len(notes),'notes ->',len(lim),'after 5-voice limit; ends at frame',max(n[1] for n in lim))
s=stream(lim,{0:11})
rom=bytearray(open(sys.argv[2],'rb').read())
# put it in the free space after the last song stream? use the song area from $30 on (harness only)
import struct
at=struct.unpack('>I',rom[0x2C648+0x30*4:0x2C648+0x31*4])[0]
install(rom,0x34,s,at); print(len(s),'bytes')
open(sys.argv[3],'wb').write(rom)
