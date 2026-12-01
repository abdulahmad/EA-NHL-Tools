"""Read the animation tables: which direction slot (0-7) of which animation uses each frame.

Direction 0 = N (up the screen), then clockwise: 1 NE, 2 E, 3 SE, 4 S, 5 SW, 6 W, 7 NW (the 94G table order).
The slot is the way the sprite FACES, not the way it moves: the game indexes the table with facedir(a3)
(NHL94Genesis src/engine/logic94.asm, the .ia branch of the animation update: facedir -> slot, mirrored to (8-d)&7
when attribute bit 3 is set, i.e. a right-handed player drawn flipped). So skating backwards (SPAskateback) uses
the slot of the facing, and the stored, unflipped frame faces that slot's direction.

  g94(path)   NHL94Genesis src/frames94.asm (SPF equates + SPA tables). Frames are numbered from 1.
  pc95(path)  NHL95PC SPAtab bytes (src/dseg02/035_C9078_data_engine_35.asm). Frames are numbered from 0.

Both return {anim_name: {dir: [frame, ...]}} with frames in play order (repeats kept once)."""
import re,struct,collections
NAMES=['N','NE','E','SE','S','SW','W','NW']

def _ev(expr,G,L):
    e=re.sub(r'\.([A-Za-z_]\w*)',lambda m:'L_'+m[1],expr.strip())
    return int(eval(e,{'__builtins__':{}},{**G,**{'L_'+k:v for k,v in L.items()}}))

def g94(path):
    lines=open(path,encoding='latin1').read().splitlines()
    G={}
    for _ in range(3):                                   # SPF equates (some refer to later ones)
        for l in lines:
            m=re.match(r'^(SPF\w+)\s*=\s*([^;]+)',l)
            if m:
                try:G[m[1]]=_ev(m[2],G,{})
                except Exception:pass
    T=collections.OrderedDict();cur=None
    for l in lines:
        code=l.split(';')[0].rstrip()
        if not code.strip():continue
        m=re.match(r'^(SPA\w+)\s*=\s*\*-SPAlist',code)
        if m:cur=m[1];T[cur]={};L={};pend=[];lst=None;offs=0;flags=False;continue
        if cur is None or re.match(r'^SPA\w+_table:',code) or code.strip()=='.t':continue
        m=re.match(r'^\.(\w+)\s+(=|set)\s+(.+)$',code.strip())
        if m:L[m[1]]=_ev(m[3],G,L);continue
        m=re.match(r'^\.([0-7])\s*(?:dc\.w\s+(.*))?$',code.strip())
        if m:
            pend.append(int(m[1]));body=m[2]
            if body is None:continue
        else:
            m=re.match(r'^dc\.w\s+(.*)$',code.strip())
            if not m:continue
            body=m[1]
            if re.match(r'^\.[0-7]-\.t$',body.strip()):offs+=1;continue
            if offs==8 and not flags and lst is None and not pend:flags=True;continue
        if pend:
            lst=[];[T[cur].__setitem__(d,lst) for d in pend];pend=[];buf=[]
        toks=[t for t in body.split(',') if t.strip()]
        buf+= [_ev(t,G,L) for t in toks]
        while len(buf)>=2:
            f,t=buf[0],buf[1];buf=buf[2:]
            if f not in lst:lst.append(f)
            if t<0:lst=None;break
    return T

def pc95(path):
    L=open(path,encoding='latin1').read().split('\n')
    i=[k for k,l in enumerate(L) if l.startswith('SPAtab:')][0];by=[]
    for l in L[i+1:]:
        if not l.startswith('db'):break
        for v in l[2:].split(','):
            v=v.strip().split(';')[0].strip();by.append(int(v[:-1],16) if v.endswith('h') else int(v))
    b=bytes(by);w=struct.unpack('<%dh'%(len(b)//2),b[:len(b)//2*2])
    pos=1;T=collections.OrderedDict()
    while pos+8<len(w):
        h=[w[pos]&0x7FFF]+list(w[pos+1:pos+8])
        if any(x<0 or x>2000 for x in h):break
        end=pos+8;D={}
        for d,c in enumerate(h):
            q=pos+8+c;lst=[]
            while q+1<len(w):
                f,t=w[q],w[q+1];q+=2
                if f not in lst:lst.append(f)
                if t<0:break
            D[d]=lst;end=max(end,q)
        T['PCSPA@%d'%(pos*2)]=D;pos=end
    return T

def frame_dirs(T):
    """{frame: {dir: [anim, ...]}}"""
    F=collections.defaultdict(lambda:collections.defaultdict(list))
    for a,D in T.items():
        for d,lst in D.items():
            for f in lst:F[f][d].append(a)
    return F

if __name__=='__main__':
    for name,fn,p in(('94G',g94,'/workspace/NHL94Genesis/src/frames94.asm'),('95PC',pc95,'/workspace/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm')):
        T=fn(p);F=frame_dirs(T)
        print(name,'tables',len(T),'frames used',len(F),'one dir',sum(len(v)==1 for v in F.values()),'multi',sum(len(v)>1 for v in F.values()))
