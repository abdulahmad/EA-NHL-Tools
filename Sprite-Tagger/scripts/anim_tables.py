"""Read the animation tables: which direction slot (0-7) of which animation uses each frame.

Direction 0 = N (up the screen), then clockwise: 1 NE, 2 E, 3 SE, 4 S, 5 SW, 6 W, 7 NW (the 94G table order).
The slot is the way the sprite FACES, not the way it moves: the game indexes the table with facedir(a3)
(NHL94Genesis src/engine/logic94.asm, the .ia branch of the animation update: facedir -> slot, mirrored to (8-d)&7
when attribute bit 3 is set, i.e. a right-handed player drawn flipped). So skating backwards (SPAskateback) uses
the slot of the facing, and the stored, unflipped frame faces that slot's direction.

  g94(path)   NHL94Genesis src/frames94.asm (SPF equates + SPA tables). Frames are numbered from 1.
  pc95(path)  NHL95PC SPAtab bytes (src/dseg02/035_C9078_data_engine_35.asm). Frames are numbered from 0.
  s93(path)   NHLPA93SNES src/data/frames93s.asm (SPF equates + SPA tables). Frames are numbered from 1.
  s94(path)   NHL94SNES src/data/frames94s.asm (SPF equates + SPA tables). Frames are numbered from 1.

Both return {anim_name: {dir: [frame, ...]}} with frames in play order (repeats kept once).
Pass timed=True to keep every step as {'frame','time','end'} (time is abs(ticks); end is True
when the table stored a negative time, which stops the list). Repeats are kept.

  spf_ranges(path)  SPF equates as named frame-list groups {name,start,end} (end may be None
  for the last group). Not available for 95 PC (no SPF names in SPAtab)."""
import re,struct,collections
NAMES=['N','NE','E','SE','S','SW','W','NW']

def _ev(expr,G,L):
    e=re.sub(r'\.([A-Za-z_]\w*)',lambda m:'L_'+m[1],expr.strip())
    return int(eval(e,{'__builtins__':{}},{**G,**{'L_'+k:v for k,v in L.items()}}))

def g94(path,timed=False):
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
            if timed:lst.append({'frame':int(f),'time':abs(int(t)),'end':int(t)<0})
            elif f not in lst:lst.append(f)
            if t<0:lst=None;break
    return T

def pc95(path,timed=False):
    L=open(path,encoding='latin1').read().split('\n')
    i=[k for k,l in enumerate(L) if l.startswith('SPAtab:')][0];by=[]
    k=i+1
    for l in L[i+1:]:
        k+=1
        if not l.startswith('db'):break
        for v in l[2:].split(','):
            v=v.strip().split(';')[0].strip();by.append(int(v[:-1],16) if v.endswith('h') else int(v))
    # SPAtab's last word straddles the next label: the disassembly puts `priolist:` one byte before the end
    # of the final SPA step (705, -12 = 0FFF4h), so its high byte is priolist's first byte (0FFh). Read it.
    if len(by)%2:
        for l in L[k-1:k+3]:
            if l.startswith('db'):v=l[2:].split(',')[0].strip();by.append(int(v[:-1],16) if v.endswith('h') else int(v));break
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
                if timed:lst.append({'frame':int(f),'time':abs(int(t)),'end':int(t)<0})
                elif f not in lst:lst.append(f)
                if t<0:break
            D[d]=lst;end=max(end,q)
        T['PCSPA@%d'%(pos*2)]=D;pos=end
    return T

def s93(path,timed=False):
    """NHLPA93SNES src/data/frames93s.asm. SPF equates, then SPA tables as 8 direction word-offsets
    plus frame/time lists (`dw SPF..,time,...` ending in a negative time). Frames numbered from 1."""
    lines=open(path,encoding='latin1').read().splitlines()
    G={}
    for _ in range(5):
        for l in lines:
            m=re.match(r'^(SPF\w+)\s*=\s*([^;]+)',l)
            if m:
                try:G[m[1]]=_ev(m[2],G,{})
                except Exception:pass
    T=collections.OrderedDict();started=False;i=0
    while i<len(lines):
        code=lines[i].split(';')[0].rstrip()
        if re.search(r'^SPAlist:',code.strip()):
            started=True;i+=1;continue
        if not started:
            i+=1;continue
        m=re.match(r'^(SPA\w+)_table:\s*$',code.strip())
        if not m:
            i+=1;continue
        cur=m[1];labels=[]
        i+=1
        while i<len(lines) and len(labels)<8:
            c=lines[i].split(';')[0]
            mm=re.search(r'dw\s+\.(\w+)-'+re.escape(cur)+r'_table',c)
            if mm:labels.append(mm.group(1));i+=1
            elif c.strip():
                break
            else:
                i+=1
        if len(labels)<8:
            continue
        while i<len(lines) and not re.match(r'^\.(\w+):',lines[i].split(';')[0].strip()):
            i+=1
        lists=collections.OrderedDict()
        curlab=None;buf=[]
        def flush(lab,buf):
            if lab is None:return []
            lst=lists.setdefault(lab,[])
            while len(buf)>=2:
                f,tm=buf[0],buf[1];buf=buf[2:]
                if timed:lst.append({'frame':int(f),'time':abs(int(tm)),'end':int(tm)<0})
                elif f not in lst:lst.append(f)
                if tm<0:break
            return buf
        while i<len(lines):
            c=lines[i].split(';')[0]
            if re.match(r'^\s*assert\b',c) or re.match(r'^SPA\w+',c.strip()):
                break
            mm=re.match(r'^\.(\w+):\s*dw\s+(.*)$',c.strip())
            if mm:
                buf=flush(curlab,buf);curlab=mm.group(1);buf=[];body=mm.group(2)
            else:
                mm=re.match(r'^\s*dw\s+(.*)$',c)
                if not mm or curlab is None:
                    i+=1;continue
                body=mm.group(1)
            toks=[t for t in body.split(',') if t.strip()]
            buf+=[_ev(t,G,{}) for t in toks]
            i+=1
        flush(curlab,buf)
        D={}
        for d,lab in enumerate(labels):
            D[d]=list(lists.get(lab,[]))
        T[cur]=D
    return T

