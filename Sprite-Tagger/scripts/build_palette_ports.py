"""Zone correspondence between 94G (Genesis), 94S (SNES) and 95 PC, and the guide-palette ports built on it.

Mapping evidence (nothing is guessed; an index without enough evidence is listed as ambiguous / unmapped):
  * 94S <-> 94G: pixel co-occurrence on census-matched frames (data/frame_matches.json, 540 pairs), aligned on
    the frame origins (scripts/zone_overlap.py), plus team-colour agreement: for each SNES index, which Genesis
    index has the closest colour over the 56 team palettes (same team and side).
    A SNES index maps to a Genesis index when the overlap share is >= 0.40 ("strong"), or when the overlap's top
    Genesis index is also one of the two closest by team colour ("corroborated"). Otherwise it is "ambiguous".
  * 95 PC <-> 94G: palettes/pc_to_genesis_map.json (the approved pc_to_genesis_backport zone -> ramp table).
  * 95 PC <-> 94S goes through 94G.
Locked (fixed) indices keep the target system's stock colour:
  * 94S: palettes/snes94_guide.json locked_snes_indices (identical in all 56 uniform palettes).
  * 94G: identical in every team's home and away palette (palettes/teams_94g.json, the C port's CRAM lines).
  * 95 PC: identical in every team's home and away palette (palettes/teams_95pc.json).
Writes palettes/zone_map.json and palettes/port_<source>_to_<target>.json."""
import os,sys,json,math,struct,base64,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
from zone_overlap import cooc
PAL=os.path.join(ROOT,'palettes');J=lambda f:json.load(open(os.path.join(ROOT,f)))
SN=os.environ.get('NHL94SNES_DIR','/workspace/NHL94SNES');SP=os.path.join(SN,'Extracted/data/gfx/Pals')
def rgb5(w):return [(w&31)*255//31,((w>>5)&31)*255//31,((w>>10)&31)*255//31]
def main():
    g94=J('palettes/teams_94g.json')['teams'];p95=J('palettes/teams_95pc.json')['teams']
    sg=J('palettes/snes94_guide.json');gz={e['index']:e for e in J('zones/genesis94.json')['entries']}
    pz={e['index']:e for e in J('zones/pc95.json')['entries']};pmap=J('palettes/pc_to_genesis_map.json')['map']
    abdul={int(k):v for k,v in J('palettes/abdul_genesis_fight_psd.json')['colours'].items()}
    # ---- locked sets ----
    def locked_of(T,n,off):
        out={}
        for i in range(n):
            vs={tuple(T[t][s][i]) for t in T for s in ('home','away')}
            if len(vs)==1:out[off+i]=list(vs.pop())
        return out
    gl=locked_of(g94,16,32);gl.pop(32,None)
    pl=locked_of(p95,256,0)
    sl={32+i:sg['colours'][str(32+i)] for i in sg['locked_snes_indices'] if i}
    # ---- 94S -> 94G ----
    C,npairs=cooc('94S','94G',anchor={34:34,46:46,47:47})
    ov=collections.defaultdict(collections.Counter)
    for (a,b),n in C.items():ov[a][b]+=n
    D=collections.defaultdict(float);teams=[t for t in g94 if os.path.exists(os.path.join(SP,t+'h.pal'))]
    for t in teams:
        for s,side in (('h','home'),('v','away')):
            sp=[rgb5(w) for w in struct.unpack('<16H',open(os.path.join(SP,t+s+'.pal'),'rb').read())]
            for i in range(1,16):
                for j in range(1,16):D[(i,j)]+=math.dist(sp[i],g94[t][side][j])
    s2g={};amb={}
    for i in range(1,16):
        v=32+i;tot=sum(ov[v].values()) or 1;top=[(u,n/tot) for u,n in ov[v].most_common(3)]
        col=sorted(range(1,16),key=lambda j:D[(i,j)])[:2];col=[32+j for j in col]
        rec={'overlap':[[u,round(s,2)] for u,s in top],'team_colour_closest':col,'pixels':tot}
        if top and top[0][1]>=0.40:rec.update(genesis=top[0][0],evidence='strong overlap')
        elif top and top[0][0] in col:rec.update(genesis=top[0][0],evidence='overlap corroborated by team colours')
        else:rec.update(genesis=None,evidence='ambiguous');amb[v]=rec
        s2g[v]=rec
    # inverse: Genesis -> SNES (most pixels among the SNES indices that map to it)
    g2s={}
    for v,r in s2g.items():
        g=r['genesis']
        if g is None:continue
        if g not in g2s or r['pixels']>s2g[g2s[g]]['pixels']:g2s[g]=v
    # PC pixel counts (to pick one PC index per Genesis zone)
    fr=J('frames/95pc.frames.json');pc_px=collections.Counter()
    for f in fr['frames'].values():pc_px.update(base64.b64decode(f['b64']))
    g2p={}
    for p,g in enumerate(pmap):
        if g>=0 and p in pz and (g not in g2p or pc_px[p]>pc_px[g2p[g]]):g2p[g]=p
    zm={'format':'nhl-zone-map','version':1,'produced_by':'scripts/build_palette_ports.py','about':__doc__.split('\n\n')[0],
        'snes_to_genesis':{str(k):v for k,v in s2g.items()},'genesis_to_snes':{str(k):v for k,v in sorted(g2s.items())},
        'pc_to_genesis':'palettes/pc_to_genesis_map.json','genesis_to_pc_most_pixels':{str(k):v for k,v in sorted(g2p.items())},
        'locked':{'94G':sorted(gl),'94S':sorted(sl),'95PC':sorted(pl)},'matched_frame_pairs_94S_94G':npairs,
        'ambiguous_snes':sorted(amb),'genesis_without_snes':[g for g in range(33,48) if g not in g2s],
        'snes_confirmed_roles':{
            'note':('Abdul confirmed these 94S tagger-index roles (t1676u; waist t1677u; '
                    'bottom sock is 42, t1679u; 33 skate blade, 36 pants and 34 skate / stick '
                    'tape after the sample 40 overlay on frames 194 and 54). Census overlap in '
                    'snes_to_genesis may still be listed as ambiguous; the SNES guide palette no '
                    'longer marks 33, 36, 40, 42 or 45 as colour guesses. 34 is still the locked '
                    'black (label only). 38 was already a strong map to Genesis 42 (colour C), '
                    'which is the Genesis yoke colour (PC yoke 1 and 2).'),
            '33':'skate blade',
            '34':'skate / stick tape (locked black)',
            '36':'pants',
            '37':'socks',
            '38':'inner yoke',
            '40':'top arm stripe / top waist stripe / top sock stripe / side pant front stripe',
            '41':'bottom arm stripe / bottom waist stripe',
            '42':'middle arm stripe / middle waist stripe / side pant rear stripe / bottom sock stripe',
            '45':'outer yoke'},
        # Role-based SNES stripe -> 95 PC zones (and why Genesis often has no 1:1 equivalent).
        # PC zone names: NHL9X Studio pc-jersey.js. Stacking (top -> bottom) is the approved
        # skater texture grid: arm stripes 1/2/3, waist 1/2/3, socks stripe 1 then 2
        # (sprite-textures/scripts/playerlayout/textures_v5.py). pants stripe 2 is the front
        # stripe and pants stripe 1 the rear (sprite-textures/PER_PIXEL_MAP.md). Genesis ramps
        # are the approved pc_to_genesis_backport table (direct_map.py): A=37/36/35, B=41/41/40,
        # C=42, D=44/43/45. Census snes_to_genesis / genesis_to_snes are unchanged.
        'stripe_role_map':{
            'note':('Clear 95 PC equivalents for SNES 40/42/41. Genesis top and bottom waist, '
                    'and a unique Genesis middle-stripe index, stay ambiguous: the one Genesis '
                    'waist band is ramp B (PC waist 2); PC waist 1 is jersey D and waist 3 is '
                    'pants A; colour C is already the yoke (SNES 38).'),
            '40':{
                'role':'top arm stripe / top waist stripe / top sock stripe / side pant front stripe',
                'pc':{'arm stripe 1':[153,154,155],'waist 1':[168,169,170],
                      'socks stripe 1':[184,185,186],'pants stripe 2 (front)':[178]},
                'genesis':None,
                'genesis_why':('ambiguous: arm stripe 1 and socks stripe 1 use shared ramp B (40/41), '
                               'also used for arm stripe 3 and waist 2. PC waist 1 maps to jersey ramp D '
                               '(44/43/45), not a stripe index. pants stripe 2 maps to colour C (42), '
                               'already the Genesis yoke (SNES 38).')},
            '42':{
                'role':'middle arm stripe / middle waist stripe / side pant rear stripe / bottom sock stripe',
                'pc':{'arm stripe 2':[150,151,152],'waist 2':[171,172,173],
                      'pants stripe 1 (rear)':[179],'socks stripe 2':[187,188,189]},
                'genesis':None,
                'genesis_why':('ambiguous: arm stripe 2 and socks stripe 2 map to colour C (Genesis 42), '
                               'already taken by inner yoke (SNES 38, strong overlap 0.62). The Genesis '
                               'waist band is waist 2, which uses shared ramp B (40/41) with the top and '
                               'bottom arm stripes. There is no unique Genesis middle-stripe index.')},
            '41':{
                'role':'bottom arm stripe / bottom waist stripe',
                'pc':{'arm stripe 3':[147,148,149],'waist 3':[174,175,176]},
                'genesis':41,
                'genesis_why':('Census maps SNES 41 to Genesis 41 (ramp B light). That is a clear '
                               'equivalent for shared ramp-B light trim, not a unique bottom-waist index: '
                               'PC waist 3 maps to pants ramp A (37/36/35). Socks stripe 2 belongs to SNES 42.')}}}
    json.dump(zm,open(os.path.join(PAL,'zone_map.json'),'w'),indent=1)
    pcguide={i:e['rgb'] for i,e in pz.items()}
    sguide={int(k):v for k,v in sg['colours'].items()}
    def port(name,src,tgt,colours,unm,note):
        o={'format':'nhl-palette-port','version':1,'name':name,'source':src,'target':tgt,'produced_by':'scripts/build_palette_ports.py','note':note,
           'colours':{str(k):v for k,v in sorted(colours.items())},'unmapped':unm}
        fn='port_%s_to_%s.json'%(src.lower().replace(' ','_'),tgt.lower());json.dump(o,open(os.path.join(PAL,fn),'w'),indent=1);return fn,len(colours),unm
    R=[]
    # Abdul's Genesis -> SNES ; PC guide -> SNES
    for nm,srcname,get in (("Abdul's Genesis palette",'abdulgen',lambda g:abdul.get(g)),('95 PC guide palette','pcguide',lambda g:pcguide.get(g2p.get(g)))):
        col={};unm=[]
        for v in range(33,48):
            if v in sl:col[v]=sl[v];continue
            g=s2g[v]['genesis'];c=get(g) if g else None
            if c:col[v]=c
            else:unm.append({'index':v,'why':'ambiguous SNES zone %s'%s2g[v]['overlap'] if g is None else 'no source colour for Genesis %d'%g})
        R.append(port(nm+' on 94S',srcname,'94S',col,unm,'SNES index -> Genesis zone (zone_map.json) -> source colour%s; locked SNES indices keep the game colour.'%(' via the PC index with most pixels for that Genesis zone' if srcname=='pcguide' else '')))
    # SNES guide -> Genesis
    col={};unm=[]
    for g in range(33,48):
        if g in gl:col[g]=gl[g];continue
        s=g2s.get(g)
        if s:col[g]=sguide[s]
        else:unm.append({'index':g,'why':'no SNES index maps to this Genesis zone'})
    R.append(port('94S guide palette on 94G','snesguide','94G',col,unm,'Genesis zone -> SNES index (inverse of zone_map.json) -> SNES guide colour; locked Genesis indices keep the game colour.'))
    # SNES guide -> PC (Genesis path, then role overrides for confirmed stripe zones)
    col={};unm=[]
    for p,g in enumerate(pmap):
        if p not in pz:continue
        if p in pl:col[p]=pl[p];continue
        if g<0:continue
        s=g2s.get(g)
        if s:col[p]=sguide[s]
        else:unm.append({'index':p,'why':'Genesis %d has no SNES index'%g})
    role_pc={}
    for snes,rec in zm['stripe_role_map'].items():
        if snes=='note':continue
        for idxs in rec['pc'].values():
            for p in idxs:role_pc[p]=int(snes)
    overridden=[]
    for p,snes in sorted(role_pc.items()):
        prev=col.get(p);col[p]=sguide[snes]
        unm[:]=[u for u in unm if u['index']!=p]
        if prev!=col[p]:overridden.append(p)
    note=('PC index -> Genesis zone (pc_to_genesis_map.json) -> SNES index -> SNES guide colour; '
          'locked PC indices keep the game colour. PC indices with no Genesis zone are left out. '
          'Confirmed SNES stripe roles (40/42/41) then override the matching 95 PC stripe zones '
          '(arm 1/2/3, waist 1/2/3, socks 1/2, pants stripe 2/1) from zone_map.json stripe_role_map, '
          'so waist and arm bands are not collapsed through shared Genesis ramps.')
    R.append(port('94S guide palette on 95 PC','snesguide','95PC',col,unm,note))
    print('stripe role overrides on 95 PC',overridden)
    for fn,n,u in R:print(fn,'colours',n,'unmapped',[x['index'] for x in u])
    print('locked 94G',sorted(gl),'94S',sorted(sl),'95PC',len(pl))
    for v,r in s2g.items():print(v,'->',r['genesis'],r['evidence'],r['overlap'][:2],r['team_colour_closest'])
if __name__=='__main__':main()
