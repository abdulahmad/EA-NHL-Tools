/* NHL Sprite Tagger v1. Plain JS, no build step. See README.md and docs/DESIGN.md. */
'use strict';
const GAMES={'94G':{tags:'data/94g.tags.json',frames:'frames/94g.frames.json',zones:'zones/genesis94.json',adj:'data/adjacency_94g.json',anims:'data/anims_94g.json',origins:'data/origins_94g.json',czones:'data/94g.zones.json'},
             '95PC':{tags:'data/95pc.tags.json',frames:'frames/95pc.frames.json',zones:'zones/pc95.json',adj:'data/adjacency_95pc.json',anims:'data/anims_95pc.json',origins:'data/origins_95pc.json',only:'data/95pc.exclusives.json'},
             '93G':{tags:'data/93g.tags.json',frames:'frames/93g.frames.json',zones:'zones/genesis94.json',adj:'data/adjacency_93g.json',anims:'data/anims_93g.json',origins:'data/origins_93g.json',czones:'data/93g.zones.json'},
             '94S':{tags:'data/94s.tags.json',frames:'frames/94s.frames.json',zones:'zones/snes94.json',adj:'data/adjacency_94s.json',anims:'data/anims_94s.json',origins:'data/origins_94s.json'}};
const ARROW={N:'\u2191',NE:'\u2197',E:'\u2192',SE:'\u2198',S:'\u2193',SW:'\u2199',W:'\u2190',NW:'\u2196'};
const OLAB={upright:'UPRIGHT',face_down:'FACE DOWN',face_up:'FACE UP',in_between:'IN BETWEEN'};
const CLAB={player:'Player',goalie:'Goalie',exclude:'Excluded'};
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
let S={game:'94G',tags:null,frames:{},zones:null,pal:null,zname:{},adj:null,anims:null,origins:{},sel:new Set(),order:[],last:null,dirty:0,
       layer:'direction',zv:null,sz:null,served:location.protocol.startsWith('http'),fileHandle:null,
       hist:[],histI:-1,saveI:0,sideF:null,play:null,sideW:280};

/* ---------- instant tooltips ---------- */
const tip=$('#tip');
document.addEventListener('mousemove',e=>{
  const t=e.target.closest('[data-tip]');
  if(t&&!t.closest('.cell')){showTip(t.dataset.tip,e)}else if(!e.target.closest('.cell')&&e.target.id!=='zvcanvas'&&!(e.target.id==='czcv'&&typeof CZ!=='undefined'&&CZ.sb))tip.style.display='none';
});
function showTip(txt,e){tip.textContent=txt;tip.style.display='block';
  const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+16,y=e.clientY+18;
  if(x+w>innerWidth-4)x=e.clientX-w-12; if(y+h>innerHeight-4)y=e.clientY-h-12; tip.style.left=x+'px';tip.style.top=y+'px';}

/* ---------- loading ---------- */
async function getJSON(u){const r=await fetch(u,{cache:'no-store'});if(!r.ok)throw new Error(u+' '+r.status);return r.json()}
async function load(game){
  S.game=game;S.sel.clear();S.dirty=0;S.last=null;stopPlay();
  loadCls();
  try{
    const g=GAMES[game];const [t,f,z]=await Promise.all([getJSON(g.tags),getJSON(g.frames),getJSON(g.zones)]);
    S.adj=await getJSON(g.adj).catch(()=>null);
    S.anims=await getJSON(g.anims).catch(()=>null);
    indexAnims();
    const orig=await getJSON(g.origins).catch(()=>null);S.origins=indexOrigins(orig);
    S.cz=g.czones?(await getJSON(g.czones).catch(()=>null)):null;
    // 95 PC: show only the exclusives (no 94G equivalent). The tag file keeps every frame; the rest are just hidden.
    const only=g.only?await getJSON(g.only).catch(()=>null):null;S.only=only&&Array.isArray(only.frames)?new Set(only.frames.map(String)):null;S.onlyInfo=only;
    setData(t,f,z);
  }catch(err){status('<b>Could not load the files ('+err.message+').</b> Start <b>serve.py</b> (or serve.cmd on Windows) and open http://127.0.0.1:8765/ , or use <b>Open files</b>.');}
}
function setData(t,f,z){
  if(typeof CZ!=='undefined'&&CZ.sb){CZ.sb=false;CZ.open=false;$('#czview').hidden=true;document.body.classList.remove('cz','sbcz')}
  S.tags=t;S.zones=z;S.frames={};
  for(const[k,v]of Object.entries(f.frames)){const b=atob(v.b64),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);S.frames[k]={w:v.w,h:v.h,px:a}}
  S.zname={};for(const e of z.entries)S.zname[e.index]=e;
  if(typeof applyZoneNames==='function')applyZoneNames();
  if(!S.palPicked)$('#palmode').value=z.game==='95PC'?'pcguide':z.game==='94S'?'snesguide':'abdulgen';if(palAvail($('#palmode').value))$('#palmode').value='groups';setPal();
  S.tr=z.transparent;
  // Baseline text of the tag file as loaded: Save only rewrites it when a tag really changed (never just reformats it).
  S.savedTags=JSON.stringify(t,null,1)+'\n';
  const g=GAMES[S.game]||{};if(g.czones&&!(S.cz&&S.cz.format==='nhl-sprite-colour-zones'))S.cz=czEmpty(S.game,t.frame_base);if(!g.czones)S.cz=null;
  S.savedCz=S.cz?czText(S.cz):null;czReset();
  if(typeof sbReload==='function')sbReload();
  $('#czbtn').disabled=!g.czones;$('#czbtn').dataset.tip=g.czones?CZBTN_TIP:'Colour Zones is for the Genesis sets (94G, 93G) for now. SNES and PC come later.';
  // Region layers (the old shoulder_patch / gloves sub-zone experiment) are hidden. Their data stays in the tag file untouched.
  const L=$('#layer');L.innerHTML='';
  for(const[k,v]of Object.entries(S.tags.layers)){if(v.status==='planned'||v.kind==='region')continue;const o=document.createElement('option');o.value=k;o.textContent=k;L.appendChild(o)}
  if(!S.tags.layers[S.layer]||S.tags.layers[S.layer].kind==='region')S.layer='direction';L.value=S.layer;
  buildFilter();resetHist();
  if(CZ.open&&!(GAMES[S.game]&&GAMES[S.game].czones))czClose();else if(CZ.open)czBtn();
  render();updateSide();
  if(typeof AM!=='undefined'&&AM.open&&AM.loaded){amFollowSheetGame();amSyncPal();amRender()}
}

const GROUPC={outline:[0,0,0],skin:[255,200,160],arm:[255,140,0],yoke:[255,235,0],jersey:[70,130,255],pants:[190,60,255],socks:[0,215,255],
  helmet:[255,255,255],crest:[150,150,255],shadow:[120,120,120],equipment:[215,170,95],trim:[255,140,0],extra:[255,255,255],'rink/other':[160,160,160],transparent:[128,128,128]};
