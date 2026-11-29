import pandas as pd, sys, json, os
sys.path.insert(0,os.path.dirname(__file__))
import groups
tag=sys.argv[1]
F=pd.read_csv(f'frame_coverage_{tag}.csv',keep_default_na=False)
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
bk=pd.read_csv(os.path.join(REPO,'pc_to_genesis_backport','manifest.csv')).set_index('census_key')
sn=pd.read_csv(os.path.join(REPO,'snes_to_pc','out','all','manifest.csv')).set_index('frame')
a94=pd.read_csv(os.path.join(REPO,'rendered_final3l_pc_locs','manifest.csv'))
a94=a94[a94.game=='94G'].set_index('frame')
NOTPLAYER_S={429,430,431,432,225,226,227,228,229,232}
import re
def q(r):
    s=r.source
    if r.status!='covered': return ''
    if 'native' in s and 'rendered' not in s and 'backport' not in s and 'SNES' not in s: return 'native'
    m=re.search(r'frame (\d+)',s)
    if 'backport' in s:
        k=None
        if r.engine=='PC': k=r.frame+1
        else:
            mm=re.search(r'via 95 PC frame (\d+)',s); k=int(mm.group(1))+1 if mm else None
        if k in bk.index:
            x=bk.loc[k]; fl=[]
            if x.kind=='goalie': fl.append('goalie')
            if x.tier=='ambiguous': fl.append('weak 94G look-alike exists')
            if bool(x.zone_flag): fl.append('unusual PC zones')
            if x.kind=='fixed': fl.append('fixed colours')
            return 'auto'+(' ('+', '.join(fl)+')' if fl else '')
        return 'auto'
    if 'SNES' in s and ('snes_to_pc' in s):
        if r.engine=='S94' and r.frame in sn.index:
            x=sn.loc[r.frame]; fl=[]
            if x.category=='goalie': fl.append('goalie, weakest')
            if x.status=='ambiguous': fl.append('may be a redraw of a frame we have')
            if r.frame in NOTPLAYER_S: fl.append('not a player (referee/cup): no meaningful conversion')
            return 'auto'+(' ('+', '.join(fl)+')' if fl else '')
    if 'rendered' in s:
        n=r.frame if r.engine=='G94' else None
        if n in a94.index and a94.loc[n].kind=='goalie': return 'auto (goalie: older model)'
        return 'auto'
    return 'auto'
F['quality']=F.apply(q,axis=1)
F['group']=F.spa.map(groups.group)
F.to_csv(f'frame_coverage_{tag}.csv',index=False)
A=pd.read_csv(f'animation_coverage_{tag}.csv',keep_default_na=False)
A['group']=A.spa.map(groups.group); A.to_csv(f'animation_coverage_{tag}.csv',index=False)
u=F.drop_duplicates(['engine','frame','mode'])
print(u.groupby(['mode','quality']).size().to_string())
