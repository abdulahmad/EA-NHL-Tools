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
            '35':'sleeves / arm base: forearm and upper arm (PC 144-146, 156-158)',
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
                    'pants A; colour C is already the yoke (SNES 38). On both the player port '
                    'and the goalie map (2 Dec 2026), the arm-stripe mediums are PC 148 → SNES 41, '
                    '151 → 42 and 154 → 40. The rest of the arm stays 35. Light/dark of each '
                    'arm-stripe band stay in these family lists on the shared player port; the '
                    'goalie map sends only the mediums to 40/41/42 (153, 155-158 stay 35).'),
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
                               'PC waist 3 maps to pants ramp A (37/36/35). Socks stripe 2 belongs to SNES 42.')}},
        # 95 PC helmet is two zones only. South-facing skater frames use exactly three 191
        # pixels ("three dots") for helmet dark; every other helmet pixel is 190 (medium).
        # genesis_to_snes[45] is None (census ambiguous), so a 191 -> Genesis 45 -> SNES path
        # would drop 191 and leave the zone-view yellow. This override maps the PC helmet
        # zones to the SNES guide jersey/helmet medium (43) and dark (45) RGBs — the medium
        # and dark steps of that ramp, not a claim that SNES 45 pixels are helmet (their
        # confirmed pixel role is also outer yoke).
        'helmet_role_map':{
            'note':('95 PC helmet zones 190 (medium) and 191 (dark) take the SNES guide '
                    'jersey/helmet medium (43) and dark (45) colours when the 94S guide is '
                    'ported to PC. 190 already reaches 43 through the census (190 -> Genesis 43 '
                    '-> SNES 43). 191 needs the override because Genesis 45 has no unique SNES '
                    'index. Abdul Genesis palette and the Genesis zone-view guide already '
                    'colour 190 and 191 correctly via pc_to_genesis_map (190 -> 43, 191 -> 45).'),
            '43':{'role':'helmet medium','pc':[190],'genesis':43},
            '45':{'role':'helmet dark','pc':[191],'genesis':45,
                  'genesis_why':('Census genesis_to_snes[45] is None (ambiguous). The RGB is still '
                                 'the SNES guide dark step (45).')}},
        # Confirmed SNES 36 = pants, 37 = socks base (41 has no sock). Census leaves
        # SNES 36 ambiguous, and maps SNES 37 to Genesis 43 (jersey), so a PC-guide or
        # SNES-guide port through the census misses the pants and sock-base zones.
        'pants_role_map':{
            'note':('SNES 36 is confirmed pants. 95 PC pants base is 177 (dark) and 180 '
                    '(medium); stripes 178/179 stay on stripe_role_map. The PC -> SNES '
                    'representative is 180 (pants medium), the same colour unique_pc_to_genesis '
                    'uses for Genesis 36. When the 94S guide is ported to Genesis, 35 / 36 / 37 '
                    '(pants dark / medium / light) take brightness steps of the pants hue: SNES '
                    'guide 36 is Abdul pants dark (72,72,72) and is used for Genesis 35; 36 and 37 '
                    'take Abdul medium and light (108 and 144). Abdul Genesis 36 is the pants '
                    'colour when Abdul is ported to SNES.'),
            '36':{'role':'pants base','pc':[177,180],'pc_representative':180,'genesis':36}},
        'genesis_snesguide_shade_map':{
            'note':('Census leaves Genesis 35, 37, 40 and 45 with no SNES index, so the 94S guide '
                    'used to leave them on zone-view identity colours (sky-blue pants, orange, '
                    'white, dark blue) and the sprite looked corrupted. These are brightness '
                    'steps of confirmed part hues from the same Abdul Genesis ramps the SNES '
                    'guide uses, not new census maps. SNES 37 is socks (not pants light); SNES 45 '
                    'is outer yoke (not Genesis jersey dark). Genesis has one waist band: unique '
                    'top and bottom waist-stripe indices stay unmapped when porting onto 94S, '
                    'but Genesis 40 itself (ramp B dark, the one waist / stripe band) is a real '
                    'zone and takes SNES 40, the dark of the same grey hue as mapped 41.'),
            '35':{'role':'pants dark','colour':'snes_guide 36 / Abdul Genesis 35'},
            '36':{'role':'pants medium','colour':'Abdul Genesis 36 (medium step of the pants hue)'},
            '37':{'role':'pants light','colour':'Abdul Genesis 37 (light step of the pants hue)'},
            '40':{'role':'ramp B dark (the one waist / stripe band)','colour':'snes_guide 40 / Abdul Genesis 40'},
            '45':{'role':'jersey / helmet / socks dark','colour':'Abdul Genesis 45, (n,n,252) step 72'}},
        'socks_base_role_map':{
            'note':('SNES 37 is confirmed socks base. 95 PC sock base is 181-183 (light / '
                    'medium / dark). The PC -> SNES representative is 182 (medium). Genesis '
                    'socks share 43/44/45 with jersey and helmet, so there is no unique '
                    'Genesis sock-base index: Abdul / Genesis-guide ports keep the census '
                    '(SNES 37 -> Genesis 43).'),
            '37':{'role':'socks base','pc':[181,182,183],'pc_representative':182,'genesis':None,
                  'genesis_why':('Genesis socks share 43/44/45 with jersey and helmet.')}},
        # When the 95 PC guide is ported to 94S, confirmed SNES sock / pants roles take a
        # representative PC colour. 40 / 42 also cover arm, waist and pant stripes on SNES
        # (one SNES index, several PC zones); the requested mapping is the sock stripes.
        'pc_to_snes_role_map':{
            'note':('PC guide -> 94S was going SNES -> Genesis -> PC index with most pixels. '
                    'That sent SNES 37 (socks) to jersey medium (PC 166, most pixels of Genesis 43) '
                    'and left 33 / 36 / 40 / 42 / 45 unmapped (zone-view pale gold / grey / white / '
                    'blue / navy). 35 was getting jersey medium (PC 166) through Genesis 43, the same '
                    'colour SNES 43 already holds; Abdul then confirmed SNES 35 is PC 146 (forearm light) '
                    'on the player celebrate pair #193/#194, so 35 is a shared player-port mapping. '
                    '33 is confirmed skate blade and, on 94S goalies, is also the '
                    'large pad / torso / mask region (same team-recolourable slot; see sample 52). '
                    '45 is confirmed outer yoke. Overrides: 33 = unique_pc_to_genesis skate-blade '
                    'grey (36,36,36) because PC blade slots 8/28/31 are rink or near-black; '
                    '36 = PC pants medium 180; 37 = PC socks medium 182; 40 = PC socks stripe 1 '
                    'medium 185 (184-186); 42 = PC socks stripe 2 medium 188 (187-189); 41 = PC 160 (light yellow) '
                    '45 = PC yoke 1 (162, (0,0,255)), the lighter (0,0,n) step of the same yoke '
                    'hue already used for inner yoke 38 (PC 163, (0,0,230)), matching the SNES '
                    'guide 38-dark / 45-lighter relationship. 35 = PC upper arm medium 157 '
                    '(red; SNES 35 is the whole arm base, forearm and upper arm, not the torso sides, '
                    'see its pc_why).'),
            '33':{'role':'skate blade (and the 94S goalie pad slot)','pc':None,
                  'colour':[36,36,36],
                  'pc_why':('PC 8/28/31 map to Genesis 33 but are rink / near-black, not a useful '
                            'guide colour. unique_pc_to_genesis 33 and Abdul Genesis 33 are (36,36,36).')},
            '35':{'role':'arm base: forearm + upper arm / sleeves (one SNES zone, six PC indices)',
                  'pc':157,'reverse_pc':[144,145,146,156,157,158],
                  'pc_why':('2 Dec 2026. Abdul confirmed SNES 35 maps to PC 146 (forearm light) on 95 PC '
                            '#193 vs 94S #194. The frame census (457 linked 94S/95 PC pairs) shows SNES 35 '
                            'is the whole arm base, not the torso sides: PC 144-146 (forearm) and 156-158 '
                            '(upper arm) all land on SNES 35 (35 is 37-64% of each), and jersey 165-167 do not '
                            '(35 is 3-9%). Many PC zones, one SNES zone. Going to 94S the slot takes a red '
                            'from the upper-arm area (PC 157, upper arm medium), as Abdul suggested; PC 146 '
                            'pink looked cream next to the socks. Going to 95 PC all six arm indices take the '
                            'SNES guide 35 colour. The goalie map keeps 146 -> 35 (glove / blocker), see '
                            'goalie_pc_snes_map.json.')},
            '36':{'role':'pants','pc':180},
            '37':{'role':'socks base','pc':182},
            '40':{'role':'top sock stripe','pc':185},
            '41':{'role':'bottom arm stripe / bottom waist stripe','pc':160,
                  'pc_why':('SNES stripes are 40 (top), 42 (middle) and 41 (bottom). The PC bottom-stripe '
                            'families (arm stripe 3 147-149, waist 3 174-176) are dark red / saturated blue; '
                            'dark red (110,0,0) was almost the same lightness as navy 40 (75,75,150) and now '
                            'sits next to the red arm zone 35. 41 takes PC 160 (210,210,0), a light colour no '
                            'other 94S zone uses, so top (navy), middle (orange) and bottom (yellow) differ in '
                            'both hue and lightness.')},
            '42':{'role':'bottom sock stripe','pc':188},
            '45':{'role':'outer yoke','pc':162,
                  'pc_why':('Lighter (0,0,n) yoke step (yoke 1). Inner yoke 38 already uses yoke 2 '
                            '(163). Not PC 191: that helmet-dark slot is a unique yellow identifier '
                            'in the 95 PC guide, not a yoke colour.')}},
        # Confirmed SNES roles that have a clear Genesis index, used when a Genesis-sourced
        # palette (Abdul, 94G team, Genesis zone-view) is applied to 94S. The census left
        # these SNES indices ambiguous, so they used to fall back to 94S zone-view identity
        # colours (33 pale gold, 36 grey, 40 white, 45 navy) — the "phantom" gold/white/navy
        # on 94S goalies (index 33 is the pads). SNES 42 stays unmapped on this path:
        # Genesis colour C (42) is already inner yoke (SNES 38). Unique top/bottom waist
        # stripes have no extra Genesis index (Genesis has one waist band); 40 is still
        # filled because it is also ramp B dark, the sibling of census-mapped 41.
        'snes_from_genesis_role_map':{
            'note':('When a Genesis palette is ported onto 94S, apply these confirmed roles '
                    'even though snes_to_genesis lists the SNES index as census-ambiguous. '
                    'Used by port_abdulgen_to_94s and by buildPal for gteam / gguide. '
                    'SNES 42 has genesis null (colour C is the yoke) and stays unmapped.'),
            '33':{'role':'skate blade (and the 94S goalie pad slot)','genesis':33},
            '36':{'role':'pants','genesis':36},
            '40':{'role':'top arm / waist / sock stripe / side pant front (ramp B dark)',
                  'genesis':40,
                  'genesis_why':('Sibling of census-mapped SNES 41 -> Genesis 41 (ramp B light). '
                                 'Genesis 40 is the dark step of the same ramp, a real zone, not a '
                                 'new census map.')},
            '45':{'role':'outer yoke / jersey dark','genesis':45,
                  'genesis_why':('Confirmed outer yoke. Genesis 45 is the dark jersey / helmet / '
                                 'socks step and a real team colour. Census genesis_to_snes[45] is '
                                 'None.')}},
        # PC zones that go through Genesis 45 (no unique SNES census index) take the SNES
        # guide dark step, the same RGB helmet_role_map already uses for 191.
        'genesis_45_pc_shade_map':{
            'note':('Genesis 45 has no unique SNES census index, so PC forearm dark 144, upper '
                    'arm dark 158 and jersey dark 167 were left on zone-view (identity red / '
                    'red / periwinkle) when the 94S guide was ported to 95 PC. They take SNES '
                    'guide 45 (72,72,252), the same dark step already used for helmet dark 191. '
                    'Not a claim that those pixels are outer yoke.'),
            '45':{'role':'dark step of jersey / arm / helmet','pc':[144,158,167,191]}}}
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
        role_over=[]
        if srcname=='pcguide':
            for snes,rec in zm['pc_to_snes_role_map'].items():
                if snes=='note':continue
                v=int(snes);prev=col.get(v)
                col[v]=pcguide[rec['pc']] if rec.get('pc') is not None else rec['colour']
                unm[:]=[u for u in unm if u['index']!=v]
                if prev!=col[v]:role_over.append(v)
        elif srcname=='abdulgen':
            # Confirmed SNES roles with a Genesis index (snes_from_genesis_role_map):
            # 33 skate blade / goalie pads, 36 pants, 40 ramp B dark, 45 outer yoke.
            # 42 stays unmapped: Genesis colour C is already inner yoke (SNES 38).
            for snes,rec in zm['snes_from_genesis_role_map'].items():
                if snes=='note':continue
                g=rec.get('genesis')
                if g is None:continue
                v=int(snes);prev=col.get(v);col[v]=abdul[g]
                unm[:]=[u for u in unm if u['index']!=v]
                if prev!=col[v]:role_over.append(v)
        note=('SNES index -> Genesis zone (zone_map.json) -> source colour%s; locked SNES '
              'indices keep the game colour.'%(' via the PC index with most pixels for that Genesis zone' if srcname=='pcguide' else ''))
        if srcname=='pcguide':
            note+=(' pc_to_snes_role_map then sets SNES 33/35/36/37/40/41/42/45 to the skate-blade '
                   'guide grey, 95 PC upper arm medium (157), pants medium, socks base, socks stripe 1, a light yellow (160) for the bottom stripe, socks stripe 2 '
                   'and yoke 1 colours (confirmed SNES roles; 35 is the whole arm base).')
        elif srcname=='abdulgen':
            note+=(' snes_from_genesis_role_map then sets SNES 33/36/40/45 to Abdul Genesis '
                   '33/36/40/45 (confirmed skate blade, pants, ramp B dark, outer yoke). '
                   'SNES 42 stays unmapped: Genesis colour C is already the yoke (SNES 38).')
        R.append(port(nm+' on 94S',srcname,'94S',col,unm,note))
        print('%s role overrides on 94S'%srcname,role_over)
    # SNES guide -> Genesis
    col={};unm=[]
    for g in range(33,48):
        if g in gl:col[g]=gl[g];continue
        s=g2s.get(g)
        if s:col[g]=sguide[s]
        else:unm.append({'index':g,'why':'no SNES index maps to this Genesis zone'})
    # Brightness steps of confirmed part hues (genesis_snesguide_shade_map).
    # SNES 36 is the one pants index (= Abdul pants dark). Genesis 35/36/37 are the
    # dark/medium/light steps of that hue. 40 is ramp B dark (same hue as mapped 41).
    # 45 is jersey dark, the dark (n,n,252) step of mapped 43/44.
    shade={35:abdul[35],36:abdul[36],37:abdul[37],40:sguide[40],45:abdul[45]}
    shade_over=[]
    for g,rgb in shade.items():
        prev=col.get(g);col[g]=rgb
        unm[:]=[u for u in unm if u['index']!=g]
        if prev!=rgb:shade_over.append(g)
    print('snesguide shade overrides on 94G',shade_over)
    R.append(port('94S guide palette on 94G','snesguide','94G',col,unm,
                  'Genesis zone -> SNES index (inverse of zone_map.json) -> SNES guide colour; '
                  'locked Genesis indices keep the game colour. genesis_snesguide_shade_map then '
                  'paints the census-unmapped Genesis ramps as brightness steps of the confirmed '
                  'part hue: pants 35/36/37 (SNES 36 / Abdul dark, medium, light), ramp B dark 40 '
                  '(SNES 40, same hue as mapped 41), and jersey dark 45 (Abdul 45). Genesis socks '
                  'share 43/44/45 with jersey and helmet, so there is no unique sock-base index. '
                  'Genesis has one waist band: unique top and bottom waist-stripe indices stay '
                  'unmapped when porting onto 94S, not on these Genesis zones.'))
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
    helm_over=[]
    for snes,rec in zm['helmet_role_map'].items():
        if snes=='note':continue
        for p in rec['pc']:
            prev=col.get(p);col[p]=sguide[int(snes)]
            unm[:]=[u for u in unm if u['index']!=p]
            if prev!=col[p]:helm_over.append(p)
    pants_over=[]
    for snes,rec in zm['pants_role_map'].items():
        if snes=='note':continue
        for p in rec['pc']:
            prev=col.get(p);col[p]=sguide[int(snes)]
            unm[:]=[u for u in unm if u['index']!=p]
            if prev!=col[p]:pants_over.append(p)
    sock_over=[]
    for snes,rec in zm['socks_base_role_map'].items():
        if snes=='note':continue
        for p in rec['pc']:
            prev=col.get(p);col[p]=sguide[int(snes)]
            unm[:]=[u for u in unm if u['index']!=p]
            if prev!=col[p]:sock_over.append(p)
    g45_over=[]
    for snes,rec in zm['genesis_45_pc_shade_map'].items():
        if snes=='note':continue
        for p in rec['pc']:
            prev=col.get(p);col[p]=sguide[int(snes)]
            unm[:]=[u for u in unm if u['index']!=p]
            if prev!=col[p]:g45_over.append(p)
    shared_over=[]
    for snes,rec in zm['pc_to_snes_role_map'].items():
        if snes=='note':continue
        for p in rec.get('reverse_pc') or []:
            prev=col.get(p);col[p]=sguide[int(snes)]
            unm[:]=[u for u in unm if u['index']!=p]
            if prev!=col[p]:shared_over.append(p)
    note=('PC index -> Genesis zone (pc_to_genesis_map.json) -> SNES index -> SNES guide colour; '
          'locked PC indices keep the game colour. PC indices with no Genesis zone are left out. '
          'Confirmed SNES stripe roles (40/42/41) then override the matching 95 PC stripe zones '
          '(arm 1/2/3, waist 1/2/3, socks 1/2, pants stripe 2/1) from zone_map.json stripe_role_map, '
          'so waist and arm bands are not collapsed through shared Genesis ramps. '
          'helmet_role_map then maps PC 190 / 191 to SNES guide 43 (helmet medium) and 45 '
          '(helmet dark), because Genesis 45 has no unique SNES census index. '
          'pants_role_map maps PC 177 / 180 to SNES 36 (pants). socks_base_role_map maps '
          'PC 181-183 to SNES 37 (socks base). genesis_45_pc_shade_map maps PC 144 / 158 / 167 '
          '(and 191) to SNES guide 45, the dark step of that hue, so forearm / upper-arm / '
          'jersey dark are not left on zone-view. pc_to_snes_role_map reverse_pc lists '
          'then map those PC indices to the SNES guide colour (PC 144/145/146 and 156/157/158 take SNES 35, the arm base).')
    R.append(port('94S guide palette on 95 PC','snesguide','95PC',col,unm,note))
    print('stripe role overrides on 95 PC',overridden)
    print('helmet role overrides on 95 PC',helm_over)
    print('pants role overrides on 95 PC',pants_over)
    print('socks base role overrides on 95 PC',sock_over)
    print('genesis-45 PC shade overrides on 95 PC',g45_over)
    print('shared pc_to_snes reverse overrides on 95 PC',shared_over)
    for fn,n,u in R:print(fn,'colours',n,'unmapped',[x['index'] for x in u])
    print('locked 94G',sorted(gl),'94S',sorted(sl),'95PC',len(pl))
    for v,r in s2g.items():print(v,'->',r['genesis'],r['evidence'],r['overlap'][:2],r['team_colour_closest'])
if __name__=='__main__':main()