const XP={};
async function loadPalettes(){
  const g=async u=>{try{return await getJSON(u)}catch(e){return null}};
  const [g94,pc95,map,gz,abdul,gpc]=await Promise.all([
    g('palettes/teams_94g.json'),g('palettes/teams_95pc.json'),g('palettes/pc_to_genesis_map.json'),
    g('zones/genesis94.json'),g('palettes/abdul_genesis_fight_psd.json'),g('palettes/unique_pc_to_genesis.json')]);
  XP.g94=g94;XP.pc95=pc95;XP.map=map;XP.gz=gz;
  const idx=j=>{const o={};if(j&&j.colours)for(const[k,v]of Object.entries(j.colours))o[k]=v;return o};
  XP.abdulgen=idx(abdul);XP.gpcguide=idx(gpc);
  // cross-system guide palettes (scripts/build_snes_guide.py, build_palette_ports.py): per target system
  const [sg,a2s,p2s,s2g,s2p,pz,zmap,objpal,locked,gmap]=await Promise.all(['palettes/snes94_guide.json','palettes/port_abdulgen_to_94s.json','palettes/port_pcguide_to_94s.json',
    'palettes/port_snesguide_to_94g.json','palettes/port_snesguide_to_95pc.json','zones/pc95.json','palettes/zone_map.json','palettes/object_palettes.json','palettes/locked_stock.json','palettes/goalie_pc_snes_map.json'].map(g));
  XP.zmap=zmap;XP.objpal=objpal;XP.locked=locked;XP.goalieMap=gmap||null;
  const pcg={};if(pz)for(const e of pz.entries)pcg[e.index]=e.rgb;
  const viaPC=src=>{const o={};if(XP.map)XP.map.map.forEach((v,i)=>{if(v>=0&&src[v])o[i]=src[v]});return o};
  // XPAL[mode][system] = {index: rgb}; system G = Genesis values (94G, 93G), S = 94S, P = 95 PC
  XP.xpal={abdulgen:{G:XP.abdulgen,S:idx(a2s),P:viaPC(XP.abdulgen)},gpcguide:{G:XP.gpcguide,S:idx(p2s),P:pcg},
    snesguide:{G:idx(s2g),S:idx(sg),P:idx(s2p)}};
  const znames=await g('data/colour_zone_map.json');XP.zoneNames=(znames&&znames.names)||null;
}
function sysOf(game){return game==='94S'?'S':game==='95PC'?'P':'G'}
const GENMODES=['gguide','gteam','abdulgen','gpcguide'];
function palAvail(mode){
  if(S.game!=='95PC'&&(mode==='pcguide'||mode==='pcteam'))return 'Not for '+S.game+' frames: one Genesis (or SNES) zone stands for several PC zones, so there is no '+S.game+' -> PC colour map';
  if(mode==='gteam'&&!XP.g94)return 'palettes/teams_94g.json is missing (run scripts/team_palettes.py)';
  if(mode==='pcteam'&&!XP.pc95)return 'palettes/teams_95pc.json is missing (run scripts/team_palettes.py)';
  if(mode==='abdulgen'&&!Object.keys(XP.abdulgen||{}).length)return 'palettes/abdul_genesis_fight_psd.json is missing';
  if(mode==='gpcguide'&&!Object.keys(XP.gpcguide||{}).length)return 'palettes/unique_pc_to_genesis.json is missing';
  if(mode==='snesguide'&&!Object.keys((XP.xpal&&XP.xpal.snesguide.S)||{}).length)return 'palettes/snes94_guide.json is missing (run scripts/build_snes_guide.py)';
  if(S.game==='95PC'&&GENMODES.includes(mode)&&!(XP.map&&(mode==='abdulgen'||mode==='gpcguide'||XP.gz)))return 'PC to Genesis map missing';
  return '';
}
// Shared builder for the sheet and the Animation Map. base is that game's zone-view colours.
// Cross-system ports use XP.xpal, pc_to_genesis_map, or zone_map.json (snes_to_genesis). Unmapped
// indices keep the base colour. A 95 PC team / PC guide palette has no map onto 94G / 93G / 94S.
function genesisRamp(mode, team, side){
  const gp={};
  if(mode==='gguide'||mode==='gteam'){if(XP.gz)for(const e of XP.gz.entries)gp[e.index]=e.rgb}
  if(mode==='abdulgen')Object.assign(gp,XP.abdulgen);
  if(mode==='gpcguide')Object.assign(gp,XP.gpcguide);
  if(mode==='gteam'&&XP.g94&&XP.g94.teams[team]){const t=XP.g94.teams[team][side];if(t)for(let k=1;k<16;k++)gp[32+k]=t[k]}
  return gp;
}
function palTip(mode){
  if(mode==='gteam')return 'A team\'s 94G jersey palette, as the native C port loads it (home = CRAM line 2, away = line 3). 94G and 93G use it directly. 95 PC is ported through the PC to Genesis zone map. 94S is ported through palettes/zone_map.json (snes_to_genesis plus snes_from_genesis_role_map for confirmed roles 33/36/40/45). SNES 42 (middle stripe / bottom sock) stays unmapped because Genesis colour C is already the yoke (SNES 38), so that index keeps the 94S zone-view colour.';
  if(mode==='pcteam')return 'A team\'s 95 PC jersey palette (HOMEPALS / AWAYPALS). 95 PC frames only: there is no cross-system map onto 94G, 93G or 94S (one Genesis zone stands for several PC zones), so those columns keep their zone-view colours.';
  if(mode==='pcguide')return 'Abdul\'s unique 95 PC guide palette. 95 PC frames only: there is no cross-system map onto 94G, 93G or 94S (one Genesis zone stands for several PC zones), so those columns keep their zone-view colours.';
  if(mode==='native')return 'Each game uses its own zone-view colours (unique per that system\'s index). No cross-system port.';
  const o=$('#palmode option[value="'+mode+'"]');return (o&&o.dataset.tip)||'';
}
function applyObjectPal(game, pal){
  const G=XP.objpal&&XP.objpal.games&&XP.objpal.games[game];
  const C=G&&G.colours;if(C){
    for(const k in C){const i=+k;if(game!=='95PC'&&(i===0||(i>=32&&i<=47)))continue;pal[i]=C[k]}
  }
  // Stock / locked colours (never change per team) always override the chosen guide or team port.
  const L=XP.locked&&XP.locked.games&&XP.locked.games[game];
  const LC=L&&L.colours;if(LC)for(const k in LC)pal[+k]=LC[k];
  return pal;
}
function spaIsGoalie(name, alias){
  const n=alias||name||'';
  if(n==='SPAglide'||n==='SPAglideback'||n==='SPAgetcup'||n==='SPAgvcup')return false;
  return n.indexOf('SPAg')===0||n.indexOf('SPAgoalie')===0;
}
function goalieFrameSet(anims){
  const s=new Set();
  for(const an of (anims&&anims.anims)||[]){
    if(!spaIsGoalie(an.name,an.alias))continue;
    for(const seq of Object.values(an.dirs||{}))for(const f of seq.f||[])s.add(+f);
  }
  return s;
}
function isGoalieFrame(game,f,tags,goalieSet){
  const F=tags&&tags.frames;const e=F&&(F[f]||F[String(f)]);
  const c=e&&e.class&&e.class.value;
  if(c==='goalie')return true;
  if(c==='player'||c==='exclude')return false;
  return !!(goalieSet&&goalieSet.has(+f));
}
// Confirmed 95 PC <-> 94S goalie maps (palettes/goalie_pc_snes_map.json). Goalie frames only;
// only gpcguide on 94S and snesguide on 95 PC. Locked colours still win in applyObjectPal.
function applyGoaliePcSnesMap(game, mode, pal){
  const M=XP.goalieMap,map=M&&M.pc_to_snes;if(!map)return pal;
  // Goalie frames only: SNES 33 is the skate blade on players (dark grey) but the mask / pads on goalies,
  // where the games use a lighter colour. goalie_snes_guide_colours replaces the guide colour of that slot.
  const GC=(M.goalie_snes_guide_colours&&M.goalie_snes_guide_colours.colours)||{};
  if(game==='94S'&&mode==='snesguide')for(const[k,c]of Object.entries(GC))pal[+k]=c;
  if(game==='94S'&&mode==='gpcguide'){
    const src=(XP.xpal&&XP.xpal.gpcguide&&XP.xpal.gpcguide.P)||{};
    const prim=M.snes_primary||{},done=new Set();
    for(const[pc,snes]of Object.entries(map)){
      if(+snes===34||done.has(+snes))continue; // locked black; do not take a many-to-one arm-stripe colour
      done.add(+snes); // two PC zones can share a slot (145 and 188 on 42): snes_primary says which one supplies it
      const from=prim[snes]!=null?prim[snes]:pc,c=src[+from];if(c)pal[+snes]=c;
    }
  }else if(game==='95PC'&&mode==='snesguide'){
    const src=(XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{};
    for(const[pc,snes]of Object.entries(map)){const c=GC[+snes]||src[+snes];if(c)pal[+pc]=c}
  }
  return pal;
}
function buildPal(game, mode, team, side, base, zoneEntries, forGoalie){
  if(mode==='groups'){
    const pal=new Array(256).fill([90,90,90]);
    const byG={};for(const e of zoneEntries||[])(byG[e.group]=byG[e.group]||[]).push(e.index);
    for(const e of zoneEntries||[]){const g=byG[e.group],k=g.indexOf(e.index),n=g.length,c=GROUPC[e.group]||[160,160,160];const f=n>1?1-0.55*k/(n-1):1;
      pal[e.index]=e.group==='outline'?c:c.map(x=>Math.round(x*f))}
    return applyObjectPal(game, pal);
  }
  const pal=(base&&base.slice())||new Array(256).fill([90,90,90]);
  if(mode&&mode!=='native'){
    if(mode==='snesguide'||mode==='abdulgen'||mode==='gpcguide'){
      const P=(XP.xpal&&XP.xpal[mode]&&XP.xpal[mode][sysOf(game)])||{};
      for(const k in P)pal[k]=P[k];
    }else if(mode==='pcteam'){
      if(game==='95PC'&&XP.pc95&&XP.pc95.teams[team]){const t=XP.pc95.teams[team][side];if(t)for(let i=0;i<255;i++)if(t[i])pal[i]=t[i]}
    }else if(GENMODES.includes(mode)){
      const gp=genesisRamp(mode, team, side);
      if(game==='95PC'&&XP.map)XP.map.map.forEach((v,i)=>{if(v>=0&&gp[v])pal[i]=gp[v]});
      else if(game==='94S'){const M=(XP.zmap&&XP.zmap.snes_to_genesis)||{};for(const[k,e]of Object.entries(M)){const gen=e&&e.genesis;if(gen!=null&&gp[gen])pal[k]=gp[gen]}const R=(XP.zmap&&XP.zmap.snes_from_genesis_role_map)||{};for(const[k,e]of Object.entries(R)){if(k==='note')continue;const gen=e&&e.genesis;if(gen!=null&&gp[gen])pal[k]=gp[gen]}}
      else{for(const k in gp)pal[k]=gp[k]}
    }
  }
  if(forGoalie)applyGoaliePcSnesMap(game, mode, pal);
  return applyObjectPal(game, pal);
}
function framePal(f){
  return (S.palGoalie&&isGoalieFrame(S.game,f,S.tags,S.goalieFrames))?S.palGoalie:S.pal;
}
function setPal(){
  const mode=$('#palmode').value;
  $$('#palmode option').forEach(o=>{const why=palAvail(o.value);o.disabled=!!why;o.title=why||palTip(o.value)});
  if($('#ampal'))$$('#ampal option').forEach(o=>{o.title=palTip(o.value);if(o.dataset)o.dataset.tip=palTip(o.value)});
  const team=mode==='gteam'||mode==='pcteam';$('#team').hidden=$('#side').hidden=!team;
  if(team){const T=(mode==='gteam'?XP.g94:XP.pc95).teams;const cur=$('#team').value;const ks=Object.keys(T);
    if($('#team').dataset.kind!==mode){$('#team').innerHTML=ks.map(k=>'<option>'+k+'</option>').join('');$('#team').dataset.kind=mode;$('#team').value=ks.includes(cur)?cur:(ks.includes('TOR')?'TOR':ks[0])}}
  const own=(S.zones&&S.zones.entries)||[];
  const base=new Array(256).fill([90,90,90]);for(const e of own)base[e.index]=e.rgb;
  S.pal=buildPal(S.game, mode, $('#team').value, $('#side').value, base, own);
  S.palGoalie=buildPal(S.game, mode, $('#team').value, $('#side').value, base, own, true);
}
/* ---------- tag helpers ---------- */
function T(f){return S.tags.frames[f]}
function layerVal(f,layer=S.layer){
  const e=T(f);const L=S.tags.layers[layer];
  if(L.kind==='region'){const r=e.regions||{};const subs=L.subzones||Object.keys(S.tags.subzones);
    const have=subs.filter(s=>r[s]);if(!have.length)return {value:null,src:'none'};
    const rev=have.every(s=>r[s].reviewed||r[s].src==='human');const conf=Math.min(...have.map(s=>r[s].conf??1));
    return {value:have.map(s=>s.replace(/^.*_/,'')).join('+'),src:rev?'human':'auto',reviewed:rev,conf}}
  return e[layer]||{value:null,src:'none'};
}
function isRev(t){return t&&(t.src==='human'||t.reviewed)}
function label(layer,v){if(v==null)return '?';if(layer==='direction')return (ARROW[v]||'')+' '+v;if(layer==='orientation')return OLAB[v]||v;if(layer==='class')return CLAB[v]||String(v);return String(v).toUpperCase()}
function buildFilter(){
  const F=$('#vfilter');const L=S.tags.layers[S.layer];F.innerHTML='';
  const opts=[['all','All'],['untagged','Untagged (no value)'],['auto','Not reviewed yet'],['amb','Ambiguous / guessed'],['low','Low confidence (< 0.5)'],['rev','Reviewed'],['dirq','Direction: questionable']];
  if(L.values)for(const v of L.values)opts.push(['v:'+v,'= '+label(S.layer,v)]);
  for(const[v,t]of opts){const o=document.createElement('option');o.value=v;o.textContent=t;F.appendChild(o)}
  // tag buttons, in labelled groups that wrap as wholes (never split internally)
  const B=$('#tagbar');B.innerHTML='';
  const grp=(title)=>{
    const g=document.createElement('span');g.className='grp';
    const h=document.createElement('b');h.textContent=title;g.appendChild(h);
    const c=document.createElement('span');c.className='ctl';g.appendChild(c);
    B.appendChild(g);return c};
  const btn=(parent,text,tip,fn,cls)=>{
    const b=document.createElement('button');if(cls)b.className=cls;b.textContent=text;
    if(tip)b.dataset.tip=tip;if(fn)b.onclick=fn;parent.appendChild(b);return b};

  const classCtl=grp('Class');
  [['player','Player'],['goalie','Goalie'],['exclude','Excluded']].forEach(([v,lab])=>{
    btn(classCtl,lab,'Set class = '+lab+' on the selected frames (reviewed; rebuilds will keep this)',()=>setClass(v),'val')});

  const vals=L.kind==='region'||S.layer==='class'?[]:L.values||[];
  if(S.layer==='direction'&&vals.length){
    const dirCtl=grp('Direction');
    const compass=document.createElement('div');compass.className='compass';compass.setAttribute('role','group');compass.setAttribute('aria-label','Direction');
    // 3x3 body-facing compass; the centre is a spacer so the eight directions never wrap.
    const cells=['NW','N','NE','W',null,'E','SW','S','SE'];
    cells.forEach(v=>{
      if(!v){const mid=document.createElement('span');mid.className='compass-mid';mid.setAttribute('aria-hidden','true');compass.appendChild(mid);return}
      const i=vals.indexOf(v);
      const b=document.createElement('button');b.className='val';b.dataset.dir=v;
      b.innerHTML='<span class="arr">'+(ARROW[v]||'')+'</span><span class="dlab">'+v+'</span>';
      b.setAttribute('aria-label',v);
      b.dataset.tip='Set direction = '+(ARROW[v]?ARROW[v]+' ':'')+v+' on the selected frames'+(i>=0?' (key '+(i+1)+')':'');
      b.onclick=()=>setVal(v);
      compass.appendChild(b);
    });
    dirCtl.appendChild(compass);
  }else if(vals.length){
    const title=S.layer==='orientation'?'Orientation':('Set '+S.layer);
    const ctl=grp(title);
    vals.forEach((v,i)=>btn(ctl,label(S.layer,v),'Set '+S.layer+' = '+v+' on the selected frames (key '+(i+1)+')',()=>setVal(v),'val'));
  }

  const act=grp('Actions');
  const qb=btn(act,'Questionable','Toggle a questionable flag on the direction of the selected frames. Does not change the direction value or the reviewed state.',toggleQ);
  qb.id='qbtn';
  if(L.kind==='region')btn(act,'Swap L \u21C4 R','Swap the _L and _R sub-zones on the selected frames',swapLR);
  btn(act,'Accept as correct','Mark the selected frames reviewed and keep their value (Enter)',accept);
  btn(act,'Clear value','Remove the value on the selected frames (shows as untagged)',()=>setVal(null));
  btn(act,'Select all shown','Select every frame in the current view (Ctrl+A)',()=>{S.order.forEach(f=>S.sel.add(f));paintSel()});
  btn(act,'Zoom frame','Open the selected (or first) frame big, for pixel work (Z or double-click)',()=>openZoom([...S.sel][0]||S.order[0]));
}
function shown(f){
  const e=T(f);if(!$$('.cls').some(c=>c.checked&&c.value===e.class.value))return false;
  if(S.tags.layers[S.layer].kind!=='region'&&S.layer!=='class'&&!e[S.layer]&&e.class.value==='exclude')return false;
  const t=layerVal(f),fv=$('#vfilter').value;
  if(fv==='all')return true;if(fv==='dirq')return !!T(f).dir_questionable;if(fv==='untagged')return t.value==null;if(fv==='auto')return !isRev(t);
  if(fv==='amb')return !isRev(t)&&['ambiguous','model','shape'].includes(t.src)&&(t.candidates||t.src!=='shape'||t.value==null);
  if(fv==='low')return !isRev(t)&&(t.conf??0)<0.5;if(fv==='rev')return isRev(t);
  if(fv.startsWith('v:'))return t.value===fv.slice(2);return true;
}

/* ---------- drawing ---------- */
function drawFrame(cv,f,scale,opt={}){
  const fr=S.frames[f];cv.width=fr.w;cv.height=fr.h;cv.style.width=fr.w*scale+'px';cv.style.height=fr.h*scale+'px';
  const ctx=cv.getContext('2d');const im=ctx.createImageData(fr.w,fr.h);const d=im.data;
  const reg=opt.regions||{};const subs=Object.keys(reg);
  const masks=subs.map(s=>decodeRuns(reg[s].runs,fr.w*fr.h));
  for(let i=0;i<fr.px.length;i++){const v=fr.px[i];let c;
    if(v===S.tr){d[i*4+3]=0;continue}
    c=framePal(f)[v];let a=255;
    if(opt.dim&&!opt.dim.has(v)){c=[c[0]*.25+20,c[1]*.25+20,c[2]*.25+20]}
    for(let k=0;k<subs.length;k++)if(masks[k][i]){const sc=(S.tags.subzones[subs[k]]||{}).rgb||[255,255,255];
      c=sc}
    d[i*4]=c[0];d[i*4+1]=c[1];d[i*4+2]=c[2];d[i*4+3]=a}
  ctx.putImageData(im,0,0);
}
function decodeRuns(runs,n){const m=new Uint8Array(n);for(const[a,l]of runs||[])m.fill(1,a,a+l);return m}
function encodeRuns(m){const r=[];let i=0;while(i<m.length){if(m[i]){let j=i;while(j<m.length&&m[j])j++;r.push([i,j-i]);i=j}else i++}return r}
function render(){
  const sheet=$('#sheet');sheet.innerHTML='';const sc=+$('#zoom').value;$('#zoomv').textContent=sc+'x';
  let fs=setFrames().map(Number).sort((a,b)=>a-b).filter(shown);
  const L=S.tags.layers[S.layer];const grp=$('#groupby').checked;
  if(grp){const key=f=>{const v=layerVal(f).value;return v==null?'~':(L.values?String(L.values.indexOf(v)).padStart(3,'0'):v)};fs.sort((a,b)=>key(a)<key(b)?-1:key(a)>key(b)?1:a-b)}
  S.order=fs;let prev=undefined;const showReg=L.kind==='region';
  const counts={};fs.forEach(f=>{const v=layerVal(f).value;counts[v]=(counts[v]||0)+1});
  for(const f of fs){
    const t=layerVal(f);
    if(grp&&t.value!==prev){const h=document.createElement('div');h.className='ghead';h.textContent=(t.value==null?'Untagged':label(S.layer,t.value))+'  ('+counts[t.value]+')';sheet.appendChild(h);prev=t.value}
    const c=document.createElement('div');c.className='cell'+(S.sel.has(f)?' sel':'');c.dataset.f=f;
    const cv=document.createElement('canvas');drawFrame(cv,f,sc,showReg?{regions:T(f).regions}:{});c.appendChild(cv);
    const n=document.createElement('div');n.className='fn';n.textContent='#'+f;c.appendChild(n);
    const b=document.createElement('div');b.className='badge '+(isRev(t)?'rev':t.value==null?'none':(['ambiguous','model'].includes(t.src)||t.conf<0.5)?'amb':'auto');
    b.textContent=label(S.layer,t.value)+(isRev(t)?' \u2714':(t.value!=null&&t.conf<0.5)?' ?':'');c.appendChild(b);
    if(T(f).dir_questionable){const q=document.createElement('div');q.className='badge q';q.textContent='?  dir';q.dataset.tip='Direction flagged as questionable (value and reviewed state are unchanged)';c.appendChild(q)}
    sheet.appendChild(c);
  }
  status();
  if(typeof SB!=='undefined'&&SB.open&&SB.auto)sbSetList(SB.list[SB.i]);
  if(CZ.open){CZ.ver++;czSetFrames();czPanel()}   // Colour Zones follows Show / Filter / Layer / Colours live
}
// frames of the current set: every tagged frame, or for 95 PC only the exclusives (data/95pc.exclusives.json)
function setFrames(){const ks=Object.keys(S.tags.frames);return S.only?ks.filter(k=>S.only.has(k)):ks}
function status(msg){
  if(msg){$('#status').innerHTML=msg;return}
  const ks=setFrames(),all=ks.length;const rv=ks.filter(f=>isRev(layerVal(f))).length;
  $('#status').innerHTML='<b>'+S.game+'</b>'+(S.only?' exclusives':'')+' \u2022 showing <b>'+S.order.length+'</b> of '+all+' frames'+(S.only?' <span data-tip="'+esc((S.onlyInfo&&S.onlyInfo.criterion)||'')+'">(only the '+all+' with no 94G equivalent; the other '+(Object.keys(S.tags.frames).length-all)+' are hidden, their tags stay in the file)</span>':'')+' \u2022 selected <b>'+S.sel.size+'</b> \u2022 '+S.layer+' reviewed '+rv+'/'+all+
   ' \u2022 badge: dashed = auto, <span style="color:#5ab4ff">blue dashed = ambiguous / low confidence</span>, white = reviewed \u2714 \u2022 '+unsavedStatusHTML();
}
function paintSel(){$$('.cell').forEach(c=>c.classList.toggle('sel',S.sel.has(+c.dataset.f)));status();syncQBtn();updateSide()}

/* ---------- editing ---------- */
function setVal(v){
  if(!S.sel.size)return status('<b>Select frames first</b> (click, Shift+click, Ctrl+click or drag a box).');
  for(const f of S.sel){const e=T(f);const old=e[S.layer];
    e[S.layer]={value:v,src:'human',conf:1,reviewed:true};if(old&&old.src!=='human')e[S.layer].auto={value:old.value,src:old.src,conf:old.conf};}
  afterEdit();pruneHiddenSel();render();updateSide();if(!$('#zoomview').hidden)drawZoom();
}
function setClass(v){
  if(!S.sel.size)return status('<b>Select frames first</b> (click, Shift+click, Ctrl+click or drag a box).');
  for(const f of S.sel){const e=T(f);const old=e.class;
    e.class={value:v,src:'human',conf:1,reviewed:true};if(old&&old.src!=='human')e.class.auto={value:old.value,src:old.src,conf:old.conf,why:old.why};}
  afterEdit();pruneHiddenSel();render();updateSide();if(!$('#zoomview').hidden)drawZoom();
}
function accept(){
  for(const f of S.sel){const e=T(f);const L=S.tags.layers[S.layer];
    if(L.kind==='region'){for(const s of L.subzones||[])if(e.regions&&e.regions[s])e.regions[s].reviewed=true}
    else if(e[S.layer])e[S.layer].reviewed=true}
  afterEdit();render();updateSide();if(!$('#zoomview').hidden)drawZoom();
}
function swapLR(){
  for(const f of S.sel){const r=T(f).regions;if(!r)continue;const ks=Object.keys(r);
    const n={};for(const k of ks){const k2=k.endsWith('_L')?k.slice(0,-2)+'_R':k.endsWith('_R')?k.slice(0,-2)+'_L':k;n[k2]={...r[k],src:'human',reviewed:true,conf:1}}
    T(f).regions=n}
  afterEdit();render();updateSide();
}
const CZBTN_TIP='Colour Zones: highlight palette zones across many sprites (zoom to 48x), name what is inside each zone, and label pixels (Genesis)';
// Unsaved work: tags (S.dirty / saved text), Colour Zones, and the Animation Map.
function tagsDirty(){return !!(S.dirty||(S.tags&&S.savedTags&&(JSON.stringify(S.tags,null,1)+'\n')!==S.savedTags))}
function czDirty(){if(typeof CZ!=='undefined'&&CZ.sb)return false;return !!(S.cz&&S.savedCz!=null&&typeof czText==='function'&&czText(S.cz)!==S.savedCz)}
function workDirty(){return tagsDirty()||czDirty()||(typeof amDirty==='function'&&amDirty())||(typeof sbDirty==='function'&&sbDirty())||(typeof cmDirty==='function'&&cmDirty())}
function unsavedWhat(){const a=[];if(tagsDirty())a.push('tags');if(czDirty())a.push('Colour Zones');if(typeof amDirty==='function'&&amDirty())a.push('Animation Map');if(typeof sbDirty==='function'&&sbDirty())a.push('Sub-zones');if(typeof cmDirty==='function'&&cmDirty())a.push('Colour map');return a}
function unsavedStatusHTML(){
  if(!workDirty())return 'saved';
  if(S.dirty&&!czDirty()&&!(typeof amDirty==='function'&&amDirty())&&!(typeof sbDirty==='function'&&sbDirty())&&!(typeof cmDirty==='function'&&cmDirty()))return '<b style="color:#f0b429">'+S.dirty+' unsaved change(s)</b>';
  return '<b style="color:#f0b429">unsaved</b> ('+esc(unsavedWhat().join(', '))+')'}
function closeLeaveDialog(how){
  const go=S.leaveGo;S.leaveGo=null;
  if(!$('#modal').hidden)$('#modal').hidden=true;
  return go}
async function finishLeave(how){
  const go=S.leaveGo;
  if(how==='cancel'||!go){closeLeaveDialog();return}
  if(how==='save'){closeLeaveDialog();await save();if(workDirty())return;go();return}
  closeLeaveDialog();go()}
function askLeave(go){
  if(!workDirty()){go();return}
  if(S.leaveGo)return;
  S.leaveGo=go;
  const what=unsavedWhat();
  const list=what.length?what.join(', '):'edits';
  modal('<div class="leave-dialog" data-leave="1"><h2>Unsaved work</h2><p>You have unsaved changes ('+esc(list)+'). Save before leaving this view or switching game?</p>'+
    '<div class="leave-actions"><button type="button" id="leave-save" class="on">Save</button>'+
    '<button type="button" id="leave-nosave">Don\'t save</button>'+
    '<button type="button" id="leave-cancel">Cancel</button></div></div>');
  $('#leave-save').onclick=()=>finishLeave('save');
  $('#leave-nosave').onclick=()=>finishLeave('discard');
  $('#leave-cancel').onclick=()=>finishLeave('cancel')}
function leaveModalKey(e){
  if(!S.leaveGo||$('#modal').hidden)return false;
  if(e.key==='Escape'){e.preventDefault();finishLeave('cancel');return true}
  if(e.key==='Enter'&&e.target&&e.target.id!=='leave-nosave'&&e.target.id!=='leave-cancel'){e.preventDefault();finishLeave('save');return true}
  return false}
function requestView(which){
  const cmOn=typeof CM!=='undefined'&&CM.open;
  if(which==='am'&&typeof AM!=='undefined'&&AM.open)return;
  if(which==='cz'&&typeof CZ!=='undefined'&&CZ.open)return;
  if(which==='sb'&&typeof SB!=='undefined'&&SB.open)return;
  if(which==='cm'&&cmOn)return;
  if(which==='sheet'&&!(typeof AM!=='undefined'&&AM.open)&&!(typeof CZ!=='undefined'&&CZ.open)&&!(typeof SB!=='undefined'&&SB.open)&&!cmOn)return;
  askLeave(()=>{
    const closeCm=()=>{if(typeof CM!=='undefined'&&CM.open)cmClose()};
    if(which==='sheet'){if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof CZ!=='undefined'&&CZ.open)czClose();if(typeof SB!=='undefined'&&SB.open)sbClose();closeCm();return}
    if(which==='cm'){if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof CZ!=='undefined'&&CZ.open)czClose();if(typeof SB!=='undefined'&&SB.open)sbClose();cmOpen();return}
    if(which==='sb'){if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof CZ!=='undefined'&&CZ.open)czClose();closeCm();sbOpen();return}
    if(which==='am'){if(typeof CZ!=='undefined'&&CZ.open)czClose();if(typeof SB!=='undefined'&&SB.open)sbClose();closeCm();amOpen();return}
    if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof SB!=='undefined'&&SB.open)sbClose();closeCm();czOpen()})}