def s94(path,timed=False):
    """NHL94SNES src/data/frames94s.asm. SPF equates, then SPA tables as
    `dw .d0,.d1,...` direction pointers plus frame/time lists. Frames numbered from 1.
    A slot that points at another SPA (not a .d label) is left empty for that direction."""
    lines=open(path,encoding='latin1').read().splitlines()
    G={}
    for _ in range(5):
        for l in lines:
            m=re.match(r'^(SPF\w+)\s*=\s*([^;]+)',l)
            if m:
                try:G[m[1]]=_ev(m[2],G,{})
                except Exception:pass
    T=collections.OrderedDict();started=False;i=0
    while i<len(lines):
        code=lines[i].split(';')[0].rstrip()
        if re.search(r'^SPAlist:',code.strip()):
            started=True;i+=1;continue
        if not started:
            i+=1;continue
        m=re.match(r'^(SPA\w+)\s*:\s*$',code.strip())
        if not m:
            i+=1;continue
        cur=m.group(1);i+=1
        # skip blanks
        while i<len(lines) and not lines[i].split(';')[0].strip():
            i+=1
        if i>=len(lines):break
        c=lines[i].split(';')[0]
        mm=re.search(r'^\s*dw\s+(.+)$',c)
        if not mm:
            continue
        raw=[t.strip() for t in mm.group(1).split(',') if t.strip()]
        labels=[]
        for t in raw:
            lm=re.match(r'\.(\w+)$',t)
            labels.append(lm.group(1) if lm else None)
        i+=1
        # skip attribute word
        while i<len(lines) and not re.match(r'^\.(\w+):',lines[i].split(';')[0].strip()):
            if re.match(r'^(SPA\w+)\s*:\s*$',lines[i].split(';')[0].strip()):
                break
            i+=1
        lists=collections.OrderedDict()
        curlab=None;buf=[]
        def flush(lab,buf):
            if lab is None:return []
            lst=lists.setdefault(lab,[])
            while len(buf)>=2:
                f,tm=buf[0],buf[1];buf=buf[2:]
                if timed:lst.append({'frame':int(f),'time':abs(int(tm)),'end':int(tm)<0})
                elif f not in lst:lst.append(f)
                if tm<0:break
            return buf
        while i<len(lines):
            c=lines[i].split(';')[0]
            if re.match(r'^(SPA\w+)\s*:\s*$',c.strip()):
                break
            mm=re.match(r'^\.(\w+):\s*dw\s+(.*)$',c.strip())
            if mm:
                buf=flush(curlab,buf);curlab=mm.group(1);buf=[];body=mm.group(2)
            else:
                mm=re.match(r'^\s*dw\s+(.*)$',c)
                if not mm or curlab is None:
                    i+=1;continue
                body=mm.group(1)
            toks=[t for t in body.split(',') if t.strip()]
            buf+=[_ev(t,G,{}) for t in toks]
            i+=1
        flush(curlab,buf)
        D={}
        for d,lab in enumerate(labels):
            D[d]=list(lists.get(lab,[])) if lab else []
        T[cur]=D
        continue
    return T


def spf_ranges(path):
    """Named SPF frame-list groups from SPF equates. Each name is the first frame of a
    range; end is the next group's start minus 1, or None for the last group."""
    lines=open(path,encoding='latin1').read().splitlines()
    G={}
    for _ in range(6):
        for l in lines:
            m=re.match(r'^(SPF\w+)\s*=\s*([^;]+)',l)
            if m:
                try:G[m[1]]=_ev(m[2],G,{})
                except Exception:pass
    seen=set();ordered=[]
    for l in lines:
        m=re.match(r'^(SPF\w+)\s*=',l)
        if m and m[1] in G and m[1] not in seen:
            seen.add(m[1]);ordered.append((m[1],int(G[m[1]])))
    ordered.sort(key=lambda x:x[1])
    out=[]
    for i,(n,s) in enumerate(ordered):
        end=ordered[i+1][1]-1 if i+1<len(ordered) else None
        out.append({'name':n,'start':s,'end':end})
    return out

def frame_dirs(T):
    """{frame: {dir: [anim, ...]}}"""
    F=collections.defaultdict(lambda:collections.defaultdict(list))
    for a,D in T.items():
        for d,lst in D.items():
            for f in lst:F[f][d].append(a)
    return F

if __name__=='__main__':
    for name,fn,p in(('94G',g94,'/workspace/NHL94Genesis/src/frames94.asm'),('95PC',pc95,'/workspace/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm'),('93G',g94,'/workspace/NHLPA93Genesis/src/frames93.asm'),('93S',s93,'/workspace/NHLPA93SNES/src/data/frames93s.asm'),('94S',s94,'/workspace/NHL94SNES/src/data/frames94s.asm')):
        T=fn(p);F=frame_dirs(T)
        print(name,'tables',len(T),'frames used',len(F),'one dir',sum(len(v)==1 for v in F.values()),'multi',sum(len(v)>1 for v in F.values()))
