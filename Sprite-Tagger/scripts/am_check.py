"""Headless check of the 95 PC exclusive subset and the Animation Map view + samples
29_95pc_exclusives.png, 30_anim_map_linked.png, 31_anim_map_spf.png, 38_anim_map_loose_frames.png, 41_anim_map_team_palette.png, 42_anim_map_object_palettes.png, 43_anim_map_dropdown_preview.png, 44_anim_map_preview_progress.png, 45_unsaved_prompt.png, 46_95pc_shadow_helmet.png (1000 px wide), 47_95pc_eyes_frame64.png (1000 px wide), 48_anim_map_95pc_source.png, 49_anim_map_94s_source.png, 50_snesguide_on_genesis.png (1000 px wide), 51_snes_goalie_before_after.png (1000 px wide), 52_snes_goalie_index_overlay.png (1000 px wide), 53_grid_94s_546_gready.png, 54_grid_94s_534_goalie.png, 55_grid_95pc_418_gready.png, 56_anim_name_conflicts.png, 57_anim_name_reasons.png, 58_anim_name_rename_scope.png, 59_goalie_port_before_after.png, 60_grid_95pc_406_gready_N.png, 61_grid_94s_534_gready_N.png, 62_grid_95pc_369_anthem.png, 63_legend_95pc_369_anthem.png, 64_goalie_map_add_before_after.png, 65_grid_95pc_193_celebrate.png, 66_legend_95pc_193_celebrate.png, 67_grid_94s_194_celebrate.png, 68_legend_94s_194_celebrate.png, 69_146_to_35_before_after.png, 70_arm_zone_35_stripes_before_after.png, 71_goalie_mask_lighter_before_after.png, 72_goalie_arm_35_before_after.png, 73_goalie_stripes_yoke.png, 74_snes_38_45_socks.png, 75_guide_palettes_players.png, 76_guide_palettes_goalies.png, 77_94s_194_gpcguide_grid.png, 78_95pc_193_gpcguide_grid.png, 79_arm_stripe_mediums_before_after.png (1000 px wide).
Needs serve.py on 127.0.0.1:8765 and playwright. Save requests are intercepted, so nothing on disk changes."""
import os,glob,json
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.path.join(ROOT,'samples')
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def captioned(path,title,sub):
    im=Image.open(path).convert('RGB');W,H=im.size;band=88
    out=Image.new('RGB',(W,H+band),(16,18,24));dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype(FONT,22);f2=ImageFont.truetype(FONT,15)
    dr.text((16,8),title,font=f1,fill=(255,230,80))
    dr.text((16,42),sub,font=f2,fill=(80,220,255))
    out.paste(im,(0,band));out.save(path)
    ok(out.size[0]<=1000,'%s is at most 1000 px wide %s'%(os.path.basename(path),out.size))
EXCL=json.load(open(os.path.join(ROOT,'data','95pc.exclusives.json')))
# 95 PC shadow + confirmed-role ports (file-level, before the browser)
SHADOW=[64,160,224]
HELM_M,HELM_D=[108,108,252],[72,72,252]
OBJ=json.load(open(os.path.join(ROOT,'palettes','object_palettes.json')))
ok(OBJ['games']['95PC']['colours']['82']==SHADOW and OBJ['games']['95PC']['colours']['88']==SHADOW and OBJ['games']['95PC']['colours']['99']==SHADOW,
   'object_palettes 95 PC 82 and 88 display slot 99 %s'%OBJ['games']['95PC']['colours']['82'])
PCZ={e['index']:e['rgb'] for e in json.load(open(os.path.join(ROOT,'zones','pc95.json')))['entries']}
SGUIDE=json.load(open(os.path.join(ROOT,'palettes','snes94_guide.json')))['colours']
ABDUL=json.load(open(os.path.join(ROOT,'palettes','abdul_genesis_fight_psd.json')))['colours']
p2s=json.load(open(os.path.join(ROOT,'palettes','port_pcguide_to_94s.json')))['colours']
ok(p2s['36']==PCZ[180] and p2s['37']==PCZ[182] and p2s['40']==PCZ[185] and p2s['42']==PCZ[188]
   and p2s['35']==PCZ[157] and p2s['41']==PCZ[160],
   'PC guide -> 94S pants/socks/stripes, 35=upper arm red 157, 41=light 160: 35=%s 36=%s 37=%s 40=%s 41=%s 42=%s'%(p2s['35'],p2s['36'],p2s['37'],p2s['40'],p2s['41'],p2s['42']))
ok(len({tuple(p2s[str(i)]) for i in (35,36,37,38,40,41,42,43,44,45)})==10 and len({tuple(p2s[k]) for k in ('40','41','42')})==3,
   '94S PC guide: the three stripe zones 40/41/42 and the other team zones all have unique colours')
a2s=json.load(open(os.path.join(ROOT,'palettes','port_abdulgen_to_94s.json')))['colours']
ok(a2s['36']==ABDUL['36'] and a2s['37']==ABDUL['43'],'Abdul -> 94S pants 36=%s socks 37=%s'%(a2s['36'],a2s['37']))
s2g=json.load(open(os.path.join(ROOT,'palettes','port_snesguide_to_94g.json')))['colours']
ok(s2g['35']==SGUIDE['36'] and s2g['36']==ABDUL['36'] and s2g['37']==ABDUL['37'] and s2g['40']==SGUIDE['40'] and s2g['45']==ABDUL['45'],
   '94S guide -> 94G pants/stripe/jersey shades 35=%s 36=%s 37=%s 40=%s 45=%s'%(s2g['35'],s2g['36'],s2g['37'],s2g['40'],s2g['45']))
GZ={e['index']:e['rgb'] for e in json.load(open(os.path.join(ROOT,'zones','genesis94.json')))['entries']}
ok(sorted(int(k) for k in s2g)==list(range(33,48)),
   'every Genesis player zone 33-47 resolves in the 94S guide port %s'%sorted(int(k) for k in s2g))
for i in (35,37,40,45):
    ok(s2g[str(i)]!=GZ[i],'Genesis %d in the 94S guide port is not the zone-view leftover %s'%(i,s2g[str(i)]))
s2p=json.load(open(os.path.join(ROOT,'palettes','port_snesguide_to_95pc.json')))['colours']
ok(s2p['190']==HELM_M and s2p['191']==HELM_D and s2p['177']==SGUIDE['36'] and s2p['180']==SGUIDE['36'] and s2p['181']==SGUIDE['37'] and s2p['182']==SGUIDE['37'] and s2p['183']==SGUIDE['37']
   and s2p['146']==SGUIDE['35'],
   '94S guide -> 95 PC helmet/pants/socks and 146←35: 146=%s 190=%s 177=%s 181=%s'%(s2p['146'],s2p['190'],s2p['177'],s2p['181']))
LS=json.load(open(os.path.join(ROOT,'palettes','locked_stock.json')))['games']
ok(p2s['33']==[36,36,36] and p2s['45']==PCZ[162] and '33' in p2s and '45' in p2s,
   'PC guide -> 94S skate-blade/pads 33=%s outer yoke 45=%s'%(p2s['33'],p2s['45']))
ok(sorted(int(k) for k in p2s)==list(range(33,48)),
   'every 94S player zone 33-47 resolves in the 95 PC guide port %s'%sorted(int(k) for k in p2s))
SZ={e['index']:e['rgb'] for e in json.load(open(os.path.join(ROOT,'zones','snes94.json')))['entries']}
for i in (33,45):
    ok(p2s[str(i)]!=SZ[i],'94S %d in the 95 PC guide port is not the zone-view leftover %s'%(i,p2s[str(i)]))
ok(a2s['33']==ABDUL['33'] and a2s['40']==ABDUL['40'] and a2s['45']==ABDUL['45'] and '42' not in a2s,
   'Abdul -> 94S 33=%s 40=%s 45=%s, 42 stays unmapped'% (a2s['33'],a2s['40'],a2s['45']))
a2s_unm=json.load(open(os.path.join(ROOT,'palettes','port_abdulgen_to_94s.json')))['unmapped']
ok([u['index'] for u in a2s_unm]==[42],'Abdul -> 94S justified unmapped is only 42 %s'%a2s_unm)
ok(s2p['167']==SGUIDE['45'] and s2p['191']==HELM_D,
   '94S guide -> 95 PC Genesis-45 shades 167=%s 191=%s'%(s2p['167'],s2p['191']))
ok(all(s2p[str(i)]==SGUIDE['35'] for i in (144,145,146,156,157,158)),
   '94S guide -> 95 PC: forearm 144-146 and upper arm 156-158 are all SNES 35 (arm base, many PC zones to one SNES zone)')
s2p_unm=json.load(open(os.path.join(ROOT,'palettes','port_snesguide_to_95pc.json')))['unmapped']
ok(s2p_unm==[],'94S guide -> 95 PC has no unmapped jersey zones %s'%s2p_unm)
# Every used player/goalie team zone resolves in every applicable mode.
import base64, collections
ZMAP=json.load(open(os.path.join(ROOT,'palettes','zone_map.json')))
ROLE={int(k):v['genesis'] for k,v in ZMAP['snes_from_genesis_role_map'].items() if k!='note'}
S2GEN={int(k):v.get('genesis') for k,v in ZMAP['snes_to_genesis'].items()}
def used_indices(game, frame_rel, idlist, trans):
    fr=json.load(open(os.path.join(ROOT,frame_rel)))['frames']
    c=collections.Counter()
    for i in idlist:
        rec=fr.get(str(i))
        if not rec: continue
        c.update(x for x in base64.b64decode(rec['b64']) if x!=trans)
    return c
def class_ids(tag_rel):
    t=json.load(open(os.path.join(ROOT,tag_rel)))
    out={'player':[],'goalie':[]}
    for k,e in t['frames'].items():
        cls=((e or {}).get('class') or {}).get('value')
        if cls in out: out[cls].append(int(k))
    return out
# 94S/93G full anim frames; classes from 94G where shared, SPF ranges for 94S goalies
ids94=class_ids('data/94g.tags.json')
ids95=class_ids('data/95pc.tags.json')
an94s=json.load(open(os.path.join(ROOT,'data','anims_94s.json')))
s94_g,s94_p=set(),set()
obj_names={'SPFarrow','SPFpad','SPFreplay','SPFpuck','SPFSiren','SPFsmallfont','SPFzamboni','SPFunused',
           'SPFboardfront','SPFboardright','SPFboardback','SPFboardleft','SPFbench','SPFbenchcheck',
           'SPFbigfont','SPFhat','SPFhatshadow','SPFfaceoff','SPFgoal','SPFgwall'}
for s in an94s['spf']:
    r=set(range(s['start'],s['end']+1))
    if s['name'] in obj_names: continue
    if s['name'].startswith('SPFg') or s['name']=='SPFGoalie': s94_g |= r
    else: s94_p |= r
u94g_p=used_indices('94G','frames/94g.frames.json',ids94['player'],0)
u94g_g=used_indices('94G','frames/94g.frames.json',ids94['goalie'],0)
u95_p=used_indices('95PC','frames/95pc.frames.json',ids95['player'],255)
u95_g=used_indices('95PC','frames/95pc.frames.json',ids95['goalie'],255)
u94s_p=used_indices('94S','frames/94s.anim.frames.json',sorted(s94_p),0)
u94s_g=used_indices('94S','frames/94s.anim.frames.json',sorted(s94_g),0)
# 93G: anim frames that exist, class from 94G
fr93=set(json.load(open(os.path.join(ROOT,'frames/93g.anim.frames.json')))['frames'])
u93_p=used_indices('93G','frames/93g.anim.frames.json',[i for i in ids94['player'] if str(i) in fr93],0)
u93_g=used_indices('93G','frames/93g.anim.frames.json',[i for i in ids94['goalie'] if str(i) in fr93],0)
# resolution sets (team / guide indices only)
def s94_genesis_resolved():
    r=set()
    for k,g in S2GEN.items():
        if g is not None: r.add(k)
    for k,g in ROLE.items():
        if g is not None: r.add(k)
    for k in LS['94S']['colours']: r.add(int(k))
    return r
