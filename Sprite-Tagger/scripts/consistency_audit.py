"""Consistency audit: SPF group names/ranges and SPA names/frame lists for 93G, 94G, 94S and 95 PC across
the disassembly / decompilation (ground truth), the native C ports, NHL9X Studio's data files and the
Sprite-Tagger's data/anims_*.json. Read-only: prints a report and writes docs/consistency_audit.json.
Env: NHL94G_FRAMES_ASM, NHL93G_FRAMES_ASM, NHL94S_FRAMES_ASM, NHL95PC_SPATAB_ASM, NHL95PC_CONSTS_H,
NHL94G_CPORT_ANIM_H, NHL9X_DATA (defaults under /workspace)."""
import os,re,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim_tables
from common import DATA
W='/workspace';ST=os.environ.get('NHL9X_DATA',W+'/NHL9XStudio/data')
P=dict(g94=os.environ.get('NHL94G_FRAMES_ASM',W+'/NHL94Genesis/src/frames94.asm'),g93=os.environ.get('NHL93G_FRAMES_ASM',W+'/NHLPA93Genesis/src/frames93.asm'),
  s94=os.environ.get('NHL94S_FRAMES_ASM',W+'/NHL94SNES/src/data/frames94s.asm'),pc=os.environ.get('NHL95PC_SPATAB_ASM',W+'/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm'),
  pch=os.environ.get('NHL95PC_CONSTS_H',W+'/NHL95PC/src/c/include/consts.h'),cport=os.environ.get('NHL94G_CPORT_ANIM_H',W+'/NHL94Genesis-C-Port/src/anim_gen.h'))
def frames(T):return {n:{int(d):[int(s['frame']) for s in l] for d,l in D.items()} for n,D in T.items()}
def tagger(fn):
    j=json.load(open(os.path.join(DATA,fn)));return ({s['name']:s['start'] for s in j['spf']},{a['name']:{int(d):v['f'] for d,v in a['dirs'].items()} for a in j['anims']},j)
def spfmap(path,shift=0):return {s['name']:s['start']+shift for s in anim_tables.spf_ranges(path)}
def studio_snes(path):
    spa={};cur=None
    for l in open(path,encoding='latin1').read().splitlines():
        m=re.match(r'^(SPA\w+)\s*=\s*\*-SPAList',l)
        if m:cur=spa.setdefault(m[1],{});continue
        m=re.match(r'^\.(\d)\s+dc\.w\s+(.*)',l)
        if m and cur is not None:
            w=[int(x) for x in m[2].split(';')[0].split(',') if x.strip()];cur[int(m[1])]=w[0::2]
    return spa
def cmp_spf(a,b):
    out=[]
    for n in sorted(set(a)|set(b),key=lambda n:(a.get(n,b.get(n)),n)):
        if n not in a:out.append('%s only in second (%s)'%(n,b[n]))
        elif n not in b:out.append('%s only in first (%s)'%(n,a[n]))
        elif a[n]!=b[n]:out.append('%s start %s vs %s'%(n,a[n],b[n]))
    return out
def cmp_spa(a,b,shift=0,empty_ok=True):
    out=[]
    for n in sorted(set(a)|set(b)):
        if n not in a:out.append('%s only in second'%n);continue
        if n not in b:out.append('%s only in first'%n);continue
        for d in range(8):
            x=a[n].get(d,[]);y=[f+shift for f in b[n].get(d,[])]
            if x!=y and not (empty_ok and (not x or not y)):out.append('%s dir %d: %s vs %s'%(n,d,x[:6],y[:6]));break
    return out
R={}
def rep(key,first,second,diffs):
    R[key]={'first':first,'second':second,'n':len(diffs),'diffs':diffs}
    print('\n## %s\n%s vs %s: %d difference(s)'%(key,first,second,len(diffs)))
    for x in diffs[:25]:print('  -',x)
    if len(diffs)>25:print('  ... %d more'%(len(diffs)-25))
