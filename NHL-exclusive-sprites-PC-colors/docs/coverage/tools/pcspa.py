import re,json,collections
SRC='/workspace/scratch95main/src/data/engine/frames.asm'
def parse():
    lines=open(SRC).read().split('\n')
    eq={}
    # equates
    for l in lines:
        m=re.match(r'^(SPF\w+)\s+equ\s+([^;]+)',l)
        if m: eq[m.group(1)]=m.group(2).strip()
    def ev(expr,depth=0):
        expr=expr.strip()
        def rep(m):
            n=m.group(0)
            return '('+str(ev(eq[n],depth+1))+')' if n in eq else n
        e=re.sub(r'SPF\w+',rep,expr)
        return eval(e)
    spas=collections.OrderedDict(); cur=None; direc=None
    for l in lines:
        l0=l.split(';')[0].rstrip()
        m=re.match(r'^(SPA\w+):',l0)
        if m: cur=m.group(1); spas[cur]={}; direc=-1; continue
        if cur is None: continue
        if re.match(r'^\.(\d+):',l0):
            direc=int(re.match(r'^\.(\d+):',l0).group(1)); spas[cur][direc]=[]; continue
        m=re.match(r'^\s+dw\s+(.*)$',l0)
        if m and direc is not None and direc>=0:
            items=[x.strip() for x in m.group(1).split(',') if x.strip()]
            spas[cur][direc]+=items
    out={}
    for n,d in spas.items():
        fr=set()
        for k,items in d.items():
            for i in range(0,len(items)-1,2):
                try: fr.add(int(ev(items[i])))
                except Exception as e: pass
        out[n]=sorted(fr)
    return out
if __name__=='__main__':
    o=parse(); json.dump(o,open('pc_spa_frames.json','w'))
    print(len(o)); allf=set(f for v in o.values() for f in v); print(len(allf),min(allf),max(allf))
    for k in list(o)[:5]: print(k,len(o[k]),o[k][:6])