S94_GEN=s94_genesis_resolved()
ok(42 not in S94_GEN and 33 in S94_GEN and 36 in S94_GEN and 40 in S94_GEN and 45 in S94_GEN,
   '94S Genesis-sourced resolution includes 33/36/40/45 and leaves 42 unmapped')
# applicable: mode -> (game -> resolved set or None meaning "all listed indices must be in this set")
miss=[]
for cls,used in (('94G player',u94g_p),('94G goalie',u94g_g),('93G player',u93_p),('93G goalie',u93_g)):
    for i in used:
        if 33<=i<=47 and str(i) not in s2g:
            miss.append((cls,'snesguide',i))
for cls,used in (('94S player',u94s_p),('94S goalie',u94s_g)):
    for i in used:
        if 33<=i<=47 and str(i) not in p2s:
            miss.append((cls,'gpcguide',i))
        if 33<=i<=47 and i!=42 and str(i) not in a2s:
            miss.append((cls,'abdulgen',i))
        if 33<=i<=47 and i not in S94_GEN and i!=42:
            miss.append((cls,'gteam/gguide',i))
for cls,used in (('95PC player',u95_p),('95PC goalie',u95_g)):
    for i in used:
        if 144<=i<=191 and str(i) not in s2p:
            miss.append((cls,'snesguide',i))
ok(not miss,'every used player and goalie team zone resolves in every applicable mode %s'%miss[:8])
shot46=os.path.join(OUT,'46_95pc_shadow_helmet.png')
im46=Image.open(shot46)
ok(im46.size[0]<=1000,'sample 46 is at most 1000 px wide %s'% (im46.size,))
shot47=os.path.join(OUT,'47_95pc_eyes_frame64.png')
im47=Image.open(shot47)
ok(im47.size[0]<=1000,'sample 47 is at most 1000 px wide %s'% (im47.size,))
shot50=os.path.join(OUT,'50_snesguide_on_genesis.png')
im50=Image.open(shot50)
ok(im50.size[0]<=1000,'sample 50 is at most 1000 px wide %s'% (im50.size,))
shot51=os.path.join(OUT,'51_snes_goalie_before_after.png')
im51=Image.open(shot51)
ok(im51.size[0]<=1000,'sample 51 is at most 1000 px wide %s'% (im51.size,))
shot52=os.path.join(OUT,'52_snes_goalie_index_overlay.png')
im52=Image.open(shot52)
ok(im52.size[0]<=1000,'sample 52 is at most 1000 px wide %s'% (im52.size,))
for num,fn in ((53,'53_grid_94s_546_gready.png'),(54,'54_grid_94s_534_goalie.png'),(55,'55_grid_95pc_418_gready.png'),(56,'56_anim_name_conflicts.png'),(57,'57_anim_name_reasons.png'),(58,'58_anim_name_rename_scope.png'),(59,'59_goalie_port_before_after.png'),(60,'60_grid_95pc_406_gready_N.png'),(61,'61_grid_94s_534_gready_N.png'),(62,'62_grid_95pc_369_anthem.png'),(63,'63_legend_95pc_369_anthem.png'),(64,'64_goalie_map_add_before_after.png'),(65,'65_grid_95pc_193_celebrate.png'),(66,'66_legend_95pc_193_celebrate.png'),(67,'67_grid_94s_194_celebrate.png'),(68,'68_legend_94s_194_celebrate.png'),(69,'69_146_to_35_before_after.png'),(70,'70_arm_zone_35_stripes_before_after.png'),(71,'71_goalie_mask_lighter_before_after.png'),(72,'72_goalie_arm_35_before_after.png'),(73,'73_goalie_stripes_yoke.png'),(74,'74_snes_38_45_socks.png'),(75,'75_guide_palettes_players.png'),(76,'76_guide_palettes_goalies.png'),(77,'77_94s_194_gpcguide_grid.png'),(78,'78_95pc_193_gpcguide_grid.png'),(79,'79_arm_stripe_mediums_before_after.png')):
    im=Image.open(os.path.join(OUT,fn))
    ok(im.size[0]<=1000,'sample %d is at most 1000 px wide %s'%(num,im.size))
LS=json.load(open(os.path.join(ROOT,'palettes','locked_stock.json')))['games']
EYE=[96,56,28]
ok(LS['95PC']['colours']['140']==EYE,'locked_stock 95 PC eyes 140 is Studio brown %s'%LS['95PC']['colours']['140'])
ok(LS['94G']['colours']['34']==[0,0,0] and LS['93G']['colours']['33']==LS['94G']['colours']['33'] and LS['94S']['colours']['34']==[0,0,0],
   'locked_stock 93G/94G/94S share the expected blade/black stock colours')
GM=json.load(open(os.path.join(ROOT,'palettes','goalie_pc_snes_map.json')))
import subprocess,sys
_AM=json.load(open(os.path.join(ROOT,'data','anim_map.json')))['links']
ok(len(_AM)==2007 and sum(1 for l in _AM if l['state']=='approved')==151,
   'anim_map.json still has 2007 links, 151 approved (GEO-43 rename moved ids only)')
_rc=subprocess.run([sys.executable,os.path.join(ROOT,'scripts','anim_name_conflicts.py'),'--check'],capture_output=True,text=True)
ok(_rc.returncode==0 and _rc.stdout.startswith('0 conflicts'),'approved SPA links: 0 name conflicts (%s)'%_rc.stdout.strip().splitlines()[0])
ok(GM['pc_to_snes']['146']==35 and all(GM['pc_to_snes'][str(i)]==35 for i in (153,155,156,157,158))
   and GM['pc_to_snes']['154']==40 and GM['pc_to_snes']['148']==41
   and GM['pc_to_snes']['145']==42 and GM['pc_to_snes']['151']==42 and GM['pc_to_snes']['152']==34
   and GM['pc_to_snes']['164']==33 and not GM.get('tentative') and not GM.get('held')
   and GM['snes_primary']['42']=='145' and GM['snes_primary']['35']=='157' and GM['snes_primary']['40']=='185'
   and '41' not in GM['snes_primary']
   and GM['pc_to_snes']['161']==45 and GM['snes_primary']['45']=='161',
   'goalie map: 148→41, 151→42, 154→40; 153 and 155-158 stay 35; 157/185/145 supply 35/40/42; 152 stays 34 %s'%GM['pc_to_snes'])
ok(sorted(GM['parts']['glove']['indices'])==[144,145,146,147,148,149,150,151,152]
   and not GM['parts']['glove'].get('uncertain') and GM['parts']['glove']['status']=='confirmed',
   'goalie glove set is 144-152, uncertainty cleared %s'%GM['parts']['glove'])
ok(sorted(GM['parts']['arm']['indices'])==[153,154,155,156,157,158] and GM['parts']['arm']['status']=='confirmed',
   'goalie arm set is 153-158 %s'%GM['parts']['arm']['indices'])
ok(p2s['33']==[36,36,36] and p2s['42']==[211,105,47],
   'shared 95 PC guide → 94S port is unchanged for players: 33=%s 42=%s'%(p2s['33'],p2s['42']))
ok(s2p['164']!=[36,36,36] and s2p['148']==SGUIDE['41'] and s2p['151']==SGUIDE['42'] and s2p['154']==SGUIDE['40']
   and s2p['147']==SGUIDE['41'] and s2p['153']==SGUIDE['40'] and s2p['157']==SGUIDE['35'],
   'shared 94S guide → 95 PC port: 148/151/154 are 41/42/40, rest of arm 35, light/dark stripe families unchanged 148=%s 151=%s 154=%s'%(s2p.get('148'),s2p.get('151'),s2p.get('154')))
ok(LS['94S']['colours']['34']==[0,0,0],'locked SNES 34 is still black')
ok(164 in GM['parts']['pads']['indices'] and 189 in GM['parts']['mask']['indices']
   and 147 in GM['parts']['blocker']['indices'] and 151 in GM['parts']['glove']['indices']
   and 157 in GM['parts']['arm']['indices'],
   '95 PC goalie part labels record pads, mask, blocker, glove and arm')