// Save writes only the files that changed: data/<game>.tags.json and/or data/<game>.zones.json.
async function save(){
  const g=GAMES[S.game];const jobs=[];
  const ttxt=JSON.stringify(S.tags,null,1)+'\n';if(ttxt!==S.savedTags)jobs.push({name:g.tags.split('/').pop(),txt:ttxt,k:'savedTags'});
  if(typeof sbSyncCz==='function')sbSyncCz();
  if(S.cz&&g.czones&&!(typeof CZ!=='undefined'&&CZ.sb)){const ctxt=czText(S.cz);if(ctxt!==S.savedCz)jobs.push({name:g.czones.split('/').pop(),txt:ctxt,k:'savedCz'})}
  if(typeof SB!=='undefined'&&SB.appr&&SB.game===S.game){const btxt=sbText(SB.appr);if(btxt!==SB.saved)jobs.push({name:sbFile(),txt:btxt,k:'sbSaved'})}
  if(typeof AM!=='undefined'&&AM.map){const atxt=amText();if(atxt!==S.amSaved)jobs.push({name:AM_FILE,txt:atxt,k:'amSaved'})}
  if(typeof CM!=='undefined'&&CM.map){const mtxt=cmText();if(mtxt!==CM.saved)jobs.push({name:CM_FILE,txt:mtxt,k:'cmSaved'})}
  const done=()=>{S.saveI=S.histI;S.dirty=0;updHistBtns();status();if(typeof AM!=='undefined'&&AM.open)amInfo()};
  if(!jobs.length){done();status('<b>Nothing to save:</b> no tag, zone, animation-map or colour-map changes since the last save.');return}
  if(S.served){try{for(const j of jobs){const r=await fetch('save/data/'+j.name,{method:'PUT',body:j.txt});if(!r.ok)throw new Error(r.status);S[j.k]=j.txt;if(j.k==='sbSaved')SB.saved=j.txt;if(j.k==='cmSaved')CM.saved=j.txt}
    done();status('<b>Saved '+jobs.map(j=>'data/'+j.name).join(' and ')+'.</b> Commit with git when you are happy.');return}catch(e){}}
  if(window.showSaveFilePicker){try{S.fileHandles=S.fileHandles||{};
    for(const j of jobs){const h=S.fileHandles[j.name]||await showSaveFilePicker({suggestedName:j.name,types:[{description:'JSON',accept:{'application/json':['.json']}}]});
      const w=await h.createWritable();await w.write(j.txt);await w.close();S.fileHandles[j.name]=h;S[j.k]=j.txt;if(j.k==='sbSaved')SB.saved=j.txt;if(j.k==='cmSaved')CM.saved=j.txt}
    done();status('<b>Saved '+jobs.map(j=>j.name).join(' and ')+'.</b>');return}catch(e){if(e.name==='AbortError')return}}
  for(const j of jobs)dl(j.name,j.txt);
}
function dl(name,txt){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'application/json'}));a.download=name;a.click()}
function download(){dl(GAMES[S.game].tags.split('/').pop(),JSON.stringify(S.tags,null,1)+'\n')}

