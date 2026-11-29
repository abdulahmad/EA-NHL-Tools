#!/usr/bin/env python3
"""Label every frame by the SPA tables that reference it; code-set frames that no SPA uses
keep a code: tag; frames referenced by neither are 'unused'.
Sources: 94G frames94.asm, 93G frames93.asm, 94S frames94s.asm, 95PC frames.asm,
plus direct SPF / frame writes in each game's src (not comparisons)."""
import re, json, collections, os, sys

G94='/workspace/NHL94Genesis/src/frames94.asm'
G93='/workspace/NHLPA93Genesis/src/frames93.asm'
S94='/workspace/NHL94SNES/src/data/frames94s.asm'
PC='/workspace/scratch95main/src/data/engine/frames.asm'

def ev_expr(expr, env):
    e=expr.strip()
    def rep(m):
        n=m.group(0)
        if n not in env: raise KeyError(n)
        return str(env[n])
    # tokens: SPF names, .a/.b/.c/.off, numbers
    e=re.sub(r'SPF[A-Za-z0-9_]+|\.[A-Za-z][A-Za-z0-9_]*', rep, e)
    if re.search(r'[A-Za-z_.]', e): raise ValueError(e)
    return int(eval(e, {'__builtins__':{}}))

def parse_spf(text):
    env={}
    for l in text.splitlines():
        l=l.split(';')[0].rstrip()
        m=re.match(r'^(SPF[A-Za-z0-9_]+)\s*(?:=|equ)\s+(.+)$', l, re.I)
        if m:
            env[m.group(1)]=ev_expr(m.group(2), env)
    return env

def parse_genesis_spa(path):
    """94G / 93G: dc.w frame,time lists after .0, with .a/.b/.c aliases."""
    text=open(path).read()
    env=parse_spf(text)
    spas=collections.OrderedDict()
    cur=None; in_dirs=False; local=dict(env)
    for raw in text.splitlines():
        l=raw.split(';')[0].rstrip()
        if not l.strip(): continue
        m=re.match(r'^(SPA[A-Za-z0-9_]+)\s*=\s+\*-SPAlist', l)
        if m:
            cur=m.group(1); spas[cur]=[]; in_dirs=False
            # reset locals to SPF env (drop .a .b .c of previous table)
            local={k:v for k,v in env.items()}
            continue
        if cur is None: continue
        m=re.match(r'^\s*(\.[A-Za-z][A-Za-z0-9_]*)\s*(?:=|set)\s+(.+)$', l)
        if m:
            try: local[m.group(1)]=ev_expr(m.group(2), local)
            except Exception: pass
            continue
        if re.match(r'^\.0\b', l.strip()) or re.match(r'^\.0\s', l):
            in_dirs=True
        if not in_dirs: continue
        m=re.match(r'^\s*(?:\.[0-7]\s+)?dc\.w\s+(.+)$', l)
        if not m: continue
        items=[x.strip() for x in m.group(1).split(',') if x.strip()]
        # skip direction-offset words like .0-.t
        if any('-.' in x or '.t' in x or re.match(r'\.[0-7]$', x) for x in items):
            continue
        for i in range(0, len(items), 2):
            try: spas[cur].append(ev_expr(items[i], local))
            except Exception as e:
                # leftover unparsed
                spas.setdefault('_errors', []).append((cur, items[i], str(e)))
    # unique preserve order
    out={k:sorted(set(v)) for k,v in spas.items() if not k.startswith('_')}
    return env, out, spas.get('_errors', [])

