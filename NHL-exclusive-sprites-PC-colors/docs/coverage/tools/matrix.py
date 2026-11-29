"""Coverage matrix: every animation (SPA) x {Genesis sprite mode, PC sprite mode}."""
import pandas as pd, json, re, os, sys, collections
CEN='/workspace/preview_v2/platform_unique/v2/frames_matrix.csv'
REPO='/workspace/wt-exclusive/NHL-exclusive-sprites-PC-colors/'
d=pd.read_csv(CEN,low_memory=False)

S={s:d[d.set==s].set_index('frame') for s in ['G92','G93','G94','S94','PC']}
# Overlay SPA membership and labels from the tables themselves (not the nearest-SPF heuristic).
LAB=json.load(open('/workspace/coverage/spa_labels.json'))
def _lab(game,f):
    key='PC' if game=='PC' else game
    if key=='PC':
        # PC census frame is 1-based key; labels are 0-based
        return LAB['PC']['labels'].get(str(f-1))
    return LAB.get(key,{}).get('labels',{}).get(str(f))
for game,df in list(S.items()):
    if game=='G92':
        continue
    spa_col=[]; lab_col=[]
    for f in df.index:
        L=_lab(game,f)
        if not L:
            spa_col.append(df.at[f,'spa'] if 'spa' in df.columns else ''); lab_col.append(df.at[f,'label'] if 'label' in df.columns else ''); continue
        if L['kind']=='spa':
            spa_col.append(' '.join(L['spas']))
        elif L['kind']=='code':
            spa_col.append('')
        else:
            spa_col.append('')
        lab_col.append(L['label'])
    df=df.copy(); df['spa']=spa_col; df['label']=lab_col; S[game]=df

pcspa=json.load(open('/workspace/coverage/pc_spa_frames.json')); pcspa.pop('SPAlist',None)
ex=pd.read_csv(REPO+'exclusive_frames.csv')
EX94=set(ex[ex.section=='94G only'].frame); EX93=set(ex[ex.section=='93 only'].frame)
UNC94=set(ex[ex.section=='uncertain'].frame)
RES94=set(ex[ex.section.str.contains('resolved')].frame)   # 94G frame whose same-slot PC frame is a redraw
bk=pd.read_csv('/workspace/g94-to-pc-zones/v5/backport/out/manifest.csv'); BK=set(bk.census_key)  # PC census keys (pc+1)
RESPC=set()
for r in ex[ex.section.str.contains('resolved')].itertuples():
    m=re.search(r'PC (\d+)',str(r.note))
    if m: RESPC.add(int(m.group(1))+1)
snm=pd.read_csv('/workspace/snes-to-pc/out/all/manifest.csv'); SN=set(snm.frame)
def load_extra():
    p='/workspace/coverage/extra_rendered.json'
    return json.load(open(p)) if os.path.exists(p) else {'g94':[], 'hot':False}
EXTRA=load_extra()
R94=EX94|set(EXTRA['g94'])      # G94 frames rendered in PC zones
def row(s,f):
    return S[s].loc[f] if f in S[s].index else None
def pcmode(game,f,depth=0):
    """-> (status, source) for a frame of `game` (1-based census key) in PC sprite mode"""
    if game=='PC': return 'covered','PC native'
    r=row(game,f)
    if r is None or r['empty']: return 'n/a','empty slot'
    if game=='G94':
        if r.PC_class=='match': return 'covered',f'PC native frame {int(r.PC_best)-1}'+(' (mirrored)' if r.PC_mirror else '')
        if f in R94: return 'covered','rendered_final3l_pc_locs/94g (hybrid, PC zones)' if f in EX94 else 'rendered_uncertain94_pc_zones (hybrid, PC zones)'
        if f in RES94: return 'covered','PC native redraw of this slot (visual review)'
        if f in UNC94 and pd.notna(r.PC_best): return 'partial',f'not an exclusive: nearest 95 PC redraw is frame {int(r.PC_best)-1} (different pose, score {r.PC_score}); not rendered'
        return ('partial' if r.PC_class=='ambiguous' else 'missing'), f'PC best {int(r.PC_best)-1 if pd.notna(r.PC_best) else "-"} score {r.PC_score}'
    if game in('G93','G92'):
        if game=='G92': 
            if r.G93_class=='match': return pcmode('G93',int(r.G93_best),depth+1)
        if r.PC_class=='match': return 'covered',f'PC native frame {int(r.PC_best)-1}'
        if game=='G93' and f in EX93: return 'covered','rendered_final3l_pc_locs/93g (93G exclusive, PC zones)'
        if r.G94_class=='match' and depth<3: return pcmode('G94',int(r.G94_best),depth+1)
        return ('partial' if r.PC_class=='ambiguous' else 'missing'), f'PC best {int(r.PC_best)-1 if pd.notna(r.PC_best) else "-"} score {r.PC_score}'
    if game=='S94':
        if r.PC_class=='match': return 'covered',f'PC native frame {int(r.PC_best)-1}'
        if r.G94_class=='match' and depth<3:
            st,src=pcmode('G94',int(r.G94_best),depth+1)
            if st=='covered': return st,'via 94G '+src
            if st=='partial': return st,'via 94G '+src
        if r.G93_class=='match' and depth<3:
            st,src=pcmode('G93',int(r.G93_best),depth+1)
            if st=='covered': return st,'via 93G '+src
            if st=='partial': return st,'via 93G '+src
        if f in SN: return 'covered','snes_to_pc/out/all/pc_idx (SNES->Genesis style->PC zones)'
        if r['category']=='nonplayer': return 'n/a','SNES-only UI/font/rink sprite (code-drawn)'
        return ('partial' if r.PC_class=='ambiguous' else 'missing'), f'PC best {r.PC_best} score {r.PC_score}'