/* ---------- selection: click / shift / ctrl / drag box ---------- */
const wrap=$('#sheetwrap'),band=$('#band');let drag=null;
wrap.addEventListener('mousedown',e=>{
  if(e.button!==0)return;const c=e.target.closest('.cell');
  if(c){const f=+c.dataset.f;
    if(e.shiftKey&&S.last!=null){const i=S.order.indexOf(S.last),j=S.order.indexOf(f);for(let k=Math.min(i,j);k<=Math.max(i,j);k++)S.sel.add(S.order[k])}
    else if(e.ctrlKey||e.metaKey){S.sel.has(f)?S.sel.delete(f):S.sel.add(f)}
    else{S.sel.clear();S.sel.add(f)}
    S.last=f;paintSel();return}
  const r=wrap.getBoundingClientRect();drag={x:e.clientX-r.left,y:e.clientY-r.top+wrap.scrollTop,add:e.ctrlKey||e.shiftKey};
  if(!drag.add)S.sel.clear();
});
addEventListener('mousemove',e=>{
  if(drag){const r=wrap.getBoundingClientRect();const x=e.clientX-r.left,y=e.clientY-r.top;
    const x0=Math.min(x,drag.x),y0=Math.min(y,drag.y),x1=Math.max(x,drag.x),y1=Math.max(y,drag.y);
    Object.assign(band.style,{display:'block',left:x0+'px',top:y0+'px',width:(x1-x0)+'px',height:(y1-y0)+'px'});
    drag.box=[x0+r.left,y0+r.top,x1+r.left,y1+r.top];return}
  const c=e.target.closest&&e.target.closest('.cell');
  if(c){const f=c.dataset.f,e2=T(f);const d=e2.direction,o=e2.orientation;
    let s='Frame '+f+'  ('+e2.class.value+', '+(e2.class.why||e2.class.src)+')';
    if(d)s+='\nDirection: '+label('direction',d.value)+'  ['+d.src+(d.conf!=null?', conf '+d.conf:'')+(isRev(d)?', reviewed':'')+']'+(d.candidates?'\n  candidates: '+d.candidates.join(' '):'')+(d.why?'\n  '+d.why:'')+(d.model?'\n  shape model: '+Object.entries(d.model).filter(x=>x[1]>=0.1).map(x=>x[0]+' '+x[1]).join(', '):'');
    if(o)s+='\nOrientation: '+label('orientation',o.value)+'  ['+o.src+(o.conf!=null?', conf '+o.conf:'')+']'+(o.why?'  '+o.why:'');
    showTip(s,e)}
});
addEventListener('mouseup',()=>{
  if(drag&&drag.box){const[x0,y0,x1,y1]=drag.box;$$('.cell').forEach(c=>{const b=c.getBoundingClientRect();if(b.right>x0&&b.left<x1&&b.bottom>y0&&b.top<y1)S.sel.add(+c.dataset.f)})}
  if(drag){band.style.display='none';drag=null;paintSel()}
});
wrap.addEventListener('dblclick',e=>{const c=e.target.closest('.cell');if(c)openZoom(+c.dataset.f)});
wrap.addEventListener('wheel',e=>{if(!e.ctrlKey)return;e.preventDefault();const z=$('#zoom');z.value=Math.max(1,Math.min(16,+z.value+(e.deltaY<0?1:-1)));render()},{passive:false});
addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&(e.key==='s'||e.key==='S')){e.preventDefault();save()}
},true);
addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&(e.key==='s'||e.key==='S'))return;
  if(e.target.tagName==='INPUT'&&(e.target.type==='text'||e.target.type==='number'))return;
  if((e.ctrlKey||e.metaKey)&&(e.key==='z'||e.key==='Z'||e.key==='y'||e.key==='Y')){
    e.preventDefault();if(e.key==='y'||e.key==='Y'||e.shiftKey)redo();else undo();return}
  if(typeof AM!=='undefined'&&AM.open){amKeyDown(e);return}
  if(typeof SB!=='undefined'&&SB.open){sbKeyDown(e);return}
  if(CZ.open){czKeyDown(e);return}
  if(!$('#zoomview').hidden){if(e.key==='Escape')closeZoom();if(e.key==='ArrowLeft')stepZoom(-1);if(e.key==='ArrowRight')stepZoom(1);return}
  if(!$('#modal').hidden){if(leaveModalKey(e))return;if(e.key==='Escape')$('#modal').hidden=true;return}
  const L=S.tags&&S.tags.layers[S.layer];if(!L)return;
  if(/^[1-9]$/.test(e.key)&&L.values&&L.values[+e.key-1]!==undefined)setVal(L.values[+e.key-1]);
  if(e.key==='Enter')accept();if(e.key==='Escape'){S.sel.clear();paintSel()}
  if(e.key==='z'||e.key==='Z')openZoom([...S.sel][0]||S.order[0]);
  if(e.key==='a'&&(e.ctrlKey||e.metaKey)){e.preventDefault();S.order.forEach(f=>S.sel.add(f));paintSel()}
});

/* ---------- single-frame zoom: pixel info + sub-zone painting ---------- */
function openZoom(f){if(f==null)return;S.zv=f;$('#zoomview').hidden=false;drawZoom()}
function closeZoom(){$('#zoomview').hidden=true;render()}
function stepZoom(d){const i=S.order.indexOf(S.zv);const j=Math.max(0,Math.min(S.order.length-1,(i<0?0:i)+d));S.zv=S.order[j];drawZoom()}
function drawZoom(){
  const f=S.zv,e=T(f),fr=S.frames[f];const sc=+$('#zvscale').value;
  $('#zvtitle').textContent=S.game+' frame #'+f+' \u2022 '+label('class',e.class.value)+(e.direction?' \u2022 '+label('direction',e.direction.value):'')+(e.orientation?' \u2022 '+label('orientation',e.orientation.value):'');
  drawFrame($('#zvcanvas'),f,sc,{});
  // tags summary
  let h='<table class="z">';for(const k of Object.keys(S.tags.layers)){if(S.tags.layers[k].kind==='region'||!e[k])continue;const t=e[k];
    h+='<tr><th>'+k+'</th><td><b>'+label(k,t.value)+'</b> '+(isRev(t)?'\u2714 reviewed':'('+t.src+(t.conf!=null?' '+t.conf:'')+')')+'</td></tr>'}
  h+='</table><div id="zvclass" style="margin-top:8px"><b>Set class:</b> ';
  [['player','Player'],['goalie','Goalie'],['exclude','Excluded']].forEach(([v,lab])=>{
    h+='<button class="val'+(e.class.value===v?' on':'')+'" data-cls="'+v+'">'+lab+'</button> '});
  h+=' <button id="zvq" class="'+(e.dir_questionable?'on':'')+'" data-tip="Toggle a questionable flag on this frame\'s direction (does not change the value or reviewed state)">Questionable</button></div>';
  $('#zvtags').innerHTML=h;
  $$('#zvtags button[data-cls]').forEach(b=>b.onclick=()=>{S.sel=new Set([S.zv]);S.last=S.zv;setClass(b.dataset.cls)});
  const zvq=$('#zvq');if(zvq)zvq.onclick=()=>{S.sel=new Set([S.zv]);S.last=S.zv;toggleQ()};
  // sub-zone list
  const L=$('#szlist');L.innerHTML='';
  for(const[k,v]of Object.entries(S.tags.subzones||{})){const r=(e.regions||{})[k];const n=r?r.runs.reduce((a,b)=>a+b[1],0):0;
    const d=document.createElement('div');d.className='szrow'+(S.sz===k?' on':'');
    d.innerHTML='<span class="sw" style="background:rgb('+v.rgb+')"></span><b>'+k+'</b> <span>'+n+' px'+(r?' \u2022 '+(isRev(r)?'\u2714':r.src+(r.conf!=null?' '+r.conf:'')):'')+'</span>';
    d.dataset.tip=(v.label||k)+'\nparent zone(s): '+(v.parent||[]).map(i=>i+' '+((S.zname[i]||{}).name||'')).join(', ');
    d.onclick=()=>{S.sz=k;drawZoom()};L.appendChild(d)}
  if(!Object.keys(S.tags.subzones||{}).length)L.innerHTML='<i>No sub-zones yet. Press + New.</i>';
    const acc=document.createElement('button');acc.textContent='\u2714 Accept regions on this frame';acc.onclick=()=>{for(const r of Object.values(e.regions||{}))r.reviewed=true;afterEdit();drawZoom()};L.appendChild(acc);
  // zones present
  const cnt={};for(const v of fr.px)if(v!==S.tr)cnt[v]=(cnt[v]||0)+1;
  $('#zvzones').innerHTML='<table class="z"><tr><th></th><th>idx</th><th>zone</th><th>px</th></tr>'+Object.keys(cnt).map(Number).sort((a,b)=>a-b).map(i=>'<tr><td><span class="sw" style="background:rgb('+S.pal[i]+')"></span></td><td>'+i+'</td><td>'+((S.zname[i]||{}).name||'?')+'</td><td>'+cnt[i]+'</td></tr>').join('')+'</table>';
}
function zvPix(e){const cv=$('#zvcanvas'),b=cv.getBoundingClientRect(),fr=S.frames[S.zv];
  const x=Math.floor((e.clientX-b.left)/b.width*fr.w),y=Math.floor((e.clientY-b.top)/b.height*fr.h);
  if(x<0||y<0||x>=fr.w||y>=fr.h)return null;return{x,y,i:y*fr.w+x,v:fr.px[y*fr.w+x]}}
let painting=false;
$('#zvcanvas').addEventListener('mousemove',e=>{const p=zvPix(e);if(!p)return;
  const z=S.zname[p.v]||{};
  const txt='x '+p.x+', y '+p.y+'\nvalue '+p.v+': '+(z.name||'?')+(z.group?' ('+z.group+')':'');
  $('#zvpixel').textContent=txt;showTip(txt,e);if(painting)paint(p)});