def parse_snes_spa(path):
    text=open(path).read(); env=parse_spf(text)
    spas=collections.OrderedDict(); cur=None; in_dirs=False
    for raw in text.splitlines():
        l=raw.split(';')[0].rstrip()
        if not l.strip(): continue
        m=re.match(r'^(SPA[A-Za-z0-9_]+):', l)
        if m:
            if m.group(1)=='SPAlist': cur=None; in_dirs=False; continue
            cur=m.group(1); spas[cur]=[]; in_dirs=False; continue
        if cur is None: continue
        if re.match(r'^\.d0:', l.strip()) or re.match(r'^\.d0\s', l.strip()) or l.strip().startswith('.d0:'):
            in_dirs=True
        if not in_dirs: continue
        m=re.match(r'^\s*(?:\.d[0-7]:\s*)?dw\s+(.+)$', l)
        if not m: continue
        items=[x.strip() for x in m.group(1).split(',') if x.strip()]
        if any(re.match(r'\.d[0-7]$', x) for x in items): continue
        for i in range(0, len(items), 2):
            try: spas[cur].append(ev_expr(items[i], env))
            except Exception as e:
                spas.setdefault('_errors', []).append((cur, items[i], str(e)))
    out={k:sorted(set(v)) for k,v in spas.items() if not k.startswith('_')}
    return env, out, spas.get('_errors', [])

def parse_pc_spa(path):
    # reuse coverage/pcspa.py style but also SPF env
    text=open(path).read(); env=parse_spf(text)
    # also collect mid-file SPF equates already in parse_spf
    lines=text.split('\n')
    spas=collections.OrderedDict(); cur=None; direc=None
    for l0 in lines:
        l=l0.split(';')[0].rstrip()
        m=re.match(r'^(SPA\w+):', l)
        if m:
            cur=m.group(1); spas[cur]={}; direc=-1; continue
        if cur is None: continue
        if re.match(r'^\.(\d+):', l):
            direc=int(re.match(r'^\.(\d+):', l).group(1)); spas[cur][direc]=[]; continue
        m=re.match(r'^\s+dw\s+(.*)$', l)
        if m and direc is not None and direc>=0:
            items=[x.strip() for x in m.group(1).split(',') if x.strip()]
            spas[cur][direc]+=items
    out={}
    errs=[]
    for n,d in spas.items():
        fr=set()
        for items in d.values():
            for i in range(0, len(items)-1, 2):
                try: fr.add(ev_expr(items[i], env))
                except Exception as e: errs.append((n, items[i], str(e)))
        out[n]=sorted(fr)
    out.pop('SPAlist', None)
    return env, out, errs

def invert(spas):
    m=collections.defaultdict(list)
    for spa, frames in spas.items():
        for f in frames:
            if spa not in m[f]: m[f].append(spa)
    return dict(m)

# ----- code-set frames -----
ASSIGN_RE=re.compile(
    r'(?:move\.[wl]\s+#|dc\.w\s+|dw\s+|lda\.w\s+#|adc\.w\s+#|ld[axy]\s+#)'
    r'(SPF[A-Za-z0-9_]+(?:\s*[+-]\s*\d+)?)',
    re.I)


# code-drawn SPF groups: (name, count) — a write of the base (or base-1 SNES index) marks the group.
# Counts from the frames comments. Arrows also use a 3-frame window from a base.
CODE_GROUPS={
  'G94': [('SPFarrow',6),('SPFpad',3),('SPFreplay',1),('SPFgoal',2),('SPFgloves',1)],
  'G93': [('SPFarrow',6),('SPFpad',3),('SPFreplay',1),('SPFgoal',2),('SPFgloves',1)],
  'S94': [('SPFarrow',15),('SPFpad',6),('SPFreplay',1),('SPFgoal',2),('SPFfaceoff',10),
          ('SPFsmallfont',15),('SPFzamboni',1),('SPFbench',12),('SPFbigfont',38),
          ('SPFhat',9),('SPFhatshadow',1),('SPFcupover',8)],
  'PC':  [('SPFarrow',6),('SPFpad',3),('SPFreplay',1),('SPFgoal',2)],
}