def genmode(game,f,depth=0):
    """-> (status, source) for a frame of `game` in Genesis sprite mode (94G Genesis palette, line 2 = team)"""
    if game=='G94':
        r=row('G94',f)
        if r is None or r['empty']: return 'n/a','empty slot'
        return 'covered','94G native (player ROM)'
    if game=='PC':
        r=row('PC',f)
        if r is None or r['empty']: return 'n/a','empty slot'
        if r.G94_class=='match': return 'covered',f'94G native frame {int(r.G94_best)}'+(' (mirrored)' if r.G94_mirror else '')
        if f in BK: return 'covered','pc_to_genesis_backport/idx (backport'+(', weak look-alike)' if r.G94_class=='ambiguous' else ')')
        if f in RESPC: return 'covered','94G native, same slot (visual review: redraw)'
        return 'missing','-'
    if game in('G93','G92'):
        r=row(game,f)
        if r is None or r['empty']: return 'n/a','empty slot'
        if game=='G92' and r.G93_class=='match': return genmode('G93',int(r.G93_best),depth+1)
        if r.G94_class=='match': return 'covered',f'94G native frame {int(r.G94_best)}'
        return 'covered','93G native (player ROM)'+(' [93G-only]' if game=='G93' and f in EX93 else '')
    if game=='S94':
        r=row('S94',f)
        if r is None or r['empty']: return 'n/a','empty slot'
        if r.G94_class=='match': return 'covered',f'94G native frame {int(r.G94_best)}'
        if r.G93_class=='match': return 'covered',f'93G native frame {int(r.G93_best)}'
        if r.PC_class=='match' and depth<3:
            st,src=genmode('PC',int(r.PC_best),depth+1)
            if st=='covered': return st,f'via 95 PC frame {int(r.PC_best)-1}: '+src
        if f in SN: return 'covered','snes_to_pc/out/all/genesis_idx (SNES->Genesis style)'
        if r['category']=='nonplayer': return 'n/a','SNES-only UI/font/rink sprite (code-drawn)'
        return 'missing','-'
def frames_of(game,spa):
    if game=='PC': return [f+1 for f in pcspa.get(spa,[])]   # census key = PC+1
    x=S[game]; m=x.spa.fillna('').str.split().apply(lambda l: spa in l)
    return sorted(x.index[m])
def build():
    names=list(pcspa)
    for g in ['G94','G93','S94']:
        for n in sorted({x for x in S[g].spa.fillna('').str.split().explode() if isinstance(x,str) and x.startswith('SPA')}):
            if n not in names: names.append(n)
    rows=[]; frs=[]
    for n in names:
        rec=dict(spa=n,in_pc=n in pcspa,in_g94=bool(frames_of('G94',n)),in_g93=bool(frames_of('G93',n)),in_s94=bool(frames_of('S94',n)))
        for g in ['PC','G94','G93','S94']:
            fl=frames_of(g,n)
            for mode,fn in (('gen',genmode),('pc',pcmode)):
                cnt=collections.Counter()
                for f in fl:
                    st,src=fn(g,f); cnt[st]+=1
                    frs.append(dict(spa=n,engine=g,frame=f if g!='PC' else f-1,mode=mode,status=st,source=src))
                rec[f'{g}_{mode}_n']=len(fl)
                for k in('covered','partial','missing','n/a'): rec[f'{g}_{mode}_{k}']=cnt[k]
        rows.append(rec)
    # frames no SPA table references: split code-set vs truly unused
    def _kind(g,f):
        L=_lab(g,f)
        return L['kind'] if L else 'unused'
    for n, want in (('(code-drawn)', 'code'), ('(unused)', 'unused')):
        rec=dict(spa=n,in_pc=True,in_g94=True,in_g93=True,in_s94=True)
        for g in ['PC','G94','G93','S94']:
            x=S[g]
            fl=[f for f in x.index if (not bool(x.at[f,'empty'])) and _kind(g,f)==want]
            for mode,fn in (('gen',genmode),('pc',pcmode)):
                cnt=collections.Counter()
                for f in fl:
                    st,src=fn(g,f); cnt[st]+=1
                    frs.append(dict(spa=n,engine=g,frame=f if g!='PC' else f-1,mode=mode,status=st,source=src,
                                    label=_lab(g,f)['label'] if _lab(g,f) else ''))
                rec[f'{g}_{mode}_n']=len(fl)
                for k in('covered','partial','missing','n/a'): rec[f'{g}_{mode}_{k}']=cnt[k]
        rows.append(rec)
    return pd.DataFrame(rows),pd.DataFrame(frs)
if __name__=='__main__':
    tag=sys.argv[1] if len(sys.argv)>1 else 'before'
    A,F=build()
    A.to_csv(f'/workspace/coverage/animation_coverage_{tag}.csv',index=False); F.to_csv(f'/workspace/coverage/frame_coverage_{tag}.csv',index=False)
    # unique frames summary
    u=F.drop_duplicates(['engine','frame','mode'])
    print(u.groupby(['engine','mode','status']).size().unstack(fill_value=0))
    # unused frames (not in any SPA) summary