$('#zvcanvas').addEventListener('mousedown',e=>{if($('#zvsubzones').hidden)return;const p=zvPix(e);if(!p)return;painting=true;paint(p,true)});
addEventListener('mouseup',()=>{if(painting){painting=false;if(S._paintEdit){afterEdit();S._paintEdit=0}drawZoom()}});
$('#zvcanvas').addEventListener('mouseleave',()=>tip.style.display='none');
function paint(p,first){
  if(!S.sz){status('Pick a sub-zone first');$('#zvpixel').textContent='Pick or create a sub-zone first (right panel).';return}
  if(first)S._paintEdit=1;
  const e=T(S.zv),fr=S.frames[S.zv],sz=S.tags.subzones[S.sz];const tool=document.querySelector('input[name=tool]:checked').value;
  e.regions=e.regions||{};const r=e.regions[S.sz]||{runs:[]};const m=decodeRuns(r.runs,fr.px.length);
  const ok=v=>v!==S.tr&&(!sz.parent||!sz.parent.length||sz.parent.includes(v));
  const set=(i,val)=>{if(val&&!ok(fr.px[i]))return;m[i]=val?1:0;if(val)for(const[k,o]of Object.entries(e.regions))if(k!==S.sz){const om=decodeRuns(o.runs,fr.px.length);if(om[i]){om[i]=0;o.runs=encodeRuns(om);o.src='human';o.reviewed=true}}};
  if(tool==='fill'){if(!first)return;const v=fr.px[p.i];const st=[p.i],seen=new Uint8Array(fr.px.length);
    while(st.length){const i=st.pop();if(seen[i]||fr.px[i]!==v)continue;seen[i]=1;set(i,1);const x=i%fr.w,y=(i/fr.w)|0;
      if(x>0)st.push(i-1);if(x<fr.w-1)st.push(i+1);if(y>0)st.push(i-fr.w);if(y<fr.h-1)st.push(i+fr.w)}}
  else{const n=+$('#bsize').value;for(let dy=0;dy<n;dy++)for(let dx=0;dx<n;dx++){const x=p.x+dx,y=p.y+dy;if(x<fr.w&&y<fr.h)set(y*fr.w+x,tool!=='erase')}}
  r.runs=encodeRuns(m);r.src='human';r.reviewed=true;r.conf=1;e.regions[S.sz]=r;if(!r.runs.length)delete e.regions[S.sz];
  drawFrame($('#zvcanvas'),S.zv,+$('#zvscale').value,{regions:e.regions,dim:($('#dimother').checked&&sz.parent&&sz.parent.length)?new Set(sz.parent):null});
}
$('#newsz').onclick=()=>{
  const zs=S.zones.entries.filter(z=>z.index!==S.tr&&z.name!=='unused');
  modal('<h2>New sub-zone</h2><p>A sub-zone refines one or more palette zones (for example <b>shoulder_patch_L</b> from zone 160, or <b>goalie_mask</b> from the jersey zones). Painting only changes pixels of the parent zone(s).</p>'+
   '<p><b>Name</b> <input type="text" id="szname" placeholder="goalie_mask" style="font-size:18px"></p><p><b>Parent zone(s)</b> (Ctrl+click for several; none = any pixel)<br><select id="szpar" multiple size="12" style="min-width:420px">'+
   zs.map(z=>'<option value="'+z.index+'">'+z.index+'  '+z.name+'</option>').join('')+'</select></p><p><b>Overlay colour</b> <select id="szcol"><option value="160,64,255">violet</option><option value="0,255,255">cyan</option><option value="255,255,255">white</option><option value="255,140,0">orange</option></select></p>'+
   '<button id="szok" class="on">Create</button> <button onclick="$(\'#modal\').hidden=true">Cancel</button>');
  $('#szok').onclick=()=>{const n=$('#szname').value.trim().replace(/\s+/g,'_');if(!n)return;
    S.tags.subzones[n]={parent:[...$('#szpar').selectedOptions].map(o=>+o.value),label:n,rgb:$('#szcol').value.split(',').map(Number),src:'human'};
    const R=S.tags.layers.regions||(S.tags.layers.regions={kind:'region',subzones:[],help:'user-defined sub-zones'});
    if(!Object.values(S.tags.layers).some(l=>l.kind==='region'&&(l.subzones||[]).includes(n)))R.subzones.push(n);
    S.sz=n;afterEdit();$('#modal').hidden=true;drawZoom()};
};
function modal(h){tip.style.display='none';$('#modalbox').innerHTML=h;$('#modal').hidden=false}
$('#modal').addEventListener('mousedown',e=>{if(e.target.id!=='modal')return;if(S.leaveGo){finishLeave('cancel');return}$('#modal').hidden=true});

/* ---------- adjacency view ---------- */
const ZONE_SHORT={transparent:'T',blade:'BLD',black:'BLK',pants_dark:'PNTD',pants_med:'PNTM',pants_light:'PNTL',
  skin_light:'SKNL',skin_dark:'SKND',ramp_b_dark:'RMBD',ramp_b_light:'RMBL',colour_c:'COLC',
  jersey_med:'JMED',jersey_light:'JLGT',jersey_dark:'JDRK',stick:'STK',shadow:'SHDW'};
function shortName(i){
  if(i==='OTH')return 'OTH';
  i=+i;
  if(i===S.tr)return 'T';
  const e=S.zname[i]||{};
  if(ZONE_SHORT[e.id])return ZONE_SHORT[e.id];
  if(e.id==='transparent')return 'T';
  const m=String(e.id||'').match(/^line(\d+)_(\d+)$/);
  if(m)return('L'+m[1]+m[2]).slice(0,5);
  if(e.id){
    const parts=String(e.id).split(/[_-]+/).filter(Boolean);
    let s=parts.map((p,k)=>p.slice(0,k===parts.length-1?Math.min(3,p.length):1)).join('').toUpperCase().replace(/[^A-Z0-9]/g,'');
    s=s.slice(0,5);if(s.length<3)s=(s+i).slice(0,5);
    return s||('Z'+i);
  }
  return 'Z'+i;
}
function uniqShorts(idx){
  const used={},map={};
  for(const i of idx){
    let s=shortName(i),base=s,n=2;
    while(used[s]){s=(base.slice(0,4)+n).slice(0,5);n++}
    used[s]=1;map[i]=s;
  }
  return map;
}
function adjPairs(A,mode){return (mode==='8'?A.pairs8:A.pairs)||A.pairs||{}}
function pairN(P,a,b){const row=P[a]||P[String(a)]||{};return row[b]||row[String(b)]||0}
function rowTotal(P,a){const row=P[a]||P[String(a)]||{};let t=0;for(const k in row)t+=row[k];return t}
// Integer % shares of `total` that sum to 100 (largest-remainder). n>0 that would be 0% stays 0 here; the cell shows <1%.
function pctRow(values,total){
  if(!total)return values.map(()=>0);
  const raw=values.map(n=>n*100/total);
  const fl=raw.map(x=>Math.floor(x+1e-9));
  let rem=100-fl.reduce((a,b)=>a+b,0);
  const order=raw.map((r,i)=>({i,frac:r-Math.floor(r+1e-9)})).filter(x=>values[x.i]>0).sort((a,b)=>b.frac-a.frac||a.i-b.i);
  const out=fl.slice();
  for(let k=0;k<rem&&k<order.length;k++)out[order[k].i]++;
  return out;
}
function fmtAdjCell(n,p){
  if(!n)return '<span class="adjz">·</span>';
  return '<span class="adjp">'+(n>0&&p===0?'<1%':p+'%')+'</span><span class="adjn">'+n+'</span>';
}
function zoneTitle(i){if(i==='OTH')return 'other zones not shown in this table';const e=S.zname[i]||{};return (e.name||e.id||i)+' (index '+i+')'}
function renderAdj(k,mode){
  const A=S.adj&&S.adj.classes[k];
  if(!A)return '<p>No adjacency counts for '+k+'s in this file.</p>';
  const P=adjPairs(A,mode);
  let idx=A.zones.map(Number);const extra=[];
  if(idx.length>20){const m=idx.filter(i=>i===S.tr||i>=32);if(m.length<=20){idx.filter(i=>!m.includes(i)).forEach(i=>extra.push(i));idx=m}}
  const has8=!!(A.pairs8&&Object.keys(A.pairs8).length);
  const shorts=uniqShorts(idx.concat(extra.length?['OTH']:[]));
  const nm=i=>(S.zname[i]||{}).name||i;
  let h='<div class="adjmode"><b>Neighbourhood:</b> ';
  h+='<label><input type="radio" name="adjmode" value="4"'+(mode!=='8'?' checked':'')+'> 4-neighbour (up, down, left, right)</label>';
  h+='<label><input type="radio" name="adjmode" value="8"'+(mode==='8'?' checked':'')+(has8?'':' disabled')+'> 8-neighbour (includes diagonals)</label></div>';
  h+='<p id="adjnote"><b>%</b> is this cell\'s share of the <b>row</b> zone\'s total neighbour contacts (each row sums to 100%; largest-remainder rounding, with &lt;1% for a positive count that would be 0%). The number is the raw contact count. · = 0 contacts (never seen; <code>validate_adjacency.py --mode '+mode+'</code> flags those). T = transparent.</p>';
  if(!has8&&mode==='8')h+='<p>This adjacency file has no 8-neighbour table. Re-run <code>python scripts/adjacency.py</code>.</p>';
  if(idx.length<=20){
    const cols=extra.length?idx.concat(['OTH']):idx;
    h+='<div id="adjbody"><div id="adjwrap"><table class="z adj"><thead><tr><th></th>'+cols.map(i=>'<th data-tip="'+zoneTitle(i)+'">'+shorts[i]+'</th>').join('')+'</tr></thead><tbody>';
    for(const a of idx){
      const shown=idx.map(b=>pairN(P,a,b));
      const tot=rowTotal(P,a);
      const oth=extra.length?Math.max(0,tot-shown.reduce((x,y)=>x+y,0)):0;
      const vals=extra.length?shown.concat([oth]):shown;
      const pcts=pctRow(vals,tot);
      h+='<tr><th class="r" data-tip="'+zoneTitle(a)+'"><span class="sw" style="background:rgb('+(S.pal[a]||[80,80,80])+')"></span> '+shorts[a]+'</th>';
      vals.forEach((n,i)=>{h+='<td data-tip="'+shorts[a]+' \u2192 '+(cols[i]==='OTH'?'OTH':shorts[cols[i]])+': '+n+(tot?(' ('+(n>0&&pcts[i]===0?'<1':pcts[i])+'% of row)'):'')+'">'+fmtAdjCell(n,pcts[i])+'</td>'});
      h+='</tr>';
    }
    h+='</tbody></table></div>';
    h+='<div id="adjleg">';
    for(const i of idx){
      const e=S.zname[i]||{},id=(e.id||'').replace(/_/g,' ');
      let lab=(e.name||id||String(i)).replace(/\s*\([^)]*\)\s*/g,' ').replace(/\s+/g,' ').trim();
      if(lab.length>22&&id)lab=id;
      h+='<span class="item" data-tip="'+zoneTitle(i)+'"><span class="sw" style="background:rgb('+(S.pal[i]||[80,80,80])+')"></span><span class="abbr">'+shorts[i]+'</span> = '+i+' '+lab+'</span>';
    }
    if(extra.length)h+='<span class="item" data-tip="Contacts with zones not shown: '+extra.join(', ')+'"><span class="abbr">OTH</span> = other zones not in this table</span>';
    h+='</div></div>';
  }else{
    h+='<p><b>Zone</b> <select id="adjz">'+idx.map(i=>'<option value="'+i+'">'+shortName(i)+' — '+i+' '+nm(i)+'</option>').join('')+'</select></p><div id="adjlist"></div>';
  }
  return h;
}
function bindAdj(k,mode){
  $$('input[name="adjmode"]').forEach(r=>r.onchange=()=>showAdj(k,r.value));
  const A=S.adj.classes[k],P=adjPairs(A,mode),sel=$('#adjz');
  if(!sel)return;
  const upd=()=>{
    const a=sel.value,row=P[a]||P[String(a)]||{},tot=rowTotal(P,a);
    const items=Object.entries(row).map(([b,n])=>({b:+b,n})).sort((x,y)=>y.n-x.n);
    const pcts=pctRow(items.map(x=>x.n),tot);
    const shorts=uniqShorts(items.map(x=>x.b));
    $('#adjlist').innerHTML='<table class="z"><tr><th></th><th>short</th><th>idx</th><th>neighbour zone</th><th>count</th><th>% of row</th></tr>'+
      items.map((x,i)=>'<tr><td><span class="sw" style="background:rgb('+(S.pal[x.b]||[80,80,80])+')"></span></td><td><b>'+shorts[x.b]+'</b></td><td>'+x.b+'</td><td>'+((S.zname[x.b]||{}).name||x.b)+'</td><td style="text-align:right">'+x.n+'</td><td style="text-align:right">'+(x.n>0&&pcts[i]===0?'<1':pcts[i])+'%</td></tr>').join('')+'</table>';
  };
  sel.onchange=upd;sel.value=160;if(!sel.value)sel.selectedIndex=0;upd();
}
function showAdj(k,mode){
  const A=S.adj.classes[k];
  const body=renderAdj(k,mode);
  $('#modalbox').innerHTML='<h2>Adjacency, '+S.game+' '+k+'s ('+A.frames+' frames)</h2>'+body;
  bindAdj(k,mode);
}
$('#adjbtn').onclick=()=>{
  if(!S.adj)return modal('<h2>Adjacency</h2><p>No adjacency file for this game. Run <code>python scripts/adjacency.py</code>.</p>');
  const cls=$$('.cls').find(c=>c.checked&&c.value!=='exclude');const k=cls?cls.value:'player';
  if(!S.adj.classes[k])return modal('<h2>Adjacency</h2><p>No counts for '+k+'s. Run <code>python scripts/adjacency.py</code>.</p>');
  modal('');showAdj(k,'4');
};