def find_spf_exprs(line, env):
    """Every SPF...(+/-N) expression on a non-compare line."""
    out=[]
    for m in re.finditer(r'SPF[A-Za-z0-9_]+(?:\s*[+-]\s*\d+)*', line):
        expr=re.sub(r'\s+','',m.group(0))
        try: out.append((expr, ev_expr(expr, env)))
        except Exception: pass
    return out

def find_code_sets(src_roots, env, exclude_basenames, groups=None):
    refs=collections.defaultdict(list)
    data_or_assign=re.compile(r'\b(?:move\.[wl]|dc\.w|dw|lda\.w|adc\.w|ldx\.w|ldy\.w)\b', re.I)
    cmp_re=re.compile(r'\b(?:cmpi?|cpx|cpy)\.', re.I)
    for root in src_roots:
        for dirpath, _, files in os.walk(root):
            for fn in files:
                if not fn.endswith(('.asm','.s','.inc','.c')): continue
                if fn in exclude_basenames: continue
                path=os.path.join(dirpath, fn)
                try: lines=open(path, errors='replace').read().splitlines()
                except Exception: continue
                for i, raw in enumerate(lines, 1):
                    l=raw.split(';')[0]
                    if cmp_re.search(l): continue
                    if not data_or_assign.search(l): continue
                    for expr,v in find_spf_exprs(l, env):
                        # SNES DrawSprite index is frame-1: SPFfoo-1 means frame SPFfoo
                        frame=v
                        tag=expr
                        if expr.endswith('-1'):
                            frame=v+1
                            tag=expr[:-2] if expr.endswith('-1') else expr
                        refs[frame].append((os.path.relpath(path, root), i, tag))
                        if 'arrow' in expr.lower():
                            for k in range(1,3):
                                refs[frame+k].append((os.path.relpath(path, root), i, tag+f'+{k}'))
    # fill known groups when any frame of the group was written
    if groups:
        mentioned=set()
        for fr,lst in refs.items():
            for _,_,tag in lst:
                for name,_n in groups:
                    if tag.startswith(name):
                        mentioned.add(name)
        for name,n in groups:
            if name not in env: continue
            base=env[name]
            if name in mentioned or any(base<=f<base+n for f in refs):
                for k in range(n):
                    if base+k not in refs:
                        refs[base+k].append(('(group)', 0, f'{name}+{k}' if k else name))
    return refs

def add_literal(refs, frame, where):
    refs[frame].append(where)