# ---- 94G ----
d94=frames(anim_tables.g94(P['g94'],timed=True));s94d=spfmap(P['g94'])
ts,ta,_=tagger('anims_94g.json')
rep('94G SPF: disassembly vs tagger','NHL94Genesis frames94.asm','tagger anims_94g.json',cmp_spf(s94d,ts))
rep('94G SPA: disassembly vs tagger','NHL94Genesis frames94.asm','tagger',cmp_spa(d94,ta))
rep('94G SPF: disassembly vs Studio','frames94.asm','NHL9XStudio data/frames94.asm',cmp_spf(s94d,spfmap(ST+'/frames94.asm')))
rep('94G SPA: disassembly vs Studio','frames94.asm','NHL9XStudio data/frames94.asm',cmp_spa(d94,frames(anim_tables.g94(ST+'/frames94.asm',timed=True))))
cp={m[1]:int(m[2],0) for m in re.finditer(r'#define (SPF\w+) (\S+)',open(P['cport']).read())}
rep('94G SPF: disassembly vs C port','frames94.asm','NHL94Genesis-C-Port src/anim_gen.h',cmp_spf(s94d,cp))
cpa=set(re.findall(r'#define (SPA\w+) ',open(P['cport']).read()))
rep('94G SPA names: disassembly vs C port','frames94.asm','anim_gen.h',['%s only in disassembly'%n for n in sorted(set(d94)-cpa)]+['%s only in C port'%n for n in sorted(cpa-set(d94))])
# ---- 93G ----
d93=frames(anim_tables.g94(P['g93'],timed=True));s93d=spfmap(P['g93'])
ts,ta,_=tagger('anims_93g.json')
rep('93G SPF: disassembly vs tagger','NHLPA93Genesis frames93.asm','tagger anims_93g.json',cmp_spf(s93d,ts))
rep('93G SPA: disassembly vs tagger','frames93.asm','tagger',cmp_spa(d93,ta))
rep('93G SPF: disassembly vs Studio','frames93.asm','NHL9XStudio data/frames93.asm',cmp_spf(s93d,spfmap(ST+'/frames93.asm')))
rep('93G SPA: disassembly vs Studio','frames93.asm','NHL9XStudio data/frames93.asm',cmp_spa(d93,frames(anim_tables.g94(ST+'/frames93.asm',timed=True))))
# ---- 94S ----
dS=frames(anim_tables.s94(P['s94'],timed=True));sSd=spfmap(P['s94'])
ts,ta,_=tagger('anims_94s.json')
rep('94S SPF: disassembly vs tagger','NHL94SNES frames94s.asm','tagger anims_94s.json',cmp_spf(sSd,ts))
rep('94S SPA: disassembly vs tagger','frames94s.asm','tagger',cmp_spa(dS,ta))
rep('94S SPF: disassembly vs Studio','frames94s.asm','NHL9XStudio data/frames94snes.asm',cmp_spf(sSd,spfmap(ST+'/frames94snes.asm')))
rep('94S SPA: disassembly vs Studio','frames94s.asm','NHL9XStudio data/frames94snes.asm',cmp_spa(dS,studio_snes(ST+'/frames94snes.asm')))
# ---- 95 PC ----
dP=frames(anim_tables.pc95(P['pc'],timed=True))
ts,ta,tj=tagger('anims_95pc.json')
rep('95PC SPA: SPAtab vs tagger','NHL95PC SPAtab (035_C9078)','tagger anims_95pc.json',cmp_spa(dP,ta))
alias={a['name']:a.get('alias') for a in tj['anims']}
ch={m[1]:int(m[2],16)*2 for m in re.finditer(r'#define (SPA\w+)\s+0x([0-9A-Fa-f]+)',open(P['pch']).read())}
dd=[]
for n,off in sorted(ch.items(),key=lambda x:x[1]):
    k='PCSPA@%d'%off
    if k not in alias:dd.append('%s = word 0x%X -> byte %d is not an SPA start in SPAtab'%(n,off//2,off))
    elif alias[k]!=n:dd.append('%s (consts.h) vs Studio name %s at %s'%(n,alias[k],k))
rep('95PC SPA names: decompilation consts.h vs Studio','NHL95PC src/c/include/consts.h (word offsets)','NHL9XStudio frames95pc.asm names (via tagger alias)',dd)
na=[a['name'] for a in tj['anims'] if not a.get('alias')]
rep('95PC SPA: SPAtab vs Studio names by order','SPAtab','NHL9XStudio frames95pc.asm',['%s has no Studio name (frame lists differ)'%n for n in na])
json.dump(R,open(os.path.join(os.path.dirname(DATA),'docs','consistency_audit.json'),'w'),indent=1)