$('#helpbtn').onclick=()=>(typeof CM!=='undefined'&&CM.open)?cmHelp():(typeof AM!=='undefined'&&AM.open)?amHelp():(typeof SB!=='undefined'&&SB.open)?sbHelp():CZ.open?czHelp():modal('<h2>How to tag</h2><ul>'+
 '<li><b>Pick a layer</b> (class, direction, orientation). Each frame shows its value under it. Dashed = auto guess, <span style="color:#5ab4ff">blue dashed</span> = ambiguous or low confidence, white \u2714 = reviewed.</li>'+
 '<li><b>Set class</b> on the selected frames with the Player / Goalie / Excluded buttons on the toolbar (or in the zoom view). Multi-select works. The change is marked reviewed (white badge) and saved in the tag file; <code>build_tags.py</code> / <code>build_exclusives.py</code> will not overwrite a reviewed class. <b>Show Excluded</b> is off by default for every set (your choice is remembered if you tick it). Setting a frame to Excluded does <i>not</i> turn that checkbox on; while Excluded is hidden the frame simply disappears from the grid.</li>'+
 '<li><b>Questionable</b> flags a frame\'s direction as something to revisit. It is stored separately (<code>dir_questionable</code>) and does not change the direction value or reviewed state. The gold <b>?  dir</b> badge marks it. Filter <i>Direction: questionable</i> lists them. The button is on the toolbar, the zoom view, and the animation sidebar, and works on a multi-selection.</li>'+
 '<li><b>Unsaved work</b>: if the status shows unsaved, leaving a view, switching game, or closing or reloading the page asks first. An in-app box offers <b>Save</b>, <b>Don\'t save</b> and <b>Cancel</b> (Back to sheet, Colour Zones, Animation Map, Colour map, and the Game menu). Closing or reloading uses the browser\'s own leave prompt.</li>'+
 '<li><b>Undo / Redo</b> (toolbar, or <kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Y</kbd> or <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd>) steps through every tag edit in this session (class, direction, questionable, accept, clear, paint, and bulk changes as one step). Undo still works after Save; unsaved is measured against the last save.</li>'+
 '<li><b>Filter</b> to one value (e.g. \u2191 N) to check all frames facing up at a glance, or to <i>Ambiguous</i> to work through the guesses, or <i>Direction: questionable</i>.</li>'+
 '<li><b>Select</b>: click, <kbd>Shift</kbd>+click for a range, <kbd>Ctrl</kbd>+click to add/remove, or drag a box on empty space. <kbd>Ctrl</kbd>+<kbd>A</kbd> selects all shown, <kbd>Esc</kbd> clears. Click a frame to fill the <b>right-hand Animations sidebar</b> (collapsible): SPF groups, SPA animations, a direction rose (solid = this frame belongs to that direction, hatched = it does not), and a playable preview that uses the current Colours palette and the table timings. The preview starts on its own when you click a frame or pick an animation or direction (Pause is still there). Its box stays a fixed size for that animation and direction, with each frame anchored on the sprite origin (0,0), not the puck hotspot; it scales to the sidebar width. Drag the left edge of the sidebar to resize it.</li>'+
 '<li><b>Retag</b>: the Direction group is a 3\u00d73 compass (NW N NE / W \u00b7 E / SW S SE) that stays together; or the value buttons for other layers; or keys <kbd>1</kbd>-<kbd>8</kbd>. <kbd>Enter</kbd> accepts the current values as correct.</li>'+
 '<li><b>Zoom a frame</b>: double-click or <kbd>Z</kbd> (not Ctrl+Z, which is Undo). Hover pixels to see their palette zone. <kbd>\u2190</kbd>/<kbd>\u2192</kbd> step frames.</li>'+
 '<li><b>Colour Zones</b> (toolbar button, Genesis sets): many sprites at up to 48x, highlight palette zones, name what is inside each zone, and label pixels with pencil / rectangle / polygon / magic select. Its <b>Help</b> (same button while the view is open) lists the keys. Saved to <code>data/&lt;game&gt;.zones.json</code>, not the tag file. Zone and sub-names are game-wide. <b>Left / right always means the player\'s own body side</b>, not the screen side, also on mirrored or flipped frames.</li>'+
 '<li><b>Animation Map</b> (toolbar button): link SPA animations and SPF frame groups across 93G, 94G, 94S and 95 PC. Links are transitive (inferred through a chain); SPA links suggest SPF and frame links and the other way round. Saved to <code>data/anim_map.json</code>. Its <b>Help</b> explains it.</li>'+
 '<li><b>Colour map</b> (toolbar button): map 95 PC colour zones to 94 Genesis or 94 SNES (and the reverse views of the same stored map). Saved to <code>data/colour_zone_map.json</code>. Frame pixels and tags are not changed. Its <b>Help</b> (same button while the view is open) explains it.</li>'+
 '<li><b>95 PC</b> shows only its exclusives: the frames with no 94G equivalent (see <code>data/95pc.exclusives.json</code>). The other frames stay in the tag file, just hidden.</li>'+
 '<li><b>Size</b>: slider (up to 16x) or <kbd>Ctrl</kbd>+wheel. Scroll to pan. For more zoom use Colour Zones (48x).</li>'+
 '<li><b>Save</b> (<kbd>Ctrl</kbd>+<kbd>S</kbd> or <kbd>Cmd</kbd>+<kbd>S</kbd>) writes data/*.tags.json (only if a tag changed), data/*.zones.json (only if zone names or labels changed), data/anim_map.json and data/colour_zone_map.json (only if those maps changed) through serve.py. It works even when a text field is focused and stops the browser\'s save-page dialog. Then commit with git.</li></ul>');

/* ---------- wiring ---------- */
$('#game').onchange=e=>{const want=e.target.value;if(want===S.game)return;e.target.value=S.game;askLeave(()=>{if($('#game').value!==want)$('#game').value=want;load(want)})};
$('#layer').onchange=e=>{S.layer=e.target.value;buildFilter();render()};
const repal=()=>{S.palPicked=1;const o=$('#palmode').selectedOptions[0];$('#palmode').dataset.tip=o?o.dataset.tip:'';setPal();if(typeof AM!=='undefined'&&$('#ampal')){$('#ampal').value=$('#palmode').value;AM.palMode=$('#palmode').value;if(AM.open&&AM.loaded)amApplyPal()}render();if(!$('#zoomview').hidden)drawZoom();drawPlay()};$('#palmode').onchange=repal;$('#team').onchange=repal;$('#side').onchange=repal;$('#vfilter').onchange=render;$('#groupby').onchange=render;$('#zoom').oninput=render;$$('.cls').forEach(c=>c.onchange=()=>{saveCls();pruneHiddenSel();render();updateSide()});
$('#undo').onclick=undo;$('#redo').onclick=redo;$('#save').onclick=save;$('#download').onclick=download;
if($('#cmdl'))$('#cmdl').onclick=()=>{if(typeof cmText==='function'&&CM.map)dl(CM_FILE,cmText())};
$('#openfiles').onclick=()=>$('#filepick').click();
$('#filepick').onchange=async e=>{let t,f,z,a;for(const file of e.target.files){const j=JSON.parse(await file.text());
  if(j.format==='nhl-sprite-tags')t=j;else if(j.format==='nhl-sprite-colour-zones')S.czPick=j;else if(j.frames&&j.frame_base!==undefined)f=j;else if(j.entries)z=j;else if(j.classes)a=j}
  if(!(t&&f&&z))return status('<b>Pick three files:</b> data/xx.tags.json, frames/xx.frames.json and zones/xx.json (adjacency optional).');
  S.adj=a||null;S.game=t.game;$('#game').value=t.game;
  const g=GAMES[t.game];S.anims=null;if(g&&g.anims)S.anims=await getJSON(g.anims).catch(()=>null);indexAnims();
  S.origins={};if(g&&g.origins){const orig=await getJSON(g.origins).catch(()=>null);S.origins=indexOrigins(orig)}
  S.cz=S.czPick&&S.czPick.game===t.game?S.czPick:(g&&g.czones?await getJSON(g.czones).catch(()=>null):null);S.czPick=null;
  setData(t,f,z)};
$('#zvclose').onclick=closeZoom;$('#zvprev').onclick=()=>stepZoom(-1);$('#zvnext').onclick=()=>stepZoom(1);$('#zvscale').oninput=drawZoom;$('#dimother').onchange=drawZoom;
addEventListener('beforeunload',e=>{if(workDirty()){e.preventDefault();e.returnValue=''}});
const qp=new URLSearchParams(location.search);if(qp.get('game'))$('#game').value=qp.get('game');
if(qp.get('layer'))S.layer=qp.get('layer');
loadPalettes().then(()=>load($('#game').value)).then(()=>{if(qp.get('pal')){$('#palmode').value=qp.get('pal');if(qp.get('team')){setPal();$('#team').value=qp.get('team')}if(qp.get('side'))$('#side').value=qp.get('side');repal()}if(qp.get('filter')){$('#vfilter').value=qp.get('filter');render()}if(qp.get('goalies')){$$('.cls').forEach(c=>c.checked=c.value==='goalie');render()}if(qp.get('zoomframe'))openZoom(+qp.get('zoomframe'))});


/* ---------- class-visibility (Show checkboxes) ---------- */
const CLS_DEF={player:true,goalie:false,exclude:false};
function loadCls(){
  let s={...CLS_DEF};
  try{const j=JSON.parse(localStorage.getItem('sprite-tagger-show-cls')||'');if(j&&typeof j==='object')s={...CLS_DEF,...j}}catch(err){}
  $$('.cls').forEach(c=>c.checked=!!s[c.value]);
}
function saveCls(){
  const s={};$$('.cls').forEach(c=>s[c.value]=c.checked);
  try{localStorage.setItem('sprite-tagger-show-cls',JSON.stringify(s))}catch(err){}
}
function pruneHiddenSel(){
  if(!S.tags)return;
  for(const f of [...S.sel])if(!shown(f))S.sel.delete(f);
  if(S.last!=null&&!S.sel.has(S.last))S.last=[...S.sel].at(-1)??null;
}