def main():
    games={}
    # 94G
    env94, spa94, err94 = parse_genesis_spa(G94)
    code94=find_code_sets(['/workspace/NHL94Genesis/src'], env94, {'frames94.asm'}, CODE_GROUPS['G94'])
    # known hex frame writes in 94G
    add_literal(code94, 0x346, ('engine/video94.asm', 614, '$346'))  # pad3 arrows base
    add_literal(code94, 0x347, ('engine/video94.asm', 614, '$346+1'))
    add_literal(code94, 0x348, ('engine/video94.asm', 614, '$346+2'))
    add_literal(code94, 0x349, ('engine/video94.asm', 620, '$349'))
    add_literal(code94, 0x34A, ('engine/video94.asm', 620, '$349+1'))
    add_literal(code94, 0x34B, ('engine/video94.asm', 620, '$349+2'))
    add_literal(code94, 0x34C, ('engine/setup94.asm', 346, '$34C'))
    add_literal(code94, 0x34D, ('engine/setup94.asm', 352, '$34D'))
    # 93G
    env93, spa93, err93 = parse_genesis_spa(G93)
    code93=find_code_sets(['/workspace/NHLPA93Genesis/src'], env93, {'frames93.asm'}, CODE_GROUPS['G93'])
    # 94S
    envS, spaS, errS = parse_snes_spa(S94)
    codeS=find_code_sets(['/workspace/NHL94SNES/src'], envS, {'frames94s.asm'}, CODE_GROUPS['S94'])
    # 95PC (0-based)
    envP, spaP, errP = parse_pc_spa(PC)
    codeP=find_code_sets(['/workspace/scratch95main/src'], envP, {'frames.asm'}, CODE_GROUPS['PC'])

    def pack(name, env, spas, code, one_based, nframes, errors):
        inv=invert(spas)
        labels={}
        for f in range((1 if one_based else 0), nframes+1):
            spas_f=inv.get(f, [])
            code_f=code.get(f, [])
            HEXNAME={0x346:'arrow3',0x347:'arrow3+1',0x348:'arrow3+2',0x349:'arrow4',
                     0x34A:'arrow4+1',0x34B:'arrow4+2',0x34C:'pad3',0x34D:'pad4'}
            if spas_f:
                spas_f=sorted(spas_f)
                labels[f]={'label':' '.join(spas_f), 'spas':spas_f, 'kind':'spa', 'code':bool(code_f)}
            elif code_f:
                tags=[]
                for _,_,expr in code_f:
                    t=expr
                    if t.startswith('$') or (t[:1].isdigit() if False else False):
                        t=HEXNAME.get(f, t)
                    elif t.startswith('0x'):
                        t=HEXNAME.get(f,t)
                    if t not in tags: tags.append(t)
                if f in HEXNAME: tags=[HEXNAME[f]]+ [t for t in tags if t!=HEXNAME[f]]
                labels[f]={'label':'code:'+tags[0], 'spas':[], 'kind':'code', 'code_expr':tags, 'code':True}
            else:
                labels[f]={'label':'unused', 'spas':[], 'kind':'unused', 'code':False}
        return dict(spf=env, spas={k:v for k,v in spas.items()}, labels=labels, errors=errors, one_based=one_based, nframes=nframes)

    # frame counts from census / known
    games['G94']=pack('G94', env94, spa94, code94, True, 845, err94)
    games['G93']=pack('G93', env93, spa93, code93, True, 649, err93)
    games['S94']=pack('S94', envS, spaS, codeS, True, 976, errS)
    games['PC']=pack('PC', envP, spaP, codeP, False, 1133, errP)  # last 0-based frame; pack uses nframes as max inclusive? 
    json.dump({g:{**{k:v for k,v in d.items() if k!='labels'}, 'n_spa':sum(1 for x in d['labels'].values() if x['kind']=='spa'),
                 'n_code':sum(1 for x in d['labels'].values() if x['kind']=='code'),
                 'n_unused':sum(1 for x in d['labels'].values() if x['kind']=='unused')} for g,d in games.items()}, open('/tmp/spa_summary.json','w'))
    # write labels only + spas invert compactly
    out={g:{'one_based':d['one_based'],'nframes':d['nframes'],
            'errors':d['errors'],
            'spf':d['spf'],
            'spa_frames':d['spas'],
            'labels':{str(k):v for k,v in d['labels'].items()}} for g,d in games.items()}
    json.dump(out, open('/workspace/coverage/spa_labels.json','w'))
    for g,d in games.items():
        print(g, 'spas', len(d['spas']), 'errors', d['errors'][:5], 'n', d['nframes'],
              'spa', sum(x['kind']=='spa' for x in d['labels'].values()),
              'code', sum(x['kind']=='code' for x in d['labels'].values()),
              'unused', sum(x['kind']=='unused' for x in d['labels'].values()))
    # 94G 714-737 and 381-383 and 838-845
    L=games['G94']['labels']
    print('714-737 kinds', collections.Counter(L[f]['kind'] for f in range(714,738)))
    print('714-737', {f:L[f]['label'] for f in range(714,738)})
    print('377-390', {f:L[f]['label'] for f in range(377,391)})
    print('706-745', {f:(L[f]['kind'], L[f]['label']) for f in range(706,746)})
    print('838-845', {f:(L[f]['kind'], L[f]['label']) for f in range(838,846)})

if __name__=='__main__':
    main()
