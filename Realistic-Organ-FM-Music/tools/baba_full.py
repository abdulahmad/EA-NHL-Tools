import sys, struct, mido
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fmsong import limit, install
FPS=60
mid=mido.MidiFile(sys.argv[1])
t=0; on={}; notes=[]   # (s,e,pitch,vel,ch)
for x in mid:
    t+=x.time
    if x.type=='note_on' and x.velocity>0: on[(x.channel,x.note)]=(t,x.velocity)
    elif x.type in('note_off','note_on') and (x.channel,x.note) in on:
        s,v=on.pop((x.channel,x.note)); notes.append((round(s*FPS),round(t*FPS),x.note,v,x.channel))
end_demo=round(t*FPS)
G0=4.106; BAR=2.048
q=FPS*BAR/4
b0=round((G0+21*BAR)*FPS)
def at(beat): return b0+round(beat*q)
band=[]
prog=[(('F3','C4'),'F2',1),(('C3','G3'),'C2',1),(('Bb2','F3'),'Bb1',2)]
NI={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11,'Bb':10}
def m(s): return 12*(int(s[-1])+1)+NI[s[:-1]]
beat=0
for rep in range(2):
    for ch_,bass,bars in prog:
        for bar in range(bars):
            for off,dur in ((0,1.4),(1.5,0.4),(2,1.9)):
                for p in ch_: band.append((at(beat+off),at(beat+off+dur),m(p),110,11))
            for e in range(8): band.append((at(beat+e*0.5),at(beat+e*0.5+0.42),m(bass),100,1))
            for k in range(4): band.append((at(beat+k),at(beat+k+0.3),36 if k%2==0 else 40,120,9))
            beat+=4
# synth loop under the band: bars 18-21 of the demo, tiled
L0=round((G0+17*BAR)*FPS); L1=round((G0+21*BAR)*FPS)
notes=[n for n in notes if n[0]<L1]
loop=[n for n in notes if n[4] in (8,10) and L0<=n[0]<L1]
for k in range(1,3):
    off=(L1-L0)*k
    band+=[(s_+off,e_+off,p,v,c) for s_,e_,p,v,c in loop]
final=at(32)
for p in ('F2','F3','C4','F4'): band.append((final,final+round(3*q),m(p),120,11))
allnotes=[n for n in notes if n[4]!=9]+band
open(sys.argv[2],'w').write(repr(allnotes))
print('demo ends', end_demo/FPS,'s; total', (final+3*q)/FPS,'s;', len(allnotes),'notes')