with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    puts=[]
    REAL=json.load(open(os.path.join(ROOT,'data','anim_map.json')));EMPTY=dict(REAL,links=[]);MODE={'empty':True}
    # most checks start from an empty map; the guesses block below loads the real file (with auto guesses)
    pg.route('**/data/anim_map.json*',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(EMPTY if MODE['empty'] else REAL)))
    pg.route('**/save/data/**',lambda r:(puts.append((r.request.url.split('/save/data/')[1],r.request.post_data)),r.fulfill(status=200,body='{}',content_type='application/json')))
    # ---------- 1. 95 PC = exclusives only ----------
    pg.goto(U+'?game=95PC');pg.wait_for_selector('.cell',timeout=30000)
    ok(EXCL['stats']['exclusive']==len(EXCL['frames'])==399,'exclusives file lists %d frames (criterion: %s)'%(len(EXCL['frames']),EXCL['criterion']))
    st=pg.evaluate("()=>({n:Object.keys(S.tags.frames).length,set:setFrames().length,frames:Object.keys(S.frames).length,orderOk:S.order.every(f=>S.only.has(String(f)))})")
    ok(st['n']==1134 and st['set']==399 and st['orderOk'],'95 PC set shows only the 399 exclusives; the tag file still has all %d frames'%st['n'])
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')})}")
    ok(pg.evaluate('()=>S.order.length')==399,'with every class shown (class layer), the sheet has exactly 399 frames')
    ok(pg.evaluate("()=>S.order.includes(816)&&!S.order.includes(0)&&!S.order.includes(1)"),'PC 816 (new referee art) is shown; PC 0 and 1 (same pose as 94G 1 and 2) are hidden')
    ok('399 with no 94G equivalent' in pg.inner_text('#status'),'status line explains the subset')
    ok(pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags"),'95 PC tag data unchanged')
    pg.screenshot(path=os.path.join(OUT,'29_95pc_exclusives.png'))
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=c.value==='player');$('#layer').value='direction';$('#layer').onchange({target:$('#layer')})}")
    # ---------- 2. Animation Map loads four games ----------
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.click('#ambtn');pg.wait_for_function('()=>AM.loaded',timeout=60000);pg.wait_for_timeout(200)
    info=pg.evaluate("""()=>({games:Object.keys(AM.G),n93:Object.keys(AM.G['93G'].frames).length,n94s:Object.keys(AM.G['94S'].frames).length,
      pcNamed:AM.G['95PC'].spf.filter(s=>s.named).length,pcRange:AM.G['95PC'].spf.filter(s=>!s.named).length,
      g94nospa:AM.G['94G'].spf.filter(s=>s.nospa).map(s=>s.id),src:AM.src.id,open:!$('#amview').hidden,sheet:getComputedStyle($('#work')).display})""")
    ok(sorted(info['games'])==['93G','94G','94S','95PC'] and info['open'] and info['sheet']=='none','Animation Map opens with 93G, 94G, 94S and 95 PC; the sheet is hidden')
    ok(info['n93']==649 and info['n94s']==976,'93G (exclusives + animation data: all %d frames) and 94S (%d) preview in full'%(info['n93'],info['n94s']))
    ok(info['pcNamed']==47,'95 PC has the 47 named SPF groups from NHL9XStudio data/frames95pc.asm (%d frame ranges left)'%info['pcRange'])
    pcs=pg.evaluate("()=>{const G=AM.G['95PC'];const s=G.spfById['SPFskatewp'],t=G.spfById['SPFskate'],r=G.spfById['SPFref95'];return [s.start,s.end,t.start,t.end,r.start,r.end,G.anims.filter(a=>a.alias).length,amLabel('95PC|spa|PCSPA@1490')]}")
    ok(pcs[:6]==[0,39,40,79,1128,1133],'95 PC SPF ranges match Studio (SPFskatewp 0-39, SPFskate 40-79, SPFref95 1128-1133)')
    ok(pcs[6]==119 and pcs[7]=='95 PC SPAskate','all 119 95 PC SPAs carry their Studio names (PCSPA@1490 = SPAskate; frame lists agree)')
    # 95 PC as source at SPF level; picker at the top of the 95 PC column
    pg.evaluate("()=>{AM.level='spf';AM.src={game:'94G',id:'94G|spf|SPFskatewp'};amRender()}")
    col=pg.evaluate("""()=>{const c=document.querySelector('#amcols .amcol[data-game="95PC"]');const kids=[...c.children].map(e=>e.className||e.tagName);
      const s=c.querySelector('.ampick');return {first:kids[1],groups:[...s.querySelectorAll('optgroup')].map(o=>o.label+':'+o.children.length),
      cand:[...c.querySelectorAll('.amcard')].map(e=>e.dataset.key)}}""")
    ok(col['first']=='amother' and col['groups'][0]=='Named SPF groups:47','the 95 PC column opens with an Other 95 PC picker listing the 47 named groups %s'%col['groups'])
    ok('95PC|spf|SPFskatewp' in col['cand'],'94G SPFskatewp gets 95 PC SPFskatewp as a named candidate %s'%col['cand'][:4])
    pg.select_option('#amgame','95PC');pg.wait_for_timeout(100)
    side=pg.evaluate("()=>({src:AM.src.id,rows:$$('#amlist .amrow .amname').slice(0,3).map(e=>e.textContent)})")
    ok(side['rows'][:2]==['SPFskatewp','SPFskate'] and side['src'].startswith('95PC|spf|'),'95 PC is a source game at SPF level with its named groups %s'%side['rows'])
    pg.evaluate("()=>{AM.src={game:'95PC',id:'95PC|spf|SPFskatewp'};amRender()}");pg.mouse.move(5,750);pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT,'32_anim_map_95pc_spf.png'))
    pg.evaluate("()=>{AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};$('#amgame').value='94G';amRender()}")
    ok('#838-845' in info['g94nospa'],'94G frames 838-845 (in no SPA, no SPF) form a frame-range group marked no SPA %s'%info['g94nospa'])
    ok(info['src']=='94G|spa|SPAskate','default source is 94G SPAskate')
    ncols=pg.evaluate("()=>$$('#amcols .amcol').map(c=>c.dataset.game)")
    ok(ncols==['93G','94S','95PC'],'three target columns for the other games %s'%ncols)
    # ---------- 2b. Animation Map source follows the Game menu ----------
    ok(pg.evaluate("()=>amSheetGame('95PC')==='95PC'&&amSheetGame('95 PC exclusives (no 94G equivalent; frames from 0)')==='95PC'&&amSheetGame('94S exclusives (not in 94G; frames from 1)')==='94S'&&amSheetGame('93G exclusives (not in 94G; frames from 1)')==='93G'&&amSheetGame('94G')==='94G'"),
       'filtered Game-menu labels map to their base game')
    pg.evaluate("()=>{const s=$('#game');s.value='95PC';s.dispatchEvent(new Event('change',{bubbles:true}))}")
    pg.wait_for_function("()=>S.game==='95PC'&&AM.open&&AM.src.game==='95PC'",timeout=30000)
    from95=pg.evaluate("""()=>({game:$('#game').value,srcGame:AM.src.game,src:AM.src.id,amgame:$('#amgame').value,
      head:$('#amsrchead, .amsrchead')?($('.amsrchead')||{textContent:''}).textContent:'',
      cols:$$('#amcols .amcol').map(c=>c.dataset.game),
      rows:$$('#amlist .amrow .amname').slice(0,3).map(e=>e.textContent)})""")
    ok(from95['game']=='95PC' and from95['srcGame']=='95PC' and from95['amgame']=='95PC' and from95['src']=='95PC|spa|PCSPA@1490',
       'GAME 95 PC exclusives puts 95 PC on the left (default SPAskate) %s'%from95)
    ok(from95['head'].startswith('95 PC') and 'SPA' in from95['head'],
       'source header is 95 PC SPA list %s'%from95['head'])
    ok(from95['cols']==['94G','93G','94S'] and '94G' in from95['cols'],
       'when 95 PC is the source, 94G is a comparison column %s'%from95['cols'])
    # SOURCE dropdown still works on its own; Game stays 95 PC
    pg.select_option('#amgame','94G');pg.wait_for_timeout(150)
    ind=pg.evaluate("()=>({game:$('#game').value,srcGame:AM.src.game,src:AM.src.id,cols:$$('#amcols .amcol').map(c=>c.dataset.game)})")
    ok(ind['game']=='95PC' and ind['srcGame']=='94G' and ind['src'] and ind['src'].startswith('94G|') and '95PC' in ind['cols'] and '94G' not in ind['cols'],
       'Source dropdown can switch the left list without changing Game %s'%ind)
    # closing and reopening follows Game again (still 95 PC)
    pg.click('#ambtn');pg.wait_for_timeout(80)
    ok(pg.evaluate('()=>!AM.open') and pg.is_visible('#sheet'),'Back to sheet while Game is 95 PC')
    pg.click('#ambtn');pg.wait_for_function('()=>AM.open&&AM.loaded&&AM.src.game==="95PC"',timeout=60000)
    ok(pg.evaluate("()=>AM.src.game==='95PC'&&AM.src.id==='95PC|spa|PCSPA@1490'&&$$('#amcols .amcol').map(c=>c.dataset.game).indexOf('94G')>=0"),
       'reopening the map with Game still 95 PC puts 95 PC on the left again')
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(300)
    shot48=os.path.join(OUT,'48_anim_map_95pc_source.png')
    pg.screenshot(path=shot48)
    captioned(shot48,'Animation Map  ·  GAME = 95 PC exclusives','Source is 95 PC on the left. Comparison columns: 94G, 93G, 94S. Existing links still apply.')
    # change Game to 94S while the map is open
    pg.evaluate("()=>{const s=$('#game');s.value='94S';s.dispatchEvent(new Event('change',{bubbles:true}))}")
    pg.wait_for_function("()=>S.game==='94S'&&AM.open&&AM.src.game==='94S'",timeout=30000)
    froms=pg.evaluate("""()=>({game:$('#game').value,srcGame:AM.src.game,src:AM.src.id,
      head:($('.amsrchead')||{textContent:''}).textContent,
      cols:$$('#amcols .amcol').map(c=>c.dataset.game)})""")
    ok(froms['game']=='94S' and froms['srcGame']=='94S' and froms['src']=='94S|spa|SPAskate' and froms['head'].startswith('94S'),
       'changing Game to 94S while the map is open puts 94S on the left %s'%froms)
    ok(froms['cols']==['94G','93G','95PC'] and '94G' in froms['cols'],
       'when 94S is the source, 94G is a comparison column %s'%froms['cols'])
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(300)
    shot49=os.path.join(OUT,'49_anim_map_94s_source.png')
    pg.screenshot(path=shot49)
    captioned(shot49,'Animation Map  ·  GAME = 94S exclusives','Source is 94S on the left. Comparison columns: 94G, 93G, 95 PC.')
    # 93G too (same rule)
    pg.evaluate("()=>{const s=$('#game');s.value='93G';s.dispatchEvent(new Event('change',{bubbles:true}))}")
    pg.wait_for_function("()=>S.game==='93G'&&AM.open&&AM.src.game==='93G'",timeout=30000)
    from93=pg.evaluate("()=>({src:AM.src.id,cols:$$('#amcols .amcol').map(c=>c.dataset.game)})")
    ok(from93['src']=='93G|spa|SPAskate' and from93['cols']==['94G','94S','95PC'],
       'GAME 93G puts 93G on the left and 94G among the columns %s'%from93)
    # back to 94G so the transitivity block keeps its page state
    pg.evaluate("()=>{const s=$('#game');s.value='94G';s.dispatchEvent(new Event('change',{bubbles:true}))}")
    pg.wait_for_function("()=>S.game==='94G'&&AM.open&&AM.src.game==='94G'",timeout=30000)
    pg.evaluate("()=>{AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};$('#amgame').value='94G';amRender()}")
    # ---------- 3. transitivity ----------
    pc=pg.evaluate("""()=>{const s='94G|spa|SPAskate';const c=amCandidates(s,'95PC').cand;return c.length?c[0].key:null}""")
    ok(pc is not None,'census ranks a 95 PC candidate for 94G SPAskate: %s'%pc)
    pg.evaluate("()=>{AM.src={game:'93G',id:'93G|spa|SPAskate'};amRender()}")
    pg.click('#amcols .amcol[data-game="94G"] .amcard[data-key="94G|spa|SPAskate"] .amlink')
    pg.evaluate("()=>{AM.src={game:'94G',id:'94G|spa|SPAskate'};amRender()}")
    pg.click('#amcols .amcol[data-game="95PC"] .amcard[data-key="%s"] .amlink'%pc)
    tr=pg.evaluate("(pc)=>{const s=amStatus('93G|spa|SPAskate',pc);return {st:s.st,chain:s.chain,size:AM.cls.members.get(AM.cls.root.get(pc)).length}}",pc)
    ok(tr['st']=='inferred' and tr['chain']==['93G|spa|SPAskate','94G|spa|SPAskate',pc] and tr['size']==3,'93G-94G plus 94G-95PC makes 93G and 95 PC inferred, chain %s'%tr['chain'])
    pg.evaluate("()=>{AM.src={game:'93G',id:'93G|spa|SPAskate'};amRender()}")
    card=pg.evaluate("(pc)=>{const c=document.querySelector('#amcols .amcol[data-game=\"95PC\"] .amcard[data-key=\"'+pc+'\"]');return c?{cls:c.className,txt:c.innerText}:null}",pc)
    ok(card and 'am-c-inferred' in card['cls'] and 'via 94G SPAskate' in card['txt'],'the 95 PC column for 93G SPAskate shows the card as inferred, via 94G SPAskate')
    lk=pg.inner_text('#amlinks')
    ok('inferred' in lk and '93G SPAskate' in lk,'the class list shows the inferred pair')
    # same links from 95 PC's point of view (Game stays 94G; only the map source changes)
    pg.evaluate("(pc)=>{AM.src={game:'95PC',id:pc};amRender()}",pc)
    frompc=pg.evaluate("""(pc)=>{
      const col=g=>[...document.querySelectorAll('#amcols .amcol[data-game="'+g+'"] .amcard')].map(c=>({key:c.dataset.key,cls:c.className,txt:c.innerText}));
      return {src:AM.src.id,game:$('#game').value,cols:$$('#amcols .amcol').map(c=>c.dataset.game),
        g94:col('94G'),g93:col('93G')}}""",pc)
    ok(frompc['src']==pc and frompc['game']=='94G' and '94G' in frompc['cols'] and '93G' in frompc['cols'],
       '95 PC as source still has 94G and 93G as columns %s'%frompc['cols'])
    ok(any('am-c-linked' in c['cls'] and c['key']=='94G|spa|SPAskate' for c in frompc['g94']),
       'from 95 PC, the 94G SPAskate card is an explicit link %s'%frompc['g94'][:3])
    ok(any('am-c-inferred' in c['cls'] and c['key']=='93G|spa|SPAskate' for c in frompc['g93']),
       'from 95 PC, 93G SPAskate stays inferred through 94G %s'%frompc['g93'][:3])
    pg.evaluate("()=>{AM.src={game:'93G',id:'93G|spa|SPAskate'};amRender()}")
    pg.mouse.move(5,750);pg.wait_for_timeout(300);pg.screenshot(path=os.path.join(OUT,'30_anim_map_linked.png'))
    # ---------- 4. unlink recomputes; undo/redo ----------
    pg.evaluate("()=>{AM.src={game:'94G',id:'94G|spa|SPAskate'};amRender()}")
    pg.click('#amcols .amcol[data-game="95PC"] .amcard[data-key="%s"] .amunlink'%pc)
    ok(pg.evaluate("(pc)=>amStatus('93G|spa|SPAskate',pc).st",pc)!='inferred','removing the 94G-95PC edge recomputes: 93G and 95 PC are no longer linked')
    pg.keyboard.press('Control+z')
    ok(pg.evaluate("(pc)=>amStatus('93G|spa|SPAskate',pc).st",pc)=='inferred','Ctrl+Z restores the edge (inferred again)')
    pg.keyboard.press('Control+y')
    ok(pg.evaluate("(pc)=>amStatus('93G|spa|SPAskate',pc).st",pc)!='inferred','Ctrl+Y removes it again')
    pg.keyboard.press('Control+z')
    # ---------- 5. SPA -> SPF + frame suggestions ----------
    sg=pg.evaluate("""()=>{const L=AM.sug.list;return {spf:L.filter(s=>s.kind==='spf').map(s=>[s.a,s.b,s.n]),frames:L.filter(s=>s.kind==='frame').length,
      skate:L.find(s=>s.kind==='spf'&&[s.a,s.b].sort().join()==='93G|spf|SPFskate,94G|spf|SPFskate')}}""")
    ok(sg['skate'] is not None,'linking 93G/94G SPAskate suggests SPF SPFskate <-> SPFskate (%s)'%(sg['skate'] and sg['skate']['why'][0]))
    ok(sg['frames']>0,'and suggests %d frame links (sequence order per direction)'%sg['frames'])
    fs=pg.evaluate("()=>AM.sug.list.find(s=>s.kind==='frame'&&[s.a,s.b].some(k=>k.startsWith('93G'))&&[s.a,s.b].some(k=>k.startsWith('94G')))")
    ok(fs and 'SPAskate' in fs['why'][0] and 'step' in fs['why'][0],'a frame suggestion names its SPA pair and step: %s'%(fs and fs['why'][0]))
    # approve a suggestion -> explicit approved link (src suggestion); dismiss one -> rejected, gone
    pg.evaluate("()=>{AM.level='spf';AM.src={game:'93G',id:'93G|spf|SPFskate'};amRender()}")
    pg.click('#amcols .amcol[data-game="94G"] .amcard[data-key="94G|spf|SPFskate"] .amappr')
    L=pg.evaluate("()=>AM.map.links.find(l=>l.kind==='spf'&&l.a==='93G|spf|SPFskate')")
    ok(L and L['state']=='approved' and L['src']=='suggestion','approving the SPF suggestion stores an approved link (src suggestion)')
    other=pg.evaluate("()=>{const s=AM.sug.list.find(s=>s.kind==='spf');return s?[s.a,s.b]:null}")
    if other:
        pg.evaluate("([a,b])=>amReject(a,b)",other)
        ok(pg.evaluate("([a,b])=>amStatus(a,b).st",other)=='rejected' and pg.evaluate("([a,b])=>!AM.sug.byPair.has(amPair(a,b))",other),'Dismiss stores a rejected edge and the suggestion stays gone')
    # ---------- 6. SPF -> SPA suggestions ----------
    pair=pg.evaluate("""()=>{const A=AM.G['94G'],B=AM.G['94S'];
      for(const a of A.anims){const ga=[...A.spaGroups.get(a.name)];if(ga.length!==1)continue;
        for(const b of B.anims){const gb=[...B.spaGroups.get(b.name)];if(gb.length===1&&b.name===a.name)return [a.name,ga[0],b.name,gb[0]]}}return null}""")
    ok(pair is not None,'found a 94G and 94S SPA that each use one SPF group: %s'%pair)
    pg.evaluate("([a,ga,b,gb])=>amLink('94G|spf|'+ga,'94S|spf|'+gb)",pair)
    s2=pg.evaluate("([a,ga,b,gb])=>{const s=AM.sug.byPair.get(amPair('94G|spa|'+a,'94S|spa|'+b));return s?{why:s.why,from:s.from}:null}",pair)
    ok(s2 and s2['from']=='spf' and s2['why'][0].startswith('all of their SPF groups link'),'linking SPF %s <-> %s suggests SPA %s <-> %s: %s'%(pair[1],pair[3],pair[0],pair[2],s2 and s2['why'][0]))
    # ---------- 7. conflicts ----------
    pg.evaluate("()=>{amLink('94G|spa|SPAskate','94S|spa|SPAskate');amLink('94G|spa|SPAskate','94S|spa|SPAskatewp')}")
    cc=pg.evaluate("()=>{const r=AM.cls.root.get('94G|spa|SPAskate');const m=amClassConflicts();return m.has(r)?m.get(r):null}")
    ok(cc==['94S'],'a class with two 94S animations is flagged as a conflict %s'%cc)
    pg.evaluate("()=>{AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};amRender()}")
    ok(pg.evaluate("()=>!!document.querySelector('#amlinks .amclass.am-c-conflict .am-conflict')"),'the class list marks it with a conflict chip')
    ok(pg.evaluate("()=>AM.sug.list.some(s=>s.conflict)"),'suggestions pointing at two nodes of one game are flagged as conflicts')
    pg.evaluate("()=>amUnlink('94G|spa|SPAskate','94S|spa|SPAskatewp')")
    sp=pg.evaluate("""()=>{const L=AM.sug.list.filter(s=>s.kind==='spf'&&(s.a==='94G|spf|SPFskate'||s.b==='94G|spf|SPFskate')&&[s.a,s.b].some(k=>k.startsWith('95PC')));return {n:L.length,c:L.filter(s=>s.conflict).length}}""")
    ok(sp['n']>=1 and sp['c']==0,'94G SPFskate gets %d 95 PC SPF suggestion(s) (named, no conflict)'%sp['n'])
    ok(pg.evaluate("()=>{const s=AM.sug.byPair.get(amPair('94G|spf|SPFskate','95PC|spf|SPFskate'));return !!s&&!s.conflict}"),'the suggestion is 94G SPFskate <-> 95 PC SPFskate (the same named group)')
    # ---------- 8. synced previews, direction, step ----------
    pg.click('#amrestart');pg.wait_for_timeout(30)
    st0=pg.evaluate("()=>AM.cards.filter(c=>c.cv.isConnected).map(c=>c.i)")
    ok(len(st0)>=4 and all(i==0 for i in st0),'Restart puts every preview on step 1 together (%d previews)'%len(st0))
    pg.click('#amdirs button[data-d="2"]')
    ok(pg.evaluate("()=>AM.dir==='2'&&AM.cards.filter(c=>c.cv.isConnected&&c.seq.dir!=null).every(c=>c.seq.dir==='2'||!c.seq.same)"),'the compass sets direction E for every preview')
    pg.click('#amstep');i1=pg.evaluate("()=>AM.cards.find(c=>c.src).i");pg.click('#amstep');i2=pg.evaluate("()=>AM.cards.find(c=>c.src).i")
    ok(pg.evaluate('()=>AM.playing')==False and i2!=i1,'Step pauses and advances the source preview (%d -> %d)'%(i1,i2))
    ok(pg.evaluate("()=>{const c=AM.cards.find(c=>c.src);return c&&c.box.w>0&&c.cv.width===c.box.w}"),'previews use an origin-anchored fixed box')
    u=pg.evaluate("()=>{const C=AM.cards.filter(c=>c.cv.isConnected);return {n:C.length,games:[...new Set(C.map(c=>c.g))].length,scales:[...new Set(C.map(c=>c.cv.dataset.scale))],ws:[...new Set(C.map(c=>c.cv.style.width+'x'+c.cv.style.height))],centre:C.every(c=>c.box.ox*2===c.box.w&&c.box.oy*2===c.box.h)}}")
    ok(u['n']>=4 and u['games']==4 and len(u['scales'])==1 and len(u['ws'])==1 and u['centre'],'every preview (4 games, %d cards) shares one scale %s and one box %s, with 0,0 at the centre'%(u['n'],u['scales'],u['ws']))
    pg.select_option('#amsize','2');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>AM.cards.filter(c=>c.cv.isConnected).every(c=>c.cv.dataset.scale==='2')"),'Size 2x applies to every preview')
    # ---------- preview step count and loop bar ----------
    bars=pg.evaluate("""()=>{const cards=AM.cards.filter(c=>c.cv.isConnected);
      return cards.map(c=>{const n=c.seq.f.length;
        return {k:c.k,src:!!c.src,n,lab:c.progLab&&c.progLab.textContent,hidden:!c.progBar||c.progBar.hidden,
          notches:c.progNotch?c.progNotch.querySelectorAll('.amprog-notch').length:0};})}""")
    ok(bars and all(x['lab'] for x in bars),'every preview shows a step-count label %s'%[x['lab'] for x in bars])
    src=[x for x in bars if x['src']][0]
    ok(src['n']>1 and src['lab'].endswith(' / %d steps'%src['n']) and (not src['hidden']) and src['notches']==src['n']-1,
       'source preview has a loop bar with notches at each step (%s)'%src)
    ones=[x for x in bars if x['n']==1]
    if ones:
        ok(all(x['hidden'] and x['lab']=='1 step' for x in ones),'one-step previews show 1 step and hide the bar')
    pg.evaluate('()=>amRestart()')
    ok(pg.evaluate("()=>{const c=AM.cards.find(x=>x.src);return +((c.progFill&&c.progFill.dataset.frac)||0)}")==0,'Restart puts the loop bar at the start')
    step=pg.evaluate("""()=>{const c=AM.cards.find(x=>x.src);const tot=c.seq.t.reduce((a,b)=>a+b,0)||1;const want=c.seq.t[0]/tot;amStep();
      return {frac:+c.progFill.dataset.frac,want,lab:c.progLab.textContent,i:c.i,playing:AM.playing}}""")
    ok(0<=step['frac']-step['want']<0.01 and step['i']==1 and (not step['playing']) and step['lab'].startswith('2 /'),
       'Step pauses and moves the bar to the next step boundary %s'%step)
    hold=pg.evaluate("""()=>{const c=AM.cards.find(x=>x.src);const tot=c.seq.t.reduce((a,b)=>a+b,0)||1;
      AM.playing=false;AM.clock=(0.4*tot)*1000/c.seq.hz;amDrawCard(c,true);return +c.progFill.dataset.frac}""")
    pg.wait_for_timeout(80)
    hold2=pg.evaluate("()=>{const c=AM.cards.find(x=>x.src);return +c.progFill.dataset.frac}")
    ok(abs(hold-hold2)<1e-9 and 0.3<hold<0.5,'Pause holds the loop bar in place (frac %s -> %s)'%(hold,hold2))
    notch=pg.evaluate("""()=>{const c=AM.cards.find(x=>x.src);const tot=c.seq.t.reduce((a,b)=>a+b,0)||1;
      const first=100*c.seq.t[0]/tot,left=parseFloat(c.progNotch.querySelector('.amprog-notch').style.left);
      return {first,left,times:c.seq.t,even:100/c.seq.f.length}}""")
    ok(abs(notch['left']-notch['first'])<0.05,'notches sit at timing-aware step boundaries, not equal widths %s'%notch)
    pg.evaluate("()=>{AM.playing=true;amSyncPlay();amRestart()}")
    pg.select_option('#amsize','0')
    # ---------- palettes across systems ----------
    SG=json.load(open(os.path.join(ROOT,'palettes','snes94_guide.json')))['colours'];P2G=json.load(open(os.path.join(ROOT,'palettes','port_snesguide_to_94g.json')))['colours']
    P2P=json.load(open(os.path.join(ROOT,'palettes','port_snesguide_to_95pc.json')))['colours']
    pg.select_option('#ampal','snesguide');pg.wait_for_timeout(100)
    pp=pg.evaluate("()=>({s:AM.G['94S'].pal[33],g:AM.G['94G'].pal[44],p:AM.G['95PC'].pal[145],g35:AM.G['94G'].pal[35],b35:AM.G['94G'].base[35],cards:AM.cards.filter(c=>c.cv.isConnected).length})")
    ok(pp['s']==SG['33'] and pp['g']==P2G['44'] and pp['p']==P2P['145'],'Palette = 94S guide: 94S native, 94G and 95 PC use their ports (94S 33 %s, 94G 44 %s, PC 145 %s)'%(pp['s'],pp['g'],pp['p']))
    ok(pp['g35']==SG['36'] and pp['g35']!=pp['b35'],'snesguide on 94G pants dark 35 is the pants hue, not zone-view %s'%pp['g35'])
    resolved=pg.evaluate("""()=>{const G=AM.G['94G'],H=AM.G['93G'];const o={};
      for(let i=33;i<=47;i++)o[i]={g:G.pal[i],h:H.pal[i],base:G.base[i]};return o}""")
    miss=[]
    for i in range(33,48):
        got=resolved[str(i)]['g'] if str(i) in resolved else resolved[i]['g']
        # playwright may stringify keys
        rec=resolved.get(str(i), resolved.get(i))
        if rec['g']!=s2g[str(i)] or rec['h']!=s2g[str(i)]:
            miss.append((i,rec))
    ok(not miss,'every Genesis zone 33-47 resolves in snesguide on 94G and 93G %s'%miss[:4])
    pg.mouse.move(5,750);pg.wait_for_timeout(200);pg.screenshot(path=os.path.join(OUT,'35_anim_map_snes_guide.png'))
    pg.select_option('#ampal','abdulgen');pg.wait_for_timeout(50)
    A2S=json.load(open(os.path.join(ROOT,'palettes','port_abdulgen_to_94s.json')))['colours']
    ok(pg.evaluate("()=>AM.G['94S'].pal[44]")==A2S['44'],"Palette = Abdul's Genesis: 94S uses port_abdulgen_to_94s")
    pg.select_option('#ampal','native')
    # ---------- team palettes, synced with the header Colours control ----------
    TOR=json.load(open(os.path.join(ROOT,'palettes','teams_94g.json')))['teams']['TOR']['home']
    pg.select_option('#palmode','gteam');pg.select_option('#team','TOR');pg.select_option('#side','home');pg.wait_for_timeout(100)
    ok(pg.evaluate("()=>$('#ampal').value")=='gteam' and pg.evaluate("()=>AM.palMode")=='gteam','AM Palette follows the header Colours control (gteam)')
    tp=pg.evaluate("()=>({g:AM.G['94G'].pal[35],g3:AM.G['93G'].pal[35],s44:AM.G['94S'].pal[44],s33:AM.G['94S'].pal[33],b33:AM.G['94S'].base[33],p:AM.G['95PC'].pal[176],sync:$('#palmode').value+$('#team').value+$('#side').value})")
    ok(tp['g']==TOR[3] and tp['g3']==TOR[3],'94G and 93G use the C port TOR home colour at index 35 %s'%tp['g'])
    ok(tp['p']==TOR[3],'95 PC index 176 (maps to Genesis 35) uses the TOR home colour %s'%tp['p'])
    ok(tp['s44']==TOR[12],'94S index 44 (maps to Genesis 44) uses the TOR home colour %s'%tp['s44'])
    ok(tp['s33']==TOR[1] and tp['s33']!=tp['b33'],'gteam TOR fills 94S 33 (pads/blade) from Genesis 33 %s'%tp['s33'])
    tip=pg.evaluate("()=>{const o=document.querySelector('#ampal option[value=gteam]')||document.querySelector('#palmode option[value=gteam]');return (o&&(o.title||o.dataset.tip))||''}")
    ok(tip and 'zone_map' in tip and 'unmapped' in tip.lower(),'gteam tooltip describes the 94S zone_map port and unmapped zones')
    pctip=pg.evaluate("()=>{const o=document.querySelector('#ampal option[value=pcteam]')||document.querySelector('#palmode option[value=pcteam]');return (o&&(o.title||o.dataset.tip))||''}")
    ok(pctip and 'no cross-system map' in pctip and '94G' in pctip,'pcteam tooltip says there is no cross-system map onto 94G / 93G / 94S')
    pg.select_option('#ampal','snesguide');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>$('#palmode').value")=='snesguide','header Colours follows the AM Palette control')
    pg.select_option('#palmode','gteam');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>$('#ampal').value")=='gteam' and pg.evaluate("()=>AM.G['94G'].pal[35]")==TOR[3],'switching Colours back to gteam reapplies TOR home')
    # holds across SPF, Loose, source and direction
    for lv,src,d,msg in [('spf',"AM.src={game:'94G',id:'94G|spf|SPFskate'}",'2','SPF / direction E'),
                         ('loose',"AM.src={game:'94G',id:amItems('94G','loose')[0].key}",'6','Loose / direction SW'),
                         ('spa',"AM.src={game:'93G',id:'93G|spa|SPAskate'}",'4','SPA / 93G source / direction S')]:
        pg.evaluate("()=>{AM.level='%s';%s;AM.dir='%s';amRestart();amRender()}"%(lv,src,d));pg.wait_for_timeout(50)
        hold=pg.evaluate("()=>({mode:$('#ampal').value,g:AM.G['94G'].pal[35],s44:AM.G['94S'].pal[44],p:AM.G['95PC'].pal[176],s33:AM.G['94S'].pal[33],b33:AM.G['94S'].base[33],lv:AM.level,dir:AM.dir})")
        ok(hold['mode']=='gteam' and hold['g']==TOR[3] and hold['s44']==TOR[12] and hold['p']==TOR[3] and hold['s33']==TOR[1],
           'gteam TOR home still applies at %s (lv=%s dir=%s)'%(msg,hold['lv'],hold['dir']))
    # restore a SPA source preview for the screenshot
    pg.evaluate("()=>{AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};AM.dir='4';amRestart();amRender();$('#ammain').scrollTop=0}")
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(400)
    shot=os.path.join(OUT,'41_anim_map_team_palette.png')
    pg.screenshot(path=shot)
    im=Image.open(shot).convert('RGB');W,H=im.size;band=96
    out=Image.new('RGB',(W,H+band),(16,18,24));dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
    dr.text((16,8),'Animation Map  ·  Team jersey, 94G (C port)  ·  TOR Home',font=f1,fill=(255,230,80))
    dr.text((16,38),'94G / 93G: C port.    94S: zone_map where unique.    95 PC: PC to Genesis map.',font=f2,fill=(230,230,230))
    dr.text((16,62),"Unmapped zones keep that system's zone-view colours.",font=f2,fill=(230,230,230))
    out.paste(im,(0,band));out.save(shot)
    pg.select_option('#ampal','native')
    # ---------- object / ice palettes in every mode ----------
    OBJ=json.load(open(os.path.join(ROOT,'palettes','object_palettes.json')))
    def obj_rgb(game, idx):
        return OBJ['games'][game]['colours'][str(idx)]
    for mode,msg in (('native','Zone view'),('gteam','Team jersey 94G'),('snesguide','94S guide')):
        pg.select_option('#ampal',mode);pg.wait_for_timeout(50)
        got=pg.evaluate("()=>({g4:AM.G['94G'].pal[4],g11:AM.G['94G'].pal[11],s4:AM.G['94S'].pal[4],s11:AM.G['94S'].pal[11],p9:AM.G['95PC'].pal[9],g3:AM.G['93G'].pal[4],g44:AM.G['94G'].pal[44],p145:AM.G['95PC'].pal[145]})")
        ok(got['g4']==obj_rgb('94G',4) and got['g11']==obj_rgb('94G',11) and got['g3']==obj_rgb('93G',4),
           '94G/93G puck indices 4 and 11 use ice palette in %s %s %s'%(msg,got['g4'],got['g11']))
        ok(got['s4']==obj_rgb('94S',4) and got['s11']==obj_rgb('94S',11),'94S puck indices 4 and 11 use RinkPalette in %s %s'%(msg,got['s4']))
        ok(got['p9']==obj_rgb('95PC',9),'95 PC puck index 9 uses RINKPAL in %s %s'%(msg,got['p9']))
        # player slots are not overwritten by the ice / rink palette
        if mode=='native':
            ok(got['g4']==[0,0,0] and got['p9']!=[9,9,9],'puck is no longer grey / identity-index black (4=%s, PC 9=%s)'%(got['g4'],got['p9']))
        gotsh=pg.evaluate("()=>({p82:AM.G['95PC'].pal[82],p88:AM.G['95PC'].pal[88],p99:AM.G['95PC'].pal[99]})")
        ok(gotsh['p82']==SHADOW and gotsh['p88']==SHADOW and gotsh['p99']==SHADOW,
           '95 PC shadow 82/88 display slot 99 in %s %s'%(msg,gotsh['p82']))
    # confirmed-role ports in the live palettes
    pg.select_option('#ampal','snesguide');pg.wait_for_timeout(50)
    live=pg.evaluate("()=>({h190:AM.G['95PC'].pal[190],h191:AM.G['95PC'].pal[191],p177:AM.G['95PC'].pal[177],p180:AM.G['95PC'].pal[180],s181:AM.G['95PC'].pal[181],s183:AM.G['95PC'].pal[183],g36:AM.G['94G'].pal[36],c144:AM.G['95PC'].pal[144],c158:AM.G['95PC'].pal[158],c167:AM.G['95PC'].pal[167]})")
    ok(live['h190']==HELM_M and live['h191']==HELM_D,'snesguide on 95 PC helmet 190=%s 191=%s'%(live['h190'],live['h191']))
    ok(live['c144']==SGUIDE['35'] and live['c158']==SGUIDE['35'] and live['c167']==SGUIDE['45'],
       'snesguide on 95 PC arm indices 144/158 are SNES 35 (arm base), 167 stays SNES 45 %s'%live['c144'])
    ok(live['p177']==SGUIDE['36'] and live['p180']==SGUIDE['36'] and live['s181']==SGUIDE['37'] and live['s183']==SGUIDE['37'],
       'snesguide on 95 PC pants/socks 177=%s 181=%s'%(live['p177'],live['s181']))
    ok(live['g36']==ABDUL['36'] and pg.evaluate("()=>AM.G['94G'].pal[35]")==SGUIDE['36'],
       'snesguide on 94G pants 36=%s 35=%s'%(live['g36'],SGUIDE['36']))
    pg.select_option('#ampal','gpcguide');pg.wait_for_timeout(50)
    gpc=pg.evaluate("()=>({s35:AM.G['94S'].pal[35],s36:AM.G['94S'].pal[36],s37:AM.G['94S'].pal[37],s40:AM.G['94S'].pal[40],s42:AM.G['94S'].pal[42],s41:AM.G['94S'].pal[41],p82:AM.G['95PC'].pal[82]})")
    ok(gpc['s35']==PCZ[157] and gpc['s36']==PCZ[180] and gpc['s37']==PCZ[182] and gpc['s40']==PCZ[185] and gpc['s42']==PCZ[188],
       'gpcguide on 94S 35←157 (arm base) and pants/socks 35=%s 36=%s 37=%s 40=%s 42=%s'%(gpc['s35'],gpc['s36'],gpc['s37'],gpc['s40'],gpc['s42']))
    gpc2=pg.evaluate("()=>({s33:AM.G['94S'].pal[33],s45:AM.G['94S'].pal[45],b33:AM.G['94S'].base[33],b45:AM.G['94S'].base[45]})")
    ok(gpc2['s33']==[36,36,36] and gpc2['s33']!=gpc2['b33'] and gpc2['s45']==PCZ[162] and gpc2['s45']!=gpc2['b45'],
       'gpcguide on 94S 33=%s 45=%s are not zone-view leftovers'%(gpc2['s33'],gpc2['s45']))
    ok(gpc['p82']==SHADOW,'gpcguide keeps 95 PC shadow remapped %s'%gpc['p82'])
    pg.select_option('#ampal','abdulgen');pg.wait_for_timeout(50)
    ablive=pg.evaluate("()=>({s36:AM.G['94S'].pal[36],s37:AM.G['94S'].pal[37],s33:AM.G['94S'].pal[33],s40:AM.G['94S'].pal[40],s45:AM.G['94S'].pal[45],s42:AM.G['94S'].pal[42],b42:AM.G['94S'].base[42],h190:AM.G['95PC'].pal[190],h191:AM.G['95PC'].pal[191]})")
    ok(ablive['s36']==ABDUL['36'] and ablive['s37']==ABDUL['43'],'abdulgen on 94S pants/socks 36=%s 37=%s'%(ablive['s36'],ablive['s37']))
    ok(ablive['s33']==ABDUL['33'] and ablive['s40']==ABDUL['40'] and ablive['s45']==ABDUL['45'],
       'abdulgen on 94S 33=%s 40=%s 45=%s'%(ablive['s33'],ablive['s40'],ablive['s45']))
    ok(ablive['s42']==ablive['b42'],'abdulgen leaves 94S 42 unmapped (Genesis colour C is the yoke) %s'%ablive['s42'])
    ok(ablive['h190']==ABDUL['43'] and ablive['h191']==ABDUL['45'],'abdulgen on 95 PC helmet 190=%s 191=%s'%(ablive['h190'],ablive['h191']))
    pg.select_option('#ampal','gguide');pg.wait_for_timeout(50)
    gz={e['index']:e['rgb'] for e in json.load(open(os.path.join(ROOT,'zones','genesis94.json')))['entries']}
    gg=pg.evaluate("()=>({h190:AM.G['95PC'].pal[190],h191:AM.G['95PC'].pal[191]})")
    ok(gg['h190']==gz[43] and gg['h191']==gz[45],'gguide on 95 PC helmet viaPC 190=%s 191=%s'%(gg['h190'],gg['h191']))
    # locked / stock colours are identical in every palette mode
    modes=['native','gteam','snesguide','gpcguide','abdulgen','gguide']
    seen=None
    for mode in modes:
        pg.select_option('#ampal',mode);pg.wait_for_timeout(40)
        got=pg.evaluate("()=>({p140:AM.G['95PC'].pal[140],p82:AM.G['95PC'].pal[82],p133:AM.G['95PC'].pal[133],g33:AM.G['94G'].pal[33],g34:AM.G['94G'].pal[34],g38:AM.G['94G'].pal[38],g39:AM.G['94G'].pal[39],g46:AM.G['94G'].pal[46],g47:AM.G['94G'].pal[47],y33:AM.G['93G'].pal[33],y34:AM.G['93G'].pal[34],s34:AM.G['94S'].pal[34],s39:AM.G['94S'].pal[39],s46:AM.G['94S'].pal[46],s47:AM.G['94S'].pal[47]})")
        ok(got['p140']==EYE and got['p82']==SHADOW and got['p133']==LS['95PC']['colours']['133'],
           '95 PC locked eyes/shadow/skin in %s 140=%s 82=%s'%(mode,got['p140'],got['p82']))
        ok(got['g33']==LS['94G']['colours']['33'] and got['g34']==[0,0,0] and got['g38']==LS['94G']['colours']['38'] and got['g39']==LS['94G']['colours']['39'] and got['g46']==LS['94G']['colours']['46'] and got['g47']==LS['94G']['colours']['47'],
           '94G locked stock in %s 33=%s 38=%s'%(mode,got['g33'],got['g38']))
        ok(got['y33']==LS['94G']['colours']['33'] and got['y34']==[0,0,0],'93G locked stock matches 94G in %s'%mode)
        ok(got['s34']==[0,0,0] and got['s39']==LS['94S']['colours']['39'] and got['s46']==LS['94S']['colours']['46'] and got['s47']==LS['94S']['colours']['47'],
           '94S locked stock in %s 39=%s'%(mode,got['s39']))
        key=(tuple(got['p140']),tuple(got['p82']),tuple(got['g33']),tuple(got['g38']),tuple(got['s39']),tuple(got['s47']))
        if seen is None: seen=key
        else: ok(key==seen,'locked colours identical in %s vs earlier modes'%mode)
    pg.select_option('#ampal','native')

    # ---------- column dropdown shows a preview card at every level ----------
    pg.evaluate("()=>{AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};AM.dir='4';AM.picks={};AM.size=2;AM.playing=true;amSyncPlay();amRestart();amRender();$('#ammain').scrollTop=0}")
    pg.wait_for_timeout(80)
    before=pg.evaluate("""()=>{const col=document.querySelector('.amcol[data-game="94S"]');
      const cards=[...col.querySelectorAll('.amcard')].map(c=>({key:c.dataset.key,name:c.querySelector('.amcname').textContent,picked:c.dataset.picked,link:!!c.querySelector('.amlink,.amappr,.amunlink')}));
      return {cards,val:col.querySelector('.ampick').value,keys:cards.map(c=>c.key)}}""")
    ok('94S|spa|SPAshoulderchkr' not in before['keys'] or not any(c['picked']=='1' for c in before['cards']),
       'before the pick, 94S has no Picked card for SPAshoulderchkr %s'%before['keys'][:6])
    pg.select_option('.amcol[data-game="94S"] .ampick','94S|spa|SPAshoulderchkr')
    pg.wait_for_timeout(80)
    spa=pg.evaluate("""()=>{const col=document.querySelector('.amcol[data-game="94S"]');
      const card=col.querySelector('.amcard[data-key="94S|spa|SPAshoulderchkr"]');
      const mounted=AM.cards.some(c=>c.cv.isConnected&&c.k==='94S|spa|SPAshoulderchkr'&&c.seq&&c.seq.f.length);
      const cand=[...col.querySelectorAll('.amcard')].map(c=>c.dataset.key);
      return {has:!!card,picked:card&&card.dataset.picked,sec:[...col.querySelectorAll('.amsec')].map(x=>x.textContent),
        name:card&&card.querySelector('.amcname').textContent,link:!!(card&&card.querySelector('.amlink')),
        playing:AM.playing,mounted:mounted,val:col.querySelector('.ampick').value,cand:cand}}""")
    ok(spa['has'] and spa['picked']=='1' and spa['name']=='SPAshoulderchkr' and spa['link'] and spa['mounted'] and spa['playing'] and spa['val']=='94S|spa|SPAshoulderchkr',
       'SPA: picking 94S SPAshoulderchkr shows and plays a Picked card with a Link button %s'%spa)
    ok('Picked' in spa['sec'] and '94S|spa|SPAshoulderchkr' in spa['cand'] and len(spa['cand'])>=1,'SPA column has a Picked section and keeps the picked key %s'%spa['cand'])
    # emptying the dropdown hides the picked card
    pg.select_option('.amcol[data-game="94S"] .ampick','')
    pg.wait_for_timeout(80)
    ok(pg.evaluate("()=>!document.querySelector('.amcol[data-game=\"94S\"] .am-c-picked')"),'clearing the 94S dropdown removes the Picked card')
    # SPF
    pg.evaluate("()=>{AM.level='spf';AM.src={game:'94G',id:'94G|spf|SPFskate'};AM.picks={};amRestart();amRender()}")
    pg.select_option('.amcol[data-game="94S"] .ampick','94S|spf|SPFgoal')
    pg.wait_for_timeout(80)
    spf=pg.evaluate("""()=>{const card=document.querySelector('.amcol[data-game="94S"] .amcard[data-key="94S|spf|SPFgoal"]');
      return {has:!!card,picked:card&&card.dataset.picked,link:!!(card&&card.querySelector('.amlink')),
        mounted:AM.cards.some(c=>c.cv.isConnected&&c.k==='94S|spf|SPFgoal'&&c.seq&&c.seq.f.length),
        val:document.querySelector('.amcol[data-game="94S"] .ampick').value,lv:AM.level}}""")
    ok(spf['has'] and spf['picked']=='1' and spf['link'] and spf['mounted'] and spf['val']=='94S|spf|SPFgoal' and spf['lv']=='spf',
       'SPF: picking 94S SPFgoal shows and plays a Picked card with a Link button %s'%spf)
    # Loose
    loose_tgt=pg.evaluate("()=>{AM.level='loose';AM.src={game:'94G',id:'94G|frame|353'};AM.picks={};amRestart();amRender();const items=amItems('94S','loose');return items[Math.min(5,items.length-1)].key}")
    pg.select_option('.amcol[data-game="94S"] .ampick',loose_tgt)
    pg.wait_for_timeout(80)
    loose=pg.evaluate("""(k)=>{const card=document.querySelector('.amcol[data-game="94S"] .amcard[data-key="'+k+'"]');
      return {has:!!card,picked:card&&card.dataset.picked,link:!!(card&&card.querySelector('.amlink')),
        mounted:AM.cards.some(c=>c.cv.isConnected&&c.k===k&&c.seq&&c.seq.f.length),
        val:document.querySelector('.amcol[data-game="94S"] .ampick').value,lv:AM.level}}""",loose_tgt)
    ok(loose['has'] and loose['picked']=='1' and loose['link'] and loose['mounted'] and loose['val']==loose_tgt and loose['lv']=='loose',
       'Loose: picking %s shows and plays a Picked card with a Link button %s'%(loose_tgt,loose))
    # sample 43: the original report (94S dropdown SPAshoulderchkr vs candidate)
    pg.evaluate("""()=>{AM._shot={links:JSON.stringify(AM.map.links),hist:AM.hist.slice(),histI:AM.histI,hint:AM.hint};
      AM.map.links=[];amRecompute();AM.hist=[JSON.stringify([])];AM.histI=0;AM.hint='';
      AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAshoulderchkr'};AM.dir='4';AM.size=2;
      if($('#amsize'))$('#amsize').value='2';AM.playing=false;amSyncPlay();
      AM.picks={'94S':'94S|spa|SPAshoulderchkr'};amRestart();amRender();$('#ammain').scrollTop=0}""")
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(400)
    shot=os.path.join(OUT,'43_anim_map_dropdown_preview.png')
    pg.screenshot(path=shot)
    im=Image.open(shot).convert('RGB');W,H=im.size;band=96
    out=Image.new('RGB',(W,H+band),(16,18,24));dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
    dr.text((16,8),'Animation Map  ·  Other… dropdown shows a Picked preview',font=f1,fill=(255,230,80))
    dr.text((16,38),'Source: 94G SPAshoulderchkr.  94S dropdown: SPAshoulderchkr.',font=f2,fill=(230,230,230))
    dr.text((16,62),'The Picked card plays immediately and has a Link button (SPA, SPF, Loose).',font=f2,fill=(230,230,230))
    out.paste(im,(0,band));out.save(shot)
    # restore links and a SPA source for Help / later shots (Save must still see unsaved work)
    pg.evaluate("""()=>{const s=AM._shot||{};if(s.links!=null){AM.map.links=JSON.parse(s.links);AM.hist=s.hist;AM.histI=s.histI;AM.hint=s.hint||'';amRecompute()}
      AM._shot2={links:JSON.stringify(AM.map.links),hist:AM.hist.slice(),histI:AM.histI,hint:AM.hint};
      AM.map.links=[];amRecompute();AM.hist=[JSON.stringify([])];AM.histI=0;AM.hint='';
      AM._shot=null;AM.level='spa';AM.src={game:'94G',id:'94G|spa|SPAskate'};AM.dir='4';AM.size=2;
      if($('#amsize'))$('#amsize').value='2';AM.picks={};AM.playing=false;amSyncPlay();
      const c=()=>AM.cards.find(x=>x.src);amRestart();amRender();
      const src=c();if(src){const tot=src.seq.t.reduce((a,b)=>a+b,0)||1;AM.clock=(0.45*tot)*1000/src.seq.hz;AM.cards.forEach(x=>amDrawCard(x,true))}
      $('#ammain').scrollTop=0}""")
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(300)
    shot=os.path.join(OUT,'44_anim_map_preview_progress.png')
    pg.screenshot(path=shot)
    im=Image.open(shot).convert('RGB');W,H=im.size;band=96
    out=Image.new('RGB',(W,H+band),(16,18,24));dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
    dr.text((16,8),'Animation Map  ·  Step count and loop progress bar',font=f1,fill=(255,230,80))
    dr.text((16,38),'Every preview shows its step count.  Multi-step: timing-aware bar with notches.',font=f2,fill=(230,230,230))
    dr.text((16,62),'Follows Pause, Step, Restart and Speed.  94G SPAskate, paused mid-loop.',font=f2,fill=(230,230,230))
    out.paste(im,(0,band));out.save(shot)
    pg.evaluate("""()=>{const s=AM._shot2||{};if(s.links!=null){AM.map.links=JSON.parse(s.links);AM.hist=s.hist;AM.histI=s.histI;AM.hint=s.hint||'';amRecompute()}
      AM._shot2=null;AM.size=0;if($('#amsize'))$('#amsize').value='0';AM.playing=true;amSyncPlay();amRestart();amRender();$('#ammain').scrollTop=0}""")
    # ---------- 9. Help, Save, Ctrl+S ----------
    pg.click('#helpbtn');ht=pg.inner_text('#modalbox')
    ok('transitive' in ht and 'inferred' in ht and '93S' in ht and 'frame ranges' in ht and 'anim_map.json' in ht and 'Cmd' in ht and 'Palette' in ht and 'team' in ht.lower(),'Help explains transitivity, inferred, 93S = 93G, frame ranges, the file, Ctrl/Cmd+S and synced palettes')
    ok('step count' in ht.lower() and 'notches' in ht.lower() and 'Pause' in ht,'Help mentions the step count, notch bar, and Pause')
    pg.keyboard.press('Escape')
    puts.clear();pg.click('#amfilter');pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    names=[n for n,_ in puts]
    ok(names==['anim_map.json'],'Ctrl+S (focus in a text field) saves only data/anim_map.json %s'%names)
    j=json.loads(puts[0][1])
    ok(j['format']=='nhl-anim-map' and j['version']==1 and set(j['games'])=={'93G','94G','94S','95PC'} and all(set(l)>={'a','b','kind','state','src','at'} for l in j['links']),'saved file: format nhl-anim-map v1, games and links with a, b, kind, state, src, at')
    ok(any(l['state']=='rejected' for l in j['links']) and not any('inferred' in json.dumps(l) for l in j['links']),'rejected suggestions are stored; inferred links are not (computed)')
    ok('Saved' in pg.inner_text('#status') and 'saved' in pg.inner_text('#aminfo'),'status says saved')
    # ---------- sample 31: SPF level with suggestions ----------
    pg.evaluate("()=>{AM.level='spf';AM.src={game:'94G',id:'94G|spf|SPFskate'};AM.dir='4';amRestart();amRender();$('#ammain').scrollTop=0}")
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,750);pg.wait_for_timeout(400);pg.screenshot(path=os.path.join(OUT,'31_anim_map_spf.png'))
    pg.click('#amfilter');pg.keyboard.press('Escape')
    ok(pg.evaluate('()=>AM.open&&document.activeElement!==$("#amfilter")'),'Esc in the filter only leaves the field')
    pg.keyboard.press('Escape');ok(pg.evaluate('()=>!AM.open')and pg.is_visible('#sheet'),'Esc goes back to the sheet')
    ok(pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags"),'94G tag data unchanged')
    # ---------- loose frames (not referenced by any SPA) ----------
    pg.click('#ambtn');pg.wait_for_function('()=>AM.loaded',timeout=60000)
    lf=pg.evaluate("""()=>{const n=g=>AM.G[g].loose.length,has=(g,f)=>AM.G[g].looseSet.has(f);
      return {n93:n('93G'),n94g:n('94G'),n94s:n('94S'),n95:n('95PC'),
        g94_838:has('94G',838),g94_1:has('94G',1),g93_353:has('93G',353),
        pc352:has('95PC',352),pc1123:has('95PC',1123),pc356:has('95PC',356)}}""")
    ok(lf['n93']==14 and lf['n94g']==69 and lf['n94s']==120 and lf['n95']==16,
       'loose frames (not in any SPA): 93G %d, 94G %d, 94S %d, 95 PC %d (exclusives)'%(lf['n93'],lf['n94g'],lf['n94s'],lf['n95']))
    ok(lf['g94_838'] and not lf['g94_1'] and lf['g93_353'],'94G 838 and 93G 353 are loose; 94G 1 (in SPAskate) is not')
    ok(lf['pc352'] and not lf['pc1123'] and not lf['pc356'],'95 PC loose list is exclusives only (352 yes; 356 and 1123 are no-SPA but not exclusives)')
    pg.evaluate("()=>{AM.level='loose';AM.src={game:'94G',id:'94G|frame|353'};$('#amgame').value='94G';amRender()}")
    side=pg.evaluate("""()=>({lv:AM.level,src:AM.src.id,n:$$('#amlist .amrow').length,head:$('.amsrchead').textContent,on:$('#amlevel button.on').dataset.lv,
      tip:document.querySelector('.ampick').dataset.tip,pickers:$$('.amother').length,opt:document.querySelector('.amcol[data-game="93G"] .ampick').options.length})""")
    ok(side['lv']=='loose' and side['src']=='94G|frame|353' and side['on']=='loose' and side['n']==69,'Loose frames level opens on 94G frame #353 with all 69 loose frames in the source list')
    ok('loose frames' in side['head'].lower() and 'loose frame' in (side['tip'] or '').lower() and side['pickers']>=3,'the source header says loose frames and every column has an Other … picker for a loose frame')
    ok(side['opt']>=15,'the 93G picker lists the 14 loose frames plus the placeholder (%d options)'%side['opt'])
    pg.evaluate("()=>amLink('94G|frame|353','93G|frame|353')")
    pg.evaluate("()=>amLink('94G|frame|353','95PC|frame|352')")
    tr=pg.evaluate("()=>{const s=amStatus('93G|frame|353','95PC|frame|352');return {st:s.st,chain:s.chain}}")
    ok(tr['st']=='inferred' and tr['chain']==['93G|frame|353','94G|frame|353','95PC|frame|352'],'loose-frame links are transitive: 93G #353 <-> 95 PC #352 is inferred through 94G #353 %s'%tr)
    u=pg.evaluate("()=>{const C=AM.cards.filter(c=>c.cv.isConnected);return {n:C.length,scales:[...new Set(C.map(c=>c.cv.dataset.scale))],centre:C.every(c=>c.box.ox*2===c.box.w&&c.box.oy*2===c.box.h)}}")
    ok(u['n']>=3 and len(u['scales'])==1 and u['centre'],'loose-frame previews (%d cards) share one scale %s and sit on 0,0 at the card centre'%(u['n'],u['scales']))
    pg.evaluate("()=>document.activeElement.blur()");pg.mouse.move(5,750);pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT,'38_anim_map_loose_frames.png'))
    pg.evaluate("()=>{amUnlink('94G|frame|353','93G|frame|353');amUnlink('94G|frame|353','95PC|frame|352')}")
    ok(pg.evaluate("()=>amStatus('93G|frame|353','95PC|frame|352').st")=='none','unlinking the edges drops the inferred loose-frame pair')
    pg.keyboard.press('Escape');ok(pg.evaluate('()=>!AM.open')and pg.is_visible('#sheet'),'Esc from Loose frames goes back to the sheet')
    # ---------- auto guesses: stored as suggested, approve all in one undo step ----------
    MODE['empty']=False;pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.click('#ambtn');pg.wait_for_function('()=>AM.loaded',timeout=60000);pg.wait_for_timeout(200)
    gs=pg.evaluate("""()=>{const L=AM.map.links;const g=L.filter(l=>l.state==='suggested'&&l.src==='guess');
      return {n:g.length,approved:L.filter(l=>l.state==='approved').length,conf:[...new Set(g.map(l=>l.conf))].sort(),sug:AM.sug.list.filter(s=>s.stored).length,
      skate:amStatus('93G|spa|SPAskate','94G|spa|SPAskate').st,pc:amStatus('95PC|spa|PCSPA@1490','94G|spa|SPAskate').st,cls:AM.cls.members.size}}""")
    ok(gs['n']>1000,'data/anim_map.json holds %d auto guesses still suggested (%d already approved, %d equivalence classes)'%(gs['n'],gs['approved'],gs['cls']))
    ok(gs['conf']==['high','low','medium'] and gs['skate']=='linked' and gs['pc']=='linked',
       'remaining guesses still carry high/medium/low confidence; 93G/94G SPAskate and 95 PC SPAskate (PCSPA@1490) are already linked')
    ok(gs['sug']>=gs['n']-5,'stored guesses show as suggestions (%d)'%gs['sug'])
    pg.mouse.move(5,750);pg.screenshot(path=os.path.join(OUT,'36_anim_map_guesses.png'))
    pg.evaluate("()=>amReject('93G|spa|SPAgskate','94G|spa|SPAgskate')")
    pre_approve=pg.evaluate("()=>AM.map.links.filter(l=>l.state==='approved').length")
    msgs=[];pg.once('dialog',lambda d:(msgs.append(d.message),d.accept()))
    pg.click('#amapprall');pg.wait_for_timeout(300)
    ap=pg.evaluate("()=>({a:AM.map.links.filter(l=>l.state==='approved').length,r:AM.map.links.filter(l=>l.state==='rejected').length,cls:AM.cls.members.size,inf:amStatus('93G|spa|SPAskate','95PC|spa|PCSPA@1490').st,gsk:amStatus('93G|spa|SPAgskate','94G|spa|SPAgskate').st})")
    ok(msgs and 'Approve' in msgs[0] and 'high' in msgs[0],'Approve all asks first with the count by confidence: %s'%(msgs[0].split(chr(10))[0] if msgs else None))
    ok(ap['a']>1000 and ap['cls']>100 and ap['inf']=='inferred','one click approves %d links; 93G SPAskate <-> 95 PC SPAskate is now inferred through 94G'%ap['a'])
    ok(ap['r']==1 and ap['gsk']=='rejected','the rejected guess stays rejected')
    pg.keyboard.press('Control+z');pg.wait_for_timeout(200)
    ok(pg.evaluate("()=>AM.map.links.filter(l=>l.state==='approved').length")==pre_approve,
       'Ctrl+Z undoes the Approve-all batch (approved count returns to %d)'%pre_approve)
    pg.keyboard.press('Escape')
    if pg.evaluate("()=>!$('#modal').hidden&&!!document.querySelector('[data-leave]')"):pg.click('#leave-nosave');pg.wait_for_timeout(50)
    MODE['empty']=True
    pg.goto(U+'?game=94S');pg.wait_for_selector('.cell',timeout=30000)
    ok(pg.evaluate("()=>$('#palmode').value")=='snesguide' and pg.evaluate("()=>S.pal[33]")==SG['33'],'tagger: 94S opens in the 94S guide palette')
    g33=pg.evaluate("()=>({p:S.pal[33],g:S.palGoalie[33],p36:S.pal[36],g36:S.palGoalie[36]})")
    ok(g33['p']==SG['33']==[36,36,36] and g33['g']==GM['goalie_snes_guide_colours']['colours']['33'] and g33['g']!=g33['p'] and g33['p36']==g33['g36'] and g33['g'] not in [SG[str(i)] for i in range(34,48)],
       '94S snesguide: player 33 stays blade grey, goalie 33 (mask / pads) is a lighter unique grey %s'%g33)
    pg.select_option('#palmode','gpcguide');ok(pg.evaluate("()=>S.pal[44]")==json.load(open(os.path.join(ROOT,'palettes','port_pcguide_to_94s.json')))['colours']['44'],'tagger: 94S with the 95 PC guide uses port_pcguide_to_94s')
    pc164=json.load(open(os.path.join(ROOT,'zones','pc95.json')))['entries'][164]['rgb']
    pc145=json.load(open(os.path.join(ROOT,'zones','pc95.json')))['entries'][145]['rgb']
    gpcg=pg.evaluate("()=>({p33:S.pal[33],g33:S.palGoalie[33],p42:S.pal[42],g42:S.palGoalie[42],p34:S.pal[34],g34:S.palGoalie[34],p35:S.pal[35],g35:S.palGoalie[35],p41:S.pal[41],g41:S.palGoalie[41],p45:S.pal[45],g45:S.palGoalie[45],g40:S.palGoalie[40],g38:S.palGoalie[38]})")
    ok(gpcg['p33']==[36,36,36] and gpcg['g33']==pc164 and gpcg['p42']!=gpcg['g42'] and gpcg['g42']==pc145
       and gpcg['p34']==[0,0,0] and gpcg['g34']==[0,0,0]
       and gpcg['p35']==gpcg['g35']==PCZ[157] and gpcg['g35']!=PCZ[146]
       and gpcg['p45']==PCZ[162] and gpcg['g45']==PCZ[161] and gpcg['g45']!=gpcg['p45']
       and gpcg['g40']==PCZ[185] and gpcg['g38']==PCZ[163]
       and gpcg['p41']==PCZ[160] and gpcg['g41']==PCZ[148] and gpcg['g41']!=gpcg['p41'],
       '94S gpcguide: player 33 stays blade grey, goalie 33 is PC 164, 42 is PC 145, 34 stays locked black, 35 is arm red 157, goalie 41 is PC 148 (player 41 stays 160) %s'%gpcg)
    gslots=pg.evaluate("()=>{const p=S.palGoalie,o={};for(let i=33;i<=47;i++)o[i]=p[i];return o}")
    ok(len({tuple(gslots[str(i)]) for i in range(33,48)})==15,
       '94S gpcguide goalie team slots 33-47 are unique colours %s'%gslots)

    pg.goto(U+'?game=93G');pg.wait_for_selector('.cell',timeout=30000);pg.select_option('#palmode','snesguide')
    ok(pg.evaluate("()=>S.pal[44]")==P2G['44'],'tagger: 93G with the 94S guide uses the Genesis port')
    pg.goto(U+'?game=95PC');pg.wait_for_selector('.cell',timeout=30000);pg.select_option('#palmode','snesguide')
    sg33=json.load(open(os.path.join(ROOT,'palettes','snes94_guide.json')))['colours']['33']
    sg42=json.load(open(os.path.join(ROOT,'palettes','snes94_guide.json')))['colours']['42']
    pcc=pg.evaluate("()=>({p164:S.pal[164],g164:S.palGoalie[164],p145:S.pal[145],g145:S.palGoalie[145],p148:S.pal[148],g148:S.palGoalie[148],p151:S.pal[151],g151:S.palGoalie[151],p0:S.pal[0],g0:S.palGoalie[0],p146:S.pal[146],g146:S.palGoalie[146],p153:S.pal[153],g153:S.palGoalie[153],p154:S.pal[154],g154:S.palGoalie[154],g155:S.palGoalie[155],g156:S.palGoalie[156],g157:S.palGoalie[157],g158:S.palGoalie[158],g147:S.palGoalie[147],g185:S.palGoalie[185],p161:S.pal[161],g161:S.palGoalie[161],g162:S.palGoalie[162],p45ok:1})")
    MASK=GM['goalie_snes_guide_colours']['colours']['33']
    ok(MASK==[252,252,252] and MASK!=sg33 and pcc['g164']==MASK and pcc['p164']!=pcc['g164'] and pcc['g145']==sg42 and pcc['g0']==[0,0,0]
       and pcc['p146']==pcc['g146']==SGUIDE['35'] and pcc['p145']==SGUIDE['35']
       and pcc['p148']==pcc['g148']==SGUIDE['41']
       and pcc['p151']==pcc['g151']==SGUIDE['42'] and pcc['g151']!=[0,0,0]
       and pcc['p154']==pcc['g154']==SGUIDE['40']
       and all(pcc['g'+str(i)]==SGUIDE['35'] for i in (153,155,156,157,158))
       and pcc['p153']==SGUIDE['40'] and pcc['p153']!=pcc['g153']
       and pcc['g147']!=SGUIDE['35'] and pcc['g185']==SGUIDE['40']
       and pcc['g161']==SGUIDE['45'] and pcc['p161']!=pcc['g161'],
       '95 PC snesguide: 148/151/154 are 41/42/40 on players and goalies, 153 and 155-158 stay 35 on goalies, 0 stays locked 34, 146 is SNES 35 %s'%pcc)

    # ---------- unsaved-work prompt (views, game, beforeunload) ----------
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    ok(pg.evaluate('()=>workDirty()')==False and 'saved' in pg.inner_text('#status').lower(),'a freshly loaded 94G sheet is not unsaved')
    blocked=pg.evaluate("()=>{const e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented}")
    ok(blocked==False,'beforeunload does not block when there is nothing unsaved')
    pg.evaluate("""()=>{const f=S.order[0];S.sel=new Set([f]);const e=T(f);
      e.class={value:'goalie',src:'human',conf:1,reviewed:true};afterEdit();render();paintSel()}""")
    ok(pg.evaluate('()=>workDirty()&&tagsDirty()') and 'unsaved' in pg.inner_text('#status').lower(),
       'editing a tag marks the status unsaved')
    blocked=pg.evaluate("()=>{const e=new Event('beforeunload',{cancelable:true});window.dispatchEvent(e);return e.defaultPrevented}")
    ok(blocked,'beforeunload is armed when the status shows unsaved')
    pg.click('#czbtn');pg.wait_for_timeout(80)
    dlg=pg.evaluate("""()=>({leave:!!document.querySelector('[data-leave]'),open:!$('#modal').hidden,
      title:($('.leave-dialog h2')||{}).textContent,btns:[...document.querySelectorAll('.leave-actions button')].map(b=>b.textContent),
      cz:CZ.open,am:AM.open,game:$('#game').value})""")
    ok(dlg['leave'] and dlg['open'] and dlg['title']=='Unsaved work' and dlg['btns']==['Save',"Don't save",'Cancel']
       and (not dlg['cz']) and (not dlg['am']) and dlg['game']=='94G',
       'switching to Colour Zones with unsaved tags shows Save / Don\'t save / Cancel and stays on the sheet %s'%dlg)
    pg.click('#leave-cancel');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>!CZ.open&&!AM.open&&workDirty()&&$('#game').value==='94G'"),
       'Cancel leaves unsaved work on the sheet')
    # change game
    pg.evaluate("()=>{const s=$('#game');s.value='93G';s.dispatchEvent(new Event('change',{bubbles:true}))}");pg.wait_for_timeout(80)
    ok(pg.evaluate("()=>!$('#modal').hidden&&!!document.querySelector('[data-leave]')&&$('#game').value==='94G'&&S.game==='94G'"),
       'changing game with unsaved work shows the dialog and keeps 94G')
    pg.click('#leave-cancel');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>S.game==='94G'&&$('#game').value==='94G'&&workDirty()"),'Cancel keeps the current game')
    pg.evaluate("()=>{const s=$('#game');s.value='93G';s.dispatchEvent(new Event('change',{bubbles:true}))}");pg.click('#leave-nosave');pg.wait_for_function("()=>S.game==='93G'&&!workDirty()&&S.tags&&S.tags.game==='93G'",timeout=30000)
    ok(pg.evaluate("()=>S.game==='93G'&&!workDirty()"),"Don't save switches game and loads 93G clean")
    # Save, then a view switch proceeds
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("""()=>{const f=S.order[0];S.sel=new Set([f]);const e=T(f);
      e.class={value:'goalie',src:'human',conf:1,reviewed:true};afterEdit();render()}""")
    puts.clear();pg.click('#czbtn');pg.wait_for_selector('[data-leave]')
    # screenshot the dialog
    pg.evaluate('()=>document.activeElement.blur()');pg.mouse.move(5,5);pg.wait_for_timeout(200)
    shot=os.path.join(OUT,'45_unsaved_prompt.png')
    pg.screenshot(path=shot)
    im=Image.open(shot).convert('RGB');W,H=im.size;band=96
    out=Image.new('RGB',(W,H+band),(16,18,24));dr=ImageDraw.Draw(out)
    f1=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
    dr.text((16,8),'Unsaved work  ·  Save / Don\'t save / Cancel',font=f1,fill=(255,230,80))
    dr.text((16,40),'Shown before Back to sheet, Colour Zones, Animation Map, or changing game.',font=f2,fill=(230,230,230))
    dr.text((16,64),'Reload or close still uses the browser leave prompt.',font=f2,fill=(230,230,230))
    out.paste(im,(0,band));out.save(shot)
    pg.click('#leave-save');pg.wait_for_timeout(300)
    ok(pg.evaluate("()=>CZ.open&&!workDirty()") and any(n=='94g.tags.json' for n,_ in puts),
       'Save writes the tags and then opens Colour Zones %s'%[n for n,_ in puts])
    # AM unsaved -> Back to sheet
    pg.click('#ambtn');pg.wait_for_function('()=>AM.loaded',timeout=60000);pg.wait_for_timeout(100)
    pg.evaluate("()=>amLink('94G|spa|SPAskate','93G|spa|SPAskate')")
    ok(pg.evaluate('()=>amDirty()&&workDirty()'),'a new Animation Map link is unsaved')
    pg.keyboard.press('Escape');pg.wait_for_timeout(80)
    ok(pg.evaluate("()=>AM.open&&!$('#modal').hidden&&!!document.querySelector('[data-leave]')"),
       'Esc with unsaved Animation Map work shows the leave dialog and stays in the view')
    pg.click('#leave-cancel');pg.wait_for_timeout(50)
    ok(pg.evaluate("()=>AM.open&&$('#modal').hidden"),'Cancel on the leave dialog keeps Animation Map open')
    pg.click('#ambtn');pg.wait_for_timeout(80)
    ok(pg.evaluate("()=>AM.open&&!$('#modal').hidden&&!!document.querySelector('[data-leave]')"),
       'Back to sheet with unsaved Animation Map work shows the leave dialog')
    pg.click('#leave-nosave');pg.wait_for_timeout(50)
    ok(pg.evaluate('()=>!AM.open')and pg.is_visible('#sheet'),"Don't save on Back to sheet returns to the sheet")
    ok(not errs,'no page errors '+str(errs))
    b.close()
