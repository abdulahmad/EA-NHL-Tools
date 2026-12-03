"""Parse the 94 SNES animation tables (NHL94SNES src/data/frames94s.asm) with source line numbers.
Each SPA: 8 direction slots (facedir 0 N .. 7 NW, clockwise), attribute word (bit 0 = loops), and the frame lists
(pairs of SPF frame, ticks; a negative tick ends the list). A slot may name another SPA instead of a list."""
import re,subprocess,collections
REPO='/workspace/NHL94SNES'; REF='origin/main'; PATH='src/data/frames94s.asm'
DIRS=['N','NE','E','SE','S','SW','W','NW']
def source():
    return subprocess.run(['git','-C',REPO,'show',f'{REF}:{PATH}'],capture_output=True,text=True,check=True).stdout
def commit():
    return subprocess.run(['git','-C',REPO,'rev-parse',REF],capture_output=True,text=True,check=True).stdout.strip()
def parse(txt=None):
    txt=txt or source(); L=txt.splitlines(); E={}
    for _ in range(3):
        for l in L:
            m=re.match(r'^(SPF\w+)\s*=\s*([^;]+)',l)
            if m:
                try:E[m[1]]=int(eval(m[2].strip(),{},dict(E)))
                except Exception:pass
    T=collections.OrderedDict(); cur=None; lab=None; want=None
    for i,l in enumerate(L,1):
        code=l.split(';')[0].rstrip()
        m=re.match(r'^(SPA\w+):',code)
        if m: cur=m[1]; T[cur]=dict(name=cur,line=i,slots=None,attr=None,lists={},list_line={}); want='slots'; lab=None; continue
        if cur is None: continue
        if code.strip().startswith('padbyte'): cur=None; continue
        mm=re.match(r'^\s*(\.d[0-7]:)?\s*dw\s+(.*)$',code)
        if not mm: continue
        body=[t.strip() for t in mm[2].split(',') if t.strip()]
        if mm[1]: lab=mm[1][1:-1]; T[cur]['lists'][lab]=[]; T[cur]['list_line'][lab]=i
        elif want=='slots': T[cur]['slots']=body; T[cur]['slots_line']=i; want='attr'; continue
        elif want=='attr': T[cur]['attr']=int(body[0]); want=None; continue
        for k in range(0,len(body)-1,2):
            T[cur]['lists'][lab].append((int(eval(body[k],{},E)),int(body[k+1])))
    return T,E
def resolved(T):
    """per SPA, per direction: ('list', label, [(frame,ticks)..]) or ('spa', other SPA name)"""
    R={}
    for a,s in T.items():
        R[a]=[]
        for d,slot in enumerate(s['slots']):
            if slot.startswith('.'): R[a].append(('list',slot[1:],s['lists'][slot[1:]]))
            else: R[a].append(('spa',slot,None))
    return R
if __name__=='__main__':
    T,E=parse(); R=resolved(T)
    print(commit(),len(T),'SPAs')
    for a,r in R.items():
        labs=[x[1] for x in r]; print(f"{a:18s} L{T[a]['line']:4d} slots {labs} distinct {len(set(labs))}")