/* ---------- undo / redo (per session; measured against last save) ---------- */
const HISTMAX=80;
function snapTags(){return JSON.parse(JSON.stringify({frames:S.tags.frames,subzones:S.tags.subzones,layers:S.tags.layers,cz:S.cz}))}
function applySnap(s){
  S.tags.frames=JSON.parse(JSON.stringify(s.frames));
  if(s.subzones)S.tags.subzones=JSON.parse(JSON.stringify(s.subzones));else delete S.tags.subzones;
  if(s.layers)S.tags.layers=JSON.parse(JSON.stringify(s.layers));
  if(s.cz&&!!s.cz.sbsynth===!!(typeof CZ!=='undefined'&&CZ.sb))S.cz=JSON.parse(JSON.stringify(s.cz));
}
function resetHist(){S.hist=[snapTags()];S.histI=0;S.saveI=0;S.dirty=0;updHistBtns()}
function afterEdit(){
  if(!S.tags)return;
  const cur=snapTags();
  if(S.histI>=0&&JSON.stringify(cur)===JSON.stringify(S.hist[S.histI]))return;
  S.hist=S.hist.slice(0,S.histI+1);
  S.hist.push(cur);
  if(S.hist.length>HISTMAX){const drop=S.hist.length-HISTMAX;S.hist=S.hist.slice(drop);S.histI-=drop;S.saveI-=drop}
  S.histI=S.hist.length-1;
  S.dirty=S.histI!==S.saveI?1:0;
  updHistBtns();
}
function undo(){
  if(typeof AM!=='undefined'&&AM.open){amUndo();return}
  if(typeof SB!=='undefined'&&SB.open){sbUndo();return}
  if(typeof CM!=='undefined'&&CM.open){cmUndo();return}
  if(S.histI<=0)return;
  S.histI--;applySnap(S.hist[S.histI]);S.dirty=S.histI!==S.saveI?1:0;
  pruneHiddenSel();updHistBtns();render();updateSide();if(!$('#zoomview').hidden)drawZoom();czRefresh();
}
function redo(){
  if(typeof AM!=='undefined'&&AM.open){amRedo();return}
  if(typeof SB!=='undefined'&&SB.open){sbRedo();return}
  if(typeof CM!=='undefined'&&CM.open){cmRedo();return}
  if(S.histI>=S.hist.length-1)return;
  S.histI++;applySnap(S.hist[S.histI]);S.dirty=S.histI!==S.saveI?1:0;
  pruneHiddenSel();updHistBtns();render();updateSide();if(!$('#zoomview').hidden)drawZoom();czRefresh();
}
function updHistBtns(){
  const u=$('#undo'),r=$('#redo');if(!u)return;
  if(typeof SB!=='undefined'&&SB.open){sbHistBtns();return}
  if(typeof CM!=='undefined'&&CM.open){cmHistBtns();return}
  u.disabled=!(S.histI>0);r.disabled=!(S.histI>=0&&S.histI<S.hist.length-1);
}

/* ---------- direction: questionable flag (separate from value / reviewed) ---------- */
function isQ(f){return !!(T(f)&&T(f).dir_questionable)}
function toggleQ(){
  if(!S.sel.size)return status('<b>Select frames first</b> (click, Shift+click, Ctrl+click or drag a box).');
  const all=[...S.sel].every(isQ);
  for(const f of S.sel){if(all)delete T(f).dir_questionable;else T(f).dir_questionable=true}
  afterEdit();render();updateSide();if(!$('#zoomview').hidden)drawZoom();
}
function syncQBtn(){
  const b=$('#qbtn');if(!b)return;
  const on=S.sel.size&&[...S.sel].every(isQ);
  b.classList.toggle('on',!!on);
}

/* ---------- animation sidebar ---------- */
const SPEED=[0.25,0.5,1,2,4];
function indexAnims(){
  const A=S.anims;S.goalieFrames=goalieFrameSet(A);if(!A||!A.anims)return;
  A.by={};
  for(const an of A.anims){
    for(const[d,seq]of Object.entries(an.dirs||{})){
      for(const f of seq.f||[]){
        (A.by[f]=A.by[f]||{})[an.name]=(A.by[f][an.name]||[]);
        if(!A.by[f][an.name].includes(+d))A.by[f][an.name].push(+d);
      }
    }
  }
}
function spfOf(f){return ((S.anims&&S.anims.spf)||[]).filter(g=>f>=g.start&&(g.end==null||f<=g.end))}
function frameSpa(f){return (S.anims&&S.anims.by&&S.anims.by[f])||{}}
function frameDirsOf(f){
  const o=frameSpa(f),s=new Set();
  for(const ds of Object.values(o))ds.forEach(d=>s.add(d));
  return [...s].sort((a,b)=>a-b);
}
function stopPlay(){if(S.play)S.play.playing=false;const b=$('#playbtn');if(b)b.textContent='Play'}
function animByName(n){return ((S.anims&&S.anims.anims)||[]).find(a=>a.name===n)}
function curSeq(){const a=animByName(S.play&&S.play.anim);return a&&a.dirs&&a.dirs[S.play.dir]}
function defaultDir(f,animName){
  const belong=frameDirsOf(f);
  if(animName){const ds=(frameSpa(f)[animName]||[]).slice().sort((a,b)=>a-b);if(ds.length)return ds[0];
    const a=animByName(animName);
    if(a){for(const d of belong){if((a.dirs[d]||a.dirs[String(d)]||{}).f?.length)return d}
      for(let d=0;d<8;d++){if((a.dirs[d]||a.dirs[String(d)]||{}).f?.length)return d}}}
  return belong[0]??0;
}

function frameUseNote(f){
  const spa=frameSpa(f),groups=spfOf(f);
  const slam=groups.find(g=>g.name==='SPFslambot');
  if(slam&&f>=714&&f<=737&&!Object.keys(spa).length){
    return 'Used by no routine we could find. Frames 714–737 sit in the <b>SPFslambot</b> label range only because that equate starts at 712 and there is no later SPF name (the exported range therefore runs to 837, which also holds board/bench/crosscheck frames that <i>are</i> in SPA tables). <code>SPAgslambot</code> uses only 712 and 713. In NHL94Genesis <code>src/engine/logic94.asm</code>, <code>assgoaliecpu</code> / <code>checkanim</code> compares <code>SPFslambot</code> and <code>SPFslambot+1</code> (712, 713) and starts <code>SPAgslambot</code> via <code>SetSPA</code>. No code was found that indexes 714–737 directly.';
  }
  if(slam&&f>=738&&f<=837&&Object.keys(spa).length){
    return 'Listed under <b>SPFslambot</b> only because that is the last named SPF equate (712). This frame is used by the SPA table(s) above, not by the slambot routine.';
  }
  return '';
}
function updateSide(){
  const empty=$('#sideempty'),box=$('#sidecontent'),no=$('#sidenoanim');
  if(!empty)return;
  syncQBtn();
  const f=S.last!=null&&S.sel.has(S.last)?S.last:(S.sel.size?[...S.sel].at(-1):null);
  if(f==null){stopPlay();empty.hidden=false;box.hidden=true;no.hidden=true;S.sideF=null;return}
  if(!S.anims||!S.anims.anims){
    empty.hidden=true;box.hidden=true;no.hidden=false;
    no.innerHTML='<b>No animation table data is available for this set.</b> '+S.game+' has no exported SPA/SPF tables to show here.';
    S.sideF=f;return;
  }
  empty.hidden=true;no.hidden=true;box.hidden=false;
  const changed=S.sideF!==f;S.sideF=f;
  const spa=frameSpa(f),dirs=frameDirsOf(f),groups=spfOf(f);
  $('#sideframe').innerHTML='Frame <b>#'+f+'</b>'+(T(f)&&T(f).dir_questionable?' <span class="badge q">?  dir</span>':'')+
    ' <button type="button" id="sideq" class="'+(isQ(f)?'on':'')+'" data-tip="Toggle a questionable flag on this frame\'s direction (does not change the value or reviewed state)">Questionable</button>';
  const sq=$('#sideq');if(sq)sq.onclick=()=>{S.sel=new Set([f]);S.last=f;toggleQ()};
  if(S.game==='95PC'&&!(S.anims.spf||[]).length){
    $('#sidespf').innerHTML='<b>SPF groups:</b> 95 PC animation data has no named SPF frame-list groups.';
  }else if(!groups.length){
    $('#sidespf').innerHTML='<b>SPF groups:</b> this frame is not in a named SPF group.';
  }else{
    $('#sidespf').innerHTML='<b>SPF groups:</b> '+groups.map(g=>g.name+' ('+g.start+'\u2013'+(g.end==null?'?':g.end)+')').join(', ');
  }
  const use=$('#sideuse'),note=frameUseNote(f);
  if(use){use.hidden=!note;use.innerHTML=note}
  if(changed||!S.play){
    const names=Object.keys(spa);
    if(!names.length){
      stopPlay();
      S.play={anim:null,dir:0,i:0,playing:false,speed:S.play&&S.play.speed!=null?S.play.speed:1,acc:0,last:0,solo:f,fitKey:null};
    }else{
      const keep=S.play&&names.includes(S.play.anim)?S.play.anim:names[0];
      const dir=defaultDir(f,keep);
      S.play={anim:keep,dir:dir,i:0,playing:false,speed:S.play&&S.play.speed!=null?S.play.speed:1,acc:0,last:0};
      const seq=curSeq();
      if(seq&&seq.f){const ix=seq.f.indexOf(f);S.play.i=ix>=0?ix:0}
    }
  }
  if(S.play&&S.play.anim)startPlay();
  else stopPlay();
  drawRose();
  buildDirBtns();
  fillAnimList();
  drawPlay();
  const pb=$('#playbtn');if(pb)pb.textContent=S.play.playing?'Pause':'Play';
}

function fillAnimList(){
  const f=S.sideF,spa=frameSpa(f),all=$('#sideall')&&$('#sideall').checked;
  const rows=all?(S.anims.anims||[]):(S.anims.anims||[]).filter(a=>spa[a.name]);
  const L=$('#animlist');L.innerHTML='';
  if(!Object.keys(spa).length&&!all){
    L.innerHTML='<p class="sidehint">This frame is not in any SPA animation table.'+(all?'':' Turn on <b>Show all animations</b> to browse the rest.')+'</p>';
    return;
  }
  if(!rows.length){L.innerHTML='<p class="sidehint">No animations to list.</p>';return}
  for(const a of rows){
    const inc=!!spa[a.name];
    const b=document.createElement('button');b.type='button';b.className='animrow'+(S.play&&S.play.anim===a.name?' on':'');
    const dnames=(inc?spa[a.name]:Object.keys(a.dirs).filter(d=>(a.dirs[d].f||[]).length).map(Number)).sort((x,y)=>x-y).map(d=>(S.anims.dirs||['N','NE','E','SE','S','SW','W','NW'])[d]||d);
    b.innerHTML=(inc?'<span class="mark">this frame</span> ':'')+'<span class="aname">'+(a.alias?a.alias+' <span class="dim">'+a.name+'</span>':a.name)+'</span>'+
      '<span class="adirs">'+(inc?'in '+dnames.join(', '):(dnames.length?dnames.join(', '):'no direction lists'))+'</span>';
    b.onclick=()=>selectAnim(a.name);
    L.appendChild(b);
  }
}
function selectAnim(name){
  const f=S.sideF,a=animByName(name);if(!a)return;
  const dir=defaultDir(f,name);
  S.play={anim:name,dir:dir,i:0,playing:true,speed:S.play&&S.play.speed!=null?S.play.speed:1,acc:0,last:0};
  const seq=curSeq();if(seq&&seq.f){const ix=seq.f.indexOf(f);S.play.i=ix>=0?ix:0}
  fillAnimList();buildDirBtns();drawRose();drawPlay();startPlay();
}
function buildDirBtns(){
  const names=S.anims&&S.anims.dirs||['N','NE','E','SE','S','SW','W','NW'];
  const a=animByName(S.play&&S.play.anim);
  const belong=new Set(frameDirsOf(S.sideF));
  const box=$('#dirbtns');box.innerHTML='';
  names.forEach((n,d)=>{
    const seq=a&&(a.dirs[d]||a.dirs[String(d)]);
    const b=document.createElement('button');b.type='button';b.textContent=n;
    b.disabled=!seq||!seq.f||!seq.f.length;
    if(S.play&&S.play.dir===d)b.classList.add('on');
    b.dataset.tip=(belong.has(d)?'This frame belongs to '+n+'.':'This frame is not in '+n+' of any animation.')+(b.disabled?' This animation has no '+n+' list.':'');
    b.onclick=()=>setPlayDir(d);
    box.appendChild(b);
  });
}
function setPlayDir(d){
  if(!S.play)return;
  const a=animByName(S.play.anim);const seq=a&&(a.dirs[d]||a.dirs[String(d)]);
  if(!seq||!seq.f||!seq.f.length)return;
  S.play.dir=d;S.play.i=0;S.play.acc=0;S.play.last=0;
  const f=S.sideF;const ix=seq.f.indexOf(f);if(ix>=0)S.play.i=ix;
  buildDirBtns();drawRose();drawPlay();startPlay();
}

function drawRose(){
  const cv=$('#rose');if(!cv)return;
  const ctx=cv.getContext('2d'),W=cv.width,H=cv.height,cx=W/2,cy=H/2,R=42,r0=9;
  ctx.clearRect(0,0,W,H);
  const names=S.anims&&S.anims.dirs||['N','NE','E','SE','S','SW','W','NW'];
  const belong=new Set(frameDirsOf(S.sideF));
  const cur=S.play?S.play.dir:-1;
  const wedge=(d)=>{
    // dir 0 = N = up; then clockwise. Start/end in canvas radians (0 = east).
    const a0=(d*45-22.5-90)*Math.PI/180,a1=(d*45+22.5-90)*Math.PI/180;
    return {a0,a1};
  };
  // hatched pattern (high contrast, no red/green)
  const pat=(()=>{const c=document.createElement('canvas');c.width=8;c.height=8;const x=c.getContext('2d');
    x.fillStyle='#1a1a1a';x.fillRect(0,0,8,8);x.strokeStyle='#9ad0ff';x.lineWidth=2;x.beginPath();x.moveTo(0,8);x.lineTo(8,0);x.stroke();return ctx.createPattern(c,'repeat')})();
  for(let d=0;d<names.length;d++){
    const {a0,a1}=wedge(d);
    ctx.beginPath();ctx.moveTo(cx+Math.cos(a0)*r0,cy+Math.sin(a0)*r0);
    ctx.arc(cx,cy,R,a0,a1);ctx.lineTo(cx+Math.cos(a1)*r0,cy+Math.sin(a1)*r0);
    ctx.closePath();
    if(belong.has(d)){ctx.fillStyle='#ffd400'}else{ctx.fillStyle=pat}
    ctx.fill();
    ctx.lineWidth=cur===d?5:2;ctx.strokeStyle=cur===d?'#ffffff':(belong.has(d)?'#000000':'#9ad0ff');
    ctx.stroke();
    const mid=(a0+a1)/2,lx=cx+Math.cos(mid)*(R+16),ly=cy+Math.sin(mid)*(R+16);
    ctx.fillStyle='#ffffff';ctx.font='bold 12px "Segoe UI",Arial,sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.strokeStyle='#000';ctx.lineWidth=3;ctx.strokeText(names[d],lx,ly);ctx.fillText(names[d],lx,ly);
  }
  cv.onclick=e=>{
    const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
    const sx=x*(cv.width/r.width)-cx,sy=y*(cv.height/r.height)-cy;
    const dist=Math.hypot(sx,sy);if(dist<r0-2||dist>R+36)return;
    let ang=Math.atan2(sy,sx)*180/Math.PI+90;if(ang<0)ang+=360;
    const d=Math.round(ang/45)%names.length;
    setPlayDir(d);
  };
}

function indexOrigins(j){
  const m={};if(!j||!j.origin)return m;
  for(const[k,v]of Object.entries(j.origin))m[+k]=v;
  return m;
}
// Sprite origin (0,0) in the cropped bitmap — piece/frame origin, not the puck/stick hotspot.
function originOf(f,fr){
  const o=S.origins&&S.origins[f];
  return o?o:[0,0];
}
// Fixed box for the current animation+direction: union of frames placed on a common origin.
function playBox(seq){
  let L=0,R=1,T=0,B=1;
  for(const f of (seq&&seq.f)||[]){
    const fr=S.frames[f];if(!fr)continue;
    const[ox,oy]=originOf(f,fr);
    L=Math.max(L,ox);R=Math.max(R,fr.w-ox);
    T=Math.max(T,oy);B=Math.max(B,fr.h-oy);
  }
  return {ox:L,oy:T,w:Math.max(1,L+R),h:Math.max(1,T+B)};
}
function blitFrame(ctx,f,dx,dy){
  const fr=S.frames[f];if(!fr)return;
  const im=ctx.createImageData(fr.w,fr.h),d=im.data;
  for(let i=0;i<fr.px.length;i++){
    const v=fr.px[i];
    if(v===S.tr){d[i*4+3]=0;continue}
    const c=framePal(f)[v]||[90,90,90];
    d[i*4]=c[0];d[i*4+1]=c[1];d[i*4+2]=c[2];d[i*4+3]=255;
  }
  ctx.putImageData(im,dx,dy);
}
function fitPlay(force){
  const cv=$('#playcv'),wrap=$('#playwrap'),body=$('#sidebody');
  if(!cv||!wrap||!cv.width||!cv.height)return;
  const boxW=cv.width,boxH=cv.height;
  const sideW=($('#sidebar')&&$('#sidebar').offsetWidth)||S.sideW||0;
  const key=[S.play&&S.play.anim,S.play&&S.play.dir,sideW,boxW,boxH,innerWidth,innerHeight].join('|');
  if(!force&&S.play&&S.play.fitKey===key)return;
  const cs=getComputedStyle(wrap);
  const padX=(parseFloat(cs.paddingLeft)||0)+(parseFloat(cs.paddingRight)||0);
  const chromeY=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0)+(parseFloat(cs.borderTopWidth)||0)+(parseFloat(cs.borderBottomWidth)||0);
  const maxW=Math.max(1,Math.floor(wrap.clientWidth-padX));
  let maxH=Math.max(80,Math.min(280,Math.floor(innerHeight*0.4)));
  if(body){
    const br=body.getBoundingClientRect(),wr=wrap.getBoundingClientRect();
    const after=(($('#playctl')&&$('#playctl').offsetHeight)||0)+(($('#playinfo')&&$('#playinfo').offsetHeight)||0)+12;
    maxH=Math.max(80,Math.min(maxH,Math.floor(br.bottom-wr.top-after-chromeY)));
  }
  // Integer scale when 1x fits; otherwise integer pixel size that fits the panel.
  let cssW,cssH,s=Math.floor(Math.min(maxW/boxW,maxH/boxH));
  if(s>=1){cssW=s*boxW;cssH=s*boxH}
  else{
    const r=Math.min(maxW/boxW,maxH/boxH);
    cssW=Math.max(1,Math.floor(boxW*r));cssH=Math.max(1,Math.floor(boxH*r));
  }
  cv.style.width=cssW+'px';cv.style.height=cssH+'px';
  wrap.style.height=Math.round(cssH+chromeY)+'px';
  if(S.play)S.play.fitKey=key;
}
function drawPlay(){
  const cv=$('#playcv'),info=$('#playinfo');if(!cv)return;
  const seq=curSeq();
  if(!seq||!seq.f||!seq.f.length){
    const solo=S.play&&S.play.solo,sfr=solo!=null&&S.frames[solo];
    if(sfr){
      const box={w:sfr.w,h:sfr.h,ox:0,oy:0};
      if(S.play)S.play.box=box;
      const sizeChanged=(cv.width!==box.w||cv.height!==box.h);
      if(sizeChanged){cv.width=box.w;cv.height=box.h}
      const ctx=cv.getContext('2d');ctx.fillStyle='#3a3a3a';ctx.fillRect(0,0,box.w,box.h);
      blitFrame(ctx,solo,0,0);
      if(info){info.textContent='Frame #'+solo+'  not in any SPA  (static preview)';info.title=info.textContent}
      if(sizeChanged||!(S.play&&S.play.fitKey))fitPlay();
      return;
    }
    const sizeChanged=(cv.width!==80||cv.height!==40);
    if(sizeChanged){cv.width=80;cv.height=40}
    const ctx=cv.getContext('2d');ctx.fillStyle='#3a3a3a';ctx.fillRect(0,0,80,40);
    if(info){info.textContent='This animation has no frames in the current direction.';info.title=info.textContent}
    if(sizeChanged||!(S.play&&S.play.fitKey))fitPlay();
    return;
  }
  const box=playBox(seq);
  if(S.play)S.play.box={w:box.w,h:box.h,ox:box.ox,oy:box.oy};
  const sizeChanged=(cv.width!==box.w||cv.height!==box.h);
  if(sizeChanged){cv.width=box.w;cv.height=box.h}
  const ctx=cv.getContext('2d');
  ctx.fillStyle='#3a3a3a';ctx.fillRect(0,0,box.w,box.h);
  const i=Math.max(0,Math.min(seq.f.length-1,(S.play&&S.play.i)||0));
  const frn=seq.f[i],tks=seq.t[i],fr=S.frames[frn],have=!!fr;
  if(have){
    const[ox,oy]=originOf(frn,fr);
    blitFrame(ctx,frn,box.ox-ox,box.oy-oy);
  }else{
    ctx.fillStyle='#ffd400';ctx.font='bold 10px "Segoe UI",Arial,sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillText('#'+frn+' not in this set',box.w/2,box.h/2);
  }
  if(info){
    const names=S.anims.dirs||[];
    info.textContent=(S.play.anim||'')+'  '+(names[S.play.dir]||'')+'  step '+(i+1)+'/'+seq.f.length+'  frame #'+frn+(have?'':' (not in this set)')+'  '+(tks!=null?tks+' ticks':'no time');
    info.title=info.textContent;
  }
  if(sizeChanged||!(S.play&&S.play.fitKey))fitPlay();
}
let playLoop=false;
function startPlay(){
  if(!S.play||!S.play.anim)return;
  S.play.playing=true;
  const b=$('#playbtn');if(b)b.textContent='Pause';
  if(playLoop)return;
  playLoop=true;S.play.last=0;S.play.acc=S.play.acc||0;
  const tick=ts=>{
    if(!S.play||!S.play.playing){playLoop=false;return}
    if(!S.play.last)S.play.last=ts;
    const dt=ts-S.play.last;S.play.last=ts;
    const seq=curSeq();if(!seq||!seq.f.length){stopPlay();return}
    const hz=(S.anims&&S.anims.tick_hz)||60;
    S.play.acc+=dt*S.play.speed;
    let hold=Math.max(1,seq.t[S.play.i]||4)/hz*1000;
    while(S.play.acc>=hold){
      S.play.acc-=hold;
      S.play.i=(S.play.i+1)%seq.f.length;
      hold=Math.max(1,seq.t[S.play.i]||4)/hz*1000;
    }
    drawPlay();
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
function togglePlay(){
  if(!S.play||!S.play.anim)return;
  if(S.play.playing){stopPlay();return}
  startPlay();
}

(function wireSide(){
  const SIDE_MIN=220,SIDE_DEF=280;
  function sideMax(){return Math.max(SIDE_MIN,Math.min(720,Math.floor(innerWidth*0.55)))}
  function applySideW(w,save){
    w=Math.max(SIDE_MIN,Math.min(sideMax(),Math.round(w)));
    S.sideW=w;
    const sb=$('#sidebar');if(!sb)return w;
    sb.style.flex='0 0 '+w+'px';sb.style.width=w+'px';
    if(save!==false){try{localStorage.setItem('sprite-tagger-side-w',String(w))}catch(e){}}
    if(S.play)S.play.fitKey=null;
    fitPlay(true);
    return w;
  }
  let w0=SIDE_DEF;
  try{const s=localStorage.getItem('sprite-tagger-side-w');if(s)w0=+s||SIDE_DEF}catch(e){}
  applySideW(w0,false);
  const open=()=>{document.body.classList.remove('sidecollapsed');try{localStorage.setItem('sprite-tagger-side','open')}catch(e){};const b=$('#sideopen');if(b)b.hidden=true};
  const close=()=>{document.body.classList.add('sidecollapsed');try{localStorage.setItem('sprite-tagger-side','closed')}catch(e){};const b=$('#sideopen');if(b)b.hidden=false;stopPlay()};
  const c=$('#sidecollapse'),o=$('#sideopen');
  if(c)c.onclick=close;if(o)o.onclick=open;
  try{if(localStorage.getItem('sprite-tagger-side')==='closed')close()}catch(e){}
  const pb=$('#playbtn');if(pb)pb.onclick=togglePlay;
  const sp=$('#playspeed');
  if(sp){sp.oninput=()=>{const v=SPEED[+$('#playspeed').value]??1;if(S.play)S.play.speed=v;$('#playspeedv').textContent=v+'\u00d7'}};
  const all=$('#sideall');if(all)all.onchange=()=>fillAnimList();
  const h=$('#sidehandle');
  if(h){
    let drag=null;
    h.addEventListener('mousedown',e=>{
      if(e.button!==0)return;e.preventDefault();e.stopPropagation();
      drag={x:e.clientX,w:S.sideW||($('#sidebar')&&$('#sidebar').offsetWidth)||SIDE_DEF};
      h.classList.add('drag');document.body.classList.add('sidedrag');
    });
    addEventListener('mousemove',e=>{
      if(!drag)return;
      applySideW(drag.w-(e.clientX-drag.x));
    });
    addEventListener('mouseup',()=>{
      if(!drag)return;drag=null;h.classList.remove('drag');document.body.classList.remove('sidedrag');
      try{localStorage.setItem('sprite-tagger-side-w',String(S.sideW))}catch(e){}
    });
  }
  addEventListener('resize',()=>{if(!document.body.classList.contains('sidecollapsed'))applySideW(S.sideW||SIDE_DEF,false)});
  window.applySideW=applySideW;
})();
