/* Colour map view: 95 PC <-> 94 Genesis / 94 SNES, same stored many-to-one map.
   Zone outlines and dimmers reuse Colour Zones (czDotOutline, CZ_HL, dimTo / mix).
   Frame pixels and tags are never changed. */
'use strict';
const CM_FILE='colour_zone_map.json';
const CM_ABOUT='Maps each 95 PC colour zone to one 94 Genesis (93G/94G) zone and one 94 SNES zone. Many PC zones may share one console zone. reverse_priority is which PC zone is used when recoloured the other way. names override zones/*.json. Frame pixels and tags are never changed.';
const CM_PC_GROUPS=[
  ['Outline / stock',[0,1,8,28,82,88]],
  ['Skin / stick',[133,134,135,136,140,128,132]],
  ['Arm',[144,145,146,147,148,149,150,151,152,153,154,155,156,157,158]],
  ['Yoke',[159,160,161,162,163]],
  ['Jersey / waist',[164,165,166,167,168,169,170,171,172,173,174,175,176]],
  ['Pants',[177,178,179,180]],
  ['Socks',[181,182,183,184,185,186,187,188,189]],
  ['Helmet',[190,191]]
];
const CM_LINE=[33,34,35,36,37,38,39,40,41,42,43,44,45,46,47];
const CM_DIRS=['N','NE','E','SE','S','SW','W','NW'];
const CM_DIR_OPTS=[
  ['P2G','95 PC \u2192 94 Genesis'],
  ['P2S','95 PC \u2192 94 SNES'],
  ['G2P','94 Genesis \u2192 95 PC'],
  ['S2P','94 SNES \u2192 95 PC']
];
const CM={open:false,map:null,saved:null,zones:{},selPc:144,selCons:null,showExtras:false,dir:'P2G',
  frames:{},origins:{},tags:{},anims:{},links:null,hover:null,outlineAll:false,
  dimOthers:true,dimAmt:1,hiAmt:1,
  view:{z:8,panX:0,panY:0,user:false},
  sideW:320,anim:{name:null,dir:4,step:0},
  prev:{pc:0,cons:null},
  pal:{P:{mode:'pcguide',team:'BOS',side:'home'},C:{mode:'abdulgen',team:'BOS',side:'home'}},
  hist:null,histI:-1,pickOpen:true,hint:''};

function cmEsc(s){return (typeof esc==='function'?esc:function(x){return String(x).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))})(s)}
function cmInk(rgb){if(!rgb)return '#fff';const[r,g,b]=rgb;return (0.299*r+0.587*g+0.114*b)>150?'#101418':'#fff'}
function cmCss(rgb){return rgb?'rgb('+rgb[0]+','+rgb[1]+','+rgb[2]+')':'#3a3a3a'}
function cmIsPcSrc(){return CM.dir==='P2G'||CM.dir==='P2S'}
function cmConsoleGame(){return (CM.dir==='P2S'||CM.dir==='S2P')?'94S':'94G'}
function cmConsoleLabel(){return cmConsoleGame()==='94S'?'94 SNES':'94 Genesis'}
function cmSrcGame(){return cmIsPcSrc()?'95PC':cmConsoleGame()}
function cmDstGame(){return cmIsPcSrc()?cmConsoleGame():'95PC'}
function cmSrcLabel(){return cmIsPcSrc()?'95 PC':cmConsoleLabel()}
function cmDstLabel(){return cmIsPcSrc()?cmConsoleLabel():'95 PC'}
function cmPcBlock(){return (CM.map&&(cmConsoleGame()==='94S'?CM.map.pc_to_snes:CM.map.pc_to_genesis))||{}}
function cmEntry(pc){return cmPcBlock()[String(pc)]||null}
function cmPri(){return ((CM.map&&CM.map.reverse_priority)||{})[cmConsoleGame()==='94S'?'snes':'genesis']||{}}
function cmSetPri(console,pc){if(!CM.map.reverse_priority)CM.map.reverse_priority={genesis:{},snes:{}};CM.map.reverse_priority[cmConsoleGame()==='94S'?'snes':'genesis'][String(console)]=+pc}
function cmNameKey(game){return game==='93G'?'94G':game}
function zoneDisplayName(game,i){
  const key=cmNameKey(game==='P'?'95PC':game==='G'?'94G':game==='S'?'94S':game);
  const N=(CM.map&&CM.map.names)||(typeof XP!=='undefined'&&XP.zoneNames)||null;
  if(N&&N[key]&&N[key][String(i)])return N[key][String(i)];
  const z=key==='95PC'?CM.zones.P:key==='94S'?CM.zones.S:CM.zones.G;
  return (z&&z[i]&&z[i].name)||('index '+i)}
function cmSetName(game,i,name){
  if(!CM.map.names)CM.map.names={};
  const key=cmNameKey(game);if(!CM.map.names[key])CM.map.names[key]={};
  CM.map.names[key][String(i)]=name;
  if(typeof XP!=='undefined'){XP.zoneNames=CM.map.names}
  if(typeof applyZoneNames==='function')applyZoneNames()}
function applyZoneNames(){
  const N=(CM.map&&CM.map.names)||(typeof XP!=='undefined'&&XP.zoneNames);
  if(!N||typeof S==='undefined'||!S||!S.zones)return;
  const key=cmNameKey(S.game),block=N[key];if(!block)return;
  for(const[i,name]of Object.entries(block)){
    const idx=+i;if(!name)continue;
    if(S.zname[idx])S.zname[idx]={...S.zname[idx],name};
    const e=(S.zones.entries||[]).find(z=>z.index===idx);if(e)e.name=name}}
function cmRgbPC(i){const e=CM.zones.P&&CM.zones.P[i];return e&&e.rgb?e.rgb:null}
function cmRgbCons(i){
  const pal=cmConsoleGame()==='94S'?((XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{}):(XP.abdulgen||{});
  return pal[i]||pal[String(i)]||null}
function cmPcsFor(cons){return Object.keys(cmPcBlock()).map(Number).filter(p=>{const e=cmEntry(p);return e&&e.console===cons}).sort((a,b)=>a-b)}
function cmPcList(){
  const used=new Set(CM_PC_GROUPS.flatMap(g=>g[1]));
  const mapped=Object.keys(cmPcBlock()).map(Number).filter(i=>cmEntry(i)); // keeps a zone listed after it is unmapped, so it can be mapped again
  const extra=mapped.filter(i=>!used.has(i)&&i<=191);
  return {groups:CM_PC_GROUPS,extra:extra.sort((a,b)=>a-b)}}
function cmConsoles(){
  const line=CM_LINE.slice();
  if(CM.showExtras){
    const more=Object.keys(CM.zones[cmConsoleGame()==='94S'?'S':'G']||{}).map(Number).filter(i=>i&&!line.includes(i)&&i!==255);
    more.sort((a,b)=>a-b);return line.concat(more)}
  return line}

function cmText(){
  if(!CM.map)return null;
  const x={format:'nhl-colour-zone-map',version:2,about:CM.map.about||CM_ABOUT,
    produced_by:CM.map.produced_by||'scripts/build_colour_zone_map.py',
    palettes:CM.map.palettes||{pc:'zones/pc95.json (colours from abdul_palette_complete.act)',genesis:'palettes/abdul_genesis_fight_psd.json',snes:'palettes/snes94_guide.json'}};
  const pack=block=>{
    const o={};for(const k of Object.keys(block||{}).map(Number).sort((a,b)=>a-b)){
      const e=block[String(k)];if(!e)continue;
      const row={console:e.console==null?null:e.console,prefill:e.prefill==null?null:e.prefill,prefill_from:e.prefill_from||null};
      if(e.uncertain)row.uncertain=true;o[String(k)]=row}
    return o};
  x.pc_to_genesis=pack(CM.map.pc_to_genesis);x.pc_to_snes=pack(CM.map.pc_to_snes);
  const pri=(CM.map.reverse_priority||{});
  const packPri=b=>{const o={};for(const k of Object.keys(b||{}).map(Number).sort((a,b)=>a-b))o[String(k)]=+(b[String(k)]);return o};
  x.reverse_priority={genesis:packPri(pri.genesis),snes:packPri(pri.snes)};
  const names={};for(const g of ['95PC','94G','94S']){const b=(CM.map.names||{})[g]||{};names[g]={};for(const k of Object.keys(b).map(Number).sort((a,b)=>a-b))if(b[String(k)])names[g][String(k)]=b[String(k)]}
  x.names=names;
  return JSON.stringify(x,null,1)+'\n'}
function cmDirty(){return !!(CM.map&&CM.saved!=null&&cmText()!==CM.saved)}
function cmPushHist(){
  if(!CM.map)return;
  const cur=cmText();
  if(!CM.hist){CM.hist=[cur];CM.histI=0;cmHistBtns();return}
  if(CM.histI>=0&&CM.hist[CM.histI]===cur)return;
  CM.hist=CM.hist.slice(0,CM.histI+1);
  CM.hist.push(cur);
  if(CM.hist.length>80){const drop=CM.hist.length-80;CM.hist=CM.hist.slice(drop);CM.histI-=drop}
  CM.histI=CM.hist.length-1;
  cmHistBtns()}
function cmCommit(){cmPushHist()}
function cmApplySnap(s){
  CM.map=JSON.parse(s);
  if(typeof XP!=='undefined')XP.zoneNames=CM.map.names||XP.zoneNames;
  if(typeof applyZoneNames==='function')applyZoneNames();
  cmRender()}
function cmUndo(){
  if(!CM.hist||CM.histI<=0)return;
  CM.histI--;cmApplySnap(CM.hist[CM.histI]);cmHistBtns();
  cmHint('Undid the last mapping edit')}
function cmRedo(){
  if(!CM.hist||CM.histI>=CM.hist.length-1)return;
  CM.histI++;cmApplySnap(CM.hist[CM.histI]);cmHistBtns();
  cmHint('Redid the mapping edit')}
function cmHistBtns(){
  const u=$('#undo'),r=$('#redo');if(!u||!CM.open)return;
  u.disabled=!(CM.hist&&CM.histI>0);
  r.disabled=!(CM.hist&&CM.histI>=0&&CM.histI<CM.hist.length-1)}

/* ---------- open / close / load ---------- */
async function cmOpen(){
  if(typeof AM!=='undefined'&&AM.open)amClose();
  if(typeof CZ!=='undefined'&&CZ.open)czClose();
  if(typeof SB!=='undefined'&&SB.open)sbClose();
  if(!$('#zoomview').hidden)closeZoom();
  if(!$('#modal').hidden){$('#modal').hidden=true;$('#modalbox').classList.remove('skbox')}
  CM.open=true;$('#cmview').hidden=false;document.body.classList.add('cm');cmBtn();
  const tipEl=typeof tip!=='undefined'?tip:null;if(tipEl)tipEl.style.display='none';
  $('#cmbody').innerHTML='<div class="cmdim">Loading the colour map, frames and animations\u2026</div>';
  try{await cmLoad()}catch(e){$('#cmbody').innerHTML='<div class="cmwarn">Could not load the colour map ('+cmEsc(e.message)+'). Run serve.py.</div>';return}
  if(!CM.open)return;
  if(CM.selPc==null)CM.selPc=144;
  if(CM.selCons==null){const e=cmEntry(CM.selPc);CM.selCons=e&&e.console!=null?e.console:45}
  cmRender();if(typeof updHistBtns==='function')updHistBtns()}
function cmClose(){CM.open=false;document.body.classList.remove('cm');$('#cmview').hidden=true;cmBtn();if(typeof updHistBtns==='function')updHistBtns();if(typeof render==='function')render()}
function cmBtn(){const b=$('#cmbtn');if(!b)return;b.textContent=CM.open?'Back to sheet':'Colour map';b.classList.toggle('on',CM.open);
  b.dataset.tip=CM.open?'Back to the sheet of frames (Esc)':'Colour map: map 95 PC colour zones to 94 Genesis or 94 SNES (and the reverse views). Saved to data/colour_zone_map.json. Does not change frames or tags.'}
async function cmLoad(){
  if(CM.map&&CM.map.version===2&&CM.zones.P&&CM.links&&CM.anims['95PC'])return;
  const [pmap,pc,gen,snes]=await Promise.all([
    getJSON('data/'+CM_FILE),getJSON('zones/pc95.json'),getJSON('zones/genesis94.json'),getJSON('zones/snes94.json')]);
  if(!pmap||pmap.format!=='nhl-colour-zone-map')throw new Error('data/'+CM_FILE+' is missing or the wrong format');
  if(pmap.version!==2||!pmap.pc_to_genesis)throw new Error('data/'+CM_FILE+' is not version 2 (run scripts/build_colour_zone_map.py)');
  CM.map=pmap;if(typeof XP!=='undefined')XP.zoneNames=pmap.names||XP.zoneNames;
  if(typeof applyZoneNames==='function')applyZoneNames();
  const idx=z=>{const o={};for(const e of z.entries||[])o[e.index]=e;return o};
  CM.zones={P:idx(pc),G:idx(gen),S:idx(snes)};
  CM.saved=cmText();
  CM.hist=[CM.saved];CM.histI=0;
  await cmLoadAssets();
  await cmBuildLinks();
  if(!CM._pickedFrame){cmDefaultAnim();CM._pickedFrame=true}}
async function cmLoadAssets(){
  const games=['95PC','94G','94S'];
  await Promise.all(games.map(async g=>{
    const G=GAMES[g];if(!G)return;
    const frameUrl=(typeof AM_GAMES!=='undefined'&&AM_GAMES[g]&&AM_GAMES[g].frames)||(g==='94S'?'frames/94s.anim.frames.json':G.frames);
    if(!CM.frames[g]){const j=await getJSON(frameUrl);CM.frames[g]=cmDecodeFrames(j)}
    if(!CM.origins[g]){const o=await getJSON(G.origins).catch(()=>null);CM.origins[g]=indexOrigins(o)}
    if(!CM.tags[g])CM.tags[g]=await getJSON(G.tags).catch(()=>null);
    if(!CM.anims[g])CM.anims[g]=await getJSON(G.anims).catch(()=>null);
  }))}
function cmDecodeFrames(j){const out={};for(const[k,v]of Object.entries(j.frames||{})){const b=atob(v.b64),a=new Uint8Array(b.length);for(let i=0;i<a.length;i++)a[i]=b.charCodeAt(i);out[+k]={w:v.w,h:v.h,px:a}}return out}
function cmClass(game,f){const t=CM.tags[game];const e=t&&t.frames&&(t.frames[f]||t.frames[String(f)]);return e&&e.class&&e.class.value}

async function cmBuildLinks(){
  const cons=cmConsoleGame();
  const [am,ap,ac,fm]=await Promise.all([
    getJSON('data/anim_map.json').catch(()=>null),
    getJSON('data/anims_95pc.json').catch(()=>null),
    getJSON(cons==='94S'?'data/anims_94s.json':'data/anims_94g.json').catch(()=>null),
    getJSON('data/frame_matches.json').catch(()=>null)]);
  const toC={},toP={};
  const rank={map:3,census:1};
  const set=(p,c,how,score)=>{
    const cur=toC[p];
    if(!cur||(rank[how]||0)>(rank[cur.how]||0)||(how===cur.how&&(score||0)>(cur.score||0))){
      toC[p]={f:+c,how,score:score||0};toP[+c]={f:+p,how,score:score||0}}}
  if(am&&ap&&ac){
    const byP=Object.fromEntries((ap.anims||[]).map(a=>[a.name,a]));
    const byC=Object.fromEntries((ac.anims||[]).map(a=>[a.name,a]));
    const parse=id=>{const p=id.split('|');return {game:p[0],kind:p[1],id:p.slice(2).join('|')}};
    for(const L of am.links||[]){
      if(L.state!=='approved'||L.kind!=='spa')continue;
      const a=parse(L.a),b=parse(L.b);let P,C;
      if(a.game==='95PC'&&b.game===cons){P=byP[a.id];C=byC[b.id]}
      else if(b.game==='95PC'&&a.game===cons){P=byP[b.id];C=byC[a.id]}
      else continue;
      if(!P||!C)continue;
      for(const d of Object.keys(P.dirs||{})){
        const sd=(C.dirs||{})[d];if(!sd)continue;
        const ua=[...new Set(P.dirs[d].f||[])],ub=[...new Set(sd.f||[])];
        const aligned=typeof amAlign==='function'?amAlign(ua,ub):ua.map((x,i)=>[x,ub[i],i]).filter(t=>t[1]!=null);
        for(const[fa,fb]of aligned)if(fa!=null&&fb!=null)set(fa,fb,'map',1)
      }
    }
  }
  const tab=fm&&fm.games&&fm.games['95PC']&&fm.games['95PC'][cons];
  if(tab)for(const[pf,arr]of Object.entries(tab)){const cf=arr[0],score=arr[1]||0;set(+pf,+cf,'census',score)}
  CM.links={toC,toP,cons}}
function cmPair(){
  const src=cmSrcGame();
  let pc=CM.prev.pc,cons=CM.prev.cons,link=null;
  if(cmIsPcSrc()){
    link=CM.links&&CM.links.cons===cmConsoleGame()&&CM.links.toC[pc];
    cons=link?link.f:(CM.prev.cons!=null?CM.prev.cons:null);
  }else{
    link=CM.links&&CM.links.cons===cmConsoleGame()&&CM.links.toP[cons];
    pc=link?link.f:(CM.prev.pc!=null?CM.prev.pc:null);
  }
  return {pc,cons,link,src,dst:cmDstGame()}}

/* ---------- SPA / direction / frame ---------- */
function cmDirNames(game){const a=CM.anims[game];return (a&&a.dirs)||CM_DIRS}
function cmAnimByName(game,name){return ((CM.anims[game]&&CM.anims[game].anims)||[]).find(a=>a.name===name)||null}
function cmAnimLabel(a){return a.alias?a.alias:a.name}
function cmSeq(game,name,dir){const a=cmAnimByName(game,name);if(!a)return null;return a.dirs[dir]||a.dirs[String(dir)]||null}
function cmSeqFrames(game,name,dir){const s=cmSeq(game,name,dir);return s?[...new Set((s.f||[]).map(Number))]:[]}
function cmFindSpa(game,frame){
  const anims=(CM.anims[game]&&CM.anims[game].anims)||[];
  for(const a of anims){
    for(const[d,seq]of Object.entries(a.dirs||{})){
      const fs=(seq.f||[]).map(Number);
      const i=[...new Set(fs)].indexOf(+frame);
      if(i>=0)return {name:a.name,dir:+d,step:i}
    }
  }
  return null}
function cmApplyAnim(){
  const src=cmSrcGame(),frs=cmSeqFrames(src,CM.anim.name,CM.anim.dir);
  if(!frs.length)return;
  if(CM.anim.step>=frs.length)CM.anim.step=0;
  const f=frs[CM.anim.step];
  if(cmIsPcSrc()){CM.prev.pc=f;CM.prev.cons=(CM.links&&CM.links.toC[f])?CM.links.toC[f].f:null}
  else{CM.prev.cons=f;CM.prev.pc=(CM.links&&CM.links.toP[f])?CM.links.toP[f].f:null}}
function cmDefaultAnim(){
  const src=cmSrcGame();
  const anims=(CM.anims[src]&&CM.anims[src].anims)||[];
  const prefer=n=>{
    const a=anims.find(x=>(x.alias||x.name)===n||x.name===n);return a||null};
  const skate=prefer('SPAskate')||prefer('SPAskatewp')||anims[0];
  if(!skate){CM.prev.pc=0;CM.prev.cons=1;return}
  CM.anim.name=skate.name;
  const dirs=Object.keys(skate.dirs||{}).map(Number).sort((a,b)=>a-b);
  let dir=dirs.includes(4)?4:(dirs[0]??0),step=0;
  // Prefer a direction/frame that has a linked pair.
  const links=CM.links||{toC:{},toP:{}};
  const has=f=>cmIsPcSrc()?(links.toC[f]&&CM.frames[cmConsoleGame()]&&CM.frames[cmConsoleGame()][links.toC[f].f]):(links.toP[f]&&CM.frames['95PC']&&CM.frames['95PC'][links.toP[f].f]);
  let found=false;
  for(const d of (dirs.includes(4)?[4,...dirs]:dirs)){
    const frs=cmSeqFrames(src,skate.name,d);
    const i=frs.findIndex(has);
    if(i>=0){dir=d;step=i;found=true;break}
  }
  CM.anim.dir=dir;CM.anim.step=found?step:0;
  cmApplyAnim()}
function cmSyncAnimFromFrame(){
  const src=cmSrcGame(),f=cmIsPcSrc()?CM.prev.pc:CM.prev.cons;
  if(f==null)return;
  const hit=cmFindSpa(src,f);if(!hit)return;
  CM.anim.name=hit.name;CM.anim.dir=hit.dir;CM.anim.step=hit.step}

/* ---------- live palettes ---------- */
function cmPcBase(){const pal=new Array(256).fill([90,90,90]);for(const e of Object.values(CM.zones.P||{}))if(e.rgb)pal[e.index]=e.rgb;return pal}
function cmConsBase(game){
  const pal=new Array(256).fill([90,90,90]);
  const src=game==='94S'?((XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{}):(XP.abdulgen||{});
  for(const k in src)pal[+k]=src[k];
  return pal}
function cmIsPcMode(mode){return mode==='pcguide'||mode==='pcteam'}
function cmPortPcToConsole(pcPal,base){
  const pal=base.slice(),pri=cmPri(),block=cmPcBlock(),buckets={};
  for(const[pc,e]of Object.entries(block))if(e&&e.console!=null)(buckets[e.console]=buckets[e.console]||[]).push(+pc);
  for(const[c,pcs]of Object.entries(buckets)){
    const p=(pri[c]!=null&&pcs.includes(+pri[c]))?+pri[c]:pcs[0];
    if(pcPal[p])pal[+c]=pcPal[p]}
  return pal}
function cmPortConsoleToPc(conPal,base){
  const pal=base.slice(),block=cmPcBlock();
  for(const[pc,e]of Object.entries(block))if(e&&e.console!=null&&conPal[e.console])pal[+pc]=conPal[e.console];
  return pal}
function cmLivePal(game,mode,team,side){
  const entries=Object.values((game==='95PC'?CM.zones.P:game==='94S'?CM.zones.S:CM.zones.G)||{});
  const base=game==='95PC'?cmPcBase():cmConsBase(game);
  const lock=pal=>typeof applyObjectPal==='function'?applyObjectPal(game,pal):pal;
  if(mode==='groups')return buildPal(game,'groups',team,side,base,entries);
  if(mode==='gguide')mode=(game==='95PC'?'pcguide':game==='94S'?'snesguide':'abdulgen');
  const nativePc=game==='95PC'&&cmIsPcMode(mode);
  const nativeG=game!=='95PC'&&game!=='94S'&&(mode==='abdulgen'||mode==='gteam');
  const nativeS=game==='94S'&&mode==='snesguide';
  if(nativePc||nativeG||nativeS)return buildPal(game,mode,team,side,base,entries);
  if(cmIsPcMode(mode)&&game!=='95PC'){
    const src=buildPal('95PC',mode,team,side,cmPcBase(),Object.values(CM.zones.P||{}));
    return lock(cmPortPcToConsole(src,base))}
  if(mode==='gpcguide'&&game!=='95PC'){
    const src=buildPal('95PC','pcguide',team,side,cmPcBase(),Object.values(CM.zones.P||{}));
    return lock(cmPortPcToConsole(src,base))}
  if(mode==='gpcguide'&&game==='95PC')return buildPal('95PC','pcguide',team,side,base,entries);
  if(game==='95PC'&&!cmIsPcMode(mode)){
    const srcGame=(mode==='snesguide')?'94S':cmConsoleGame();
    const srcMode=mode==='snesguide'?'snesguide':(mode==='gteam'?'gteam':'abdulgen');
    const src=buildPal(srcGame,srcMode,team,side,cmConsBase(srcGame),Object.values((srcGame==='94S'?CM.zones.S:CM.zones.G)||{}));
    return lock(cmPortConsoleToPc(src,base))}
  return buildPal(game,mode,team,side,base,entries)}
function cmPanelPal(which){
  const game=which==='P'?'95PC':cmConsoleGame();
  const st=CM.pal[which];
  return cmLivePal(game,st.mode,st.team,st.side)}

/* ---------- select / assign ---------- */
function cmSelectPc(pc,opts){CM.selPc=pc==null?null:+pc;const e=cmEntry(CM.selPc);CM.selCons=e&&e.console!=null?e.console:CM.selCons;cmAfterSelect(opts)}
function cmSelectCons(cons,opts){
  CM.selCons=cons==null?null:+cons;
  const who=cmPcsFor(CM.selCons),pri=+cmPri()[String(CM.selCons)];
  CM.selPc=who.includes(pri)?pri:(who[0]!=null?who[0]:CM.selPc);
  cmAfterSelect(opts)}
function cmAfterSelect(opts){
  cmPaintList();cmDrawPair();
  if(opts&&opts.focus===false)return;
  cmFocusList()}
function cmFocusList(){
  const list=$('#cmlist');if(!list)return;
  const key=cmIsPcSrc()?CM.selPc:CM.selCons;
  const row=list.querySelector('.cmrow[data-z="'+key+'"]');
  if(!row)return;
  row.scrollIntoView({block:'nearest',inline:'nearest'});
  const inp=row.querySelector('.cmname');
  if(inp){try{inp.focus({preventScroll:true})}catch(e){inp.focus()}}
  else{row.tabIndex=0;try{row.focus({preventScroll:true})}catch(e){row.focus()}}}
// Keep a console zone's reverse priority pointing at a PC zone that still maps to it.
function cmFixPri(cons,prefer){
  if(cons==null)return;
  const who=cmPcsFor(cons),rp=CM.map.reverse_priority&&CM.map.reverse_priority[cmConsoleGame()==='94S'?'snes':'genesis'];
  const cur=rp?+rp[String(cons)]:NaN;
  if(!who.length){if(rp)delete rp[String(cons)];return}
  if(!who.includes(cur))cmSetPri(cons,who.includes(+prefer)?+prefer:who[0])}
// The one place the map changes: PC zone pc now maps to console zone `console` (null = unmapped). Returns the old zone.
function cmSetMap(pc,console){
  const key=String(pc);let e=cmEntry(pc);
  if(!e){e={console:null,prefill:null,prefill_from:null};(cmConsoleGame()==='94S'?CM.map.pc_to_snes:CM.map.pc_to_genesis)[key]=e}
  const old=e.console;
  e.console=console==null||console===''?null:+console;
  if(old!==e.console){cmFixPri(old);cmFixPri(e.console,pc)}
  return old}
function cmAssign(pc,console){
  const next=console==null||console===''?null:+console;
  const old=cmSetMap(pc,next);
  CM.selPc=+pc;CM.selCons=cmEntry(pc)&&cmEntry(pc).console;
  if(old===next){cmRender();return}
  cmCommit();cmRender();
  const lab=cmConsoleLabel(),nm=zoneDisplayName('95PC',pc);
  if(next==null)cmHint('95 PC #'+pc+'  '+nm+' is no longer mapped');
  else if(old!=null)cmHint('95 PC #'+pc+'  '+nm+' moved from '+lab+' #'+old+' to #'+next+'  '+zoneDisplayName(cmConsoleGame(),next));
  else cmHint('95 PC #'+pc+'  '+nm+' now maps to '+lab+' #'+next+'  '+zoneDisplayName(cmConsoleGame(),next))}
// Genesis/SNES -> PC editing: add a PC zone to a console zone, or take it off (unassigns that PC zone's mapping).
function cmAddPc(cons,pc){
  const old=cmSetMap(pc,cons);
  CM.selCons=+cons;CM.selPc=+pc;
  if(old===+cons){cmHint('95 PC #'+pc+' is already mapped to '+cmConsoleLabel()+' #'+cons);return}
  cmCommit();cmRender();
  const nm=zoneDisplayName('95PC',pc),lab=cmConsoleLabel();
  if(old!=null)cmHint('Added 95 PC #'+pc+'  '+nm+' to '+lab+' #'+cons+' (moved from #'+old+')');
  else cmHint('Added 95 PC #'+pc+'  '+nm+' to '+lab+' #'+cons)}
function cmRemovePc(cons,pc){
  const e=cmEntry(pc);if(!e||e.console!==+cons)return;
  cmSetMap(pc,null);
  if(CM.selPc===+pc)CM.selPc=cmPcsFor(cons)[0]!=null?cmPcsFor(cons)[0]:CM.selPc;
  cmCommit();cmRender();cmHint('Removed 95 PC #'+pc+'  '+zoneDisplayName('95PC',pc)+' from '+cmConsoleLabel()+' #'+cons)}
function cmTogglePri(pc){
  const e=cmEntry(pc);if(!e||e.console==null)return;
  CM.selPc=+pc;CM.selCons=e.console;
  if(+cmPri()[String(e.console)]===+pc){cmRender();return}
  cmSetPri(e.console,pc);cmCommit();cmRender();
  cmHint('Priority for '+cmConsoleLabel()+' #'+e.console+' is now 95 PC #'+pc)}
function cmHint(t){CM.hint=t;cmInfo();clearTimeout(CM.hintT);CM.hintT=setTimeout(()=>{CM.hint='';cmInfo()},4000)}
function cmCounts(){
  const b=cmPcBlock(),vals=Object.values(b).filter(e=>e&&e.console!=null);
  const dest=new Set(vals.map(e=>e.console));
  return {mapped:vals.length,dest:dest.size,uncertain:vals.filter(e=>e.uncertain).length,edited:vals.filter(e=>e.console!==e.prefill).length}}
function cmInfo(){
  const el=$('#cminfo');if(!el||!CM.map)return;
  const c=cmCounts(),lab=cmConsoleLabel();
  el.innerHTML=(CM.hint?'<b class="cmhint">'+cmEsc(CM.hint)+'</b>':c.mapped+' PC \u2192 '+c.dest+' '+lab+(c.uncertain?' \u2022 '+c.uncertain+' uncertain':'')+(c.edited?' \u2022 '+c.edited+' edited':''))+
    ' \u2022 '+(cmDirty()?'<b class="cmdirty">unsaved</b>':'saved')}

/* ---------- render ---------- */
function cmPalOptions(which){
  const skip=new Set(['gguide']);
  const cur=CM.pal[which].mode;
  let h='';
  $$('#palmode option').forEach(o=>{
    if(skip.has(o.value))return;
    h+='<option value="'+cmEsc(o.value)+'"'+(o.value===cur?' selected':'')+'>'+cmEsc(o.textContent)+'</option>'});
  return h}
function cmTeamOpts(st){
  const kind=st.mode==='gteam'?'g94':'pc95';
  const T=(kind==='g94'?XP.g94:XP.pc95)&&(kind==='g94'?XP.g94:XP.pc95).teams;
  if(!T)return '';
  const ks=Object.keys(T);const cur=ks.includes(st.team)?st.team:(ks.includes('BOS')?'BOS':ks[0]);
  st.team=cur;
  return ks.map(k=>'<option value="'+cmEsc(k)+'"'+(k===cur?' selected':'')+'>'+cmEsc(k)+'</option>').join('')}
function cmSwatch(rgb,i,tip,cls){
  return '<button type="button" data-ico-lock class="cmsw '+(cls||'')+'" style="background:'+cmCss(rgb)+';color:'+cmInk(rgb)+'" data-tip="'+cmEsc(tip||('#'+i))+'">'+i+'</button>'}
function cmPcTip(i){
  const e=cmEntry(i),rgb=cmRgbPC(i);
  let t='95 PC  #'+i+'  '+zoneDisplayName('95PC',i);
  if(rgb)t+='\nRGB '+rgb.join(', ');
  if(e&&e.console!=null)t+='\nMaps to '+cmConsoleLabel()+'  #'+e.console+'  '+zoneDisplayName(cmConsoleGame(),e.console);
  else t+='\nNot mapped yet';
  if(e&&e.uncertain)t+='\nUncertain: check this mapping';
  if(e&&e.console!=null&&+cmPri()[String(e.console)]===i)t+='\nPriority for the reverse (console \u2192 95 PC) recolour';
  return t}
function cmConsTip(i){
  const rgb=cmRgbCons(i);
  let t=cmConsoleLabel()+'  #'+i+'  '+zoneDisplayName(cmConsoleGame(),i);
  if(rgb)t+='\nRGB '+rgb.join(', ');
  const who=cmPcsFor(i);
  if(who.length)t+='\n95 PC zones that map here: '+who.map(p=>'#'+p+' '+zoneDisplayName('95PC',p)).join(', ');
  const pri=cmPri()[String(i)];if(pri!=null)t+='\nReverse priority: 95 PC #'+pri+'  '+zoneDisplayName('95PC',pri);
  return t}
function cmRowPc(pc){
  const e=cmEntry(pc)||{console:null,prefill:null};
  const sel=CM.selPc===pc,edited=e.console!==e.prefill,unc=!!e.uncertain,dest=e.console;
  const who=dest!=null?cmPcsFor(dest):[];
  const isPri=dest!=null&&+cmPri()[String(dest)]===pc;
  const opts=['<option value="">not mapped</option>'].concat(cmConsoles().map(c=>'<option value="'+c+'"'+(c===dest?' selected':'')+'>#'+c+'  '+cmEsc(zoneDisplayName(cmConsoleGame(),c))+'</option>'));
  let acts='';
  if(who.length>1&&dest!=null)acts+='<button type="button" class="cmpri'+(isPri?' on':'')+'" data-tip="When several 95 PC zones map here, this one supplies the colour for a console\u219295 PC recolour">'+(isPri?'Priority for reverse':'Use for reverse')+'</button>';
  return '<div class="cmrow'+(sel?' on':'')+(edited?' edited':'')+(unc?' uncertain':'')+'" data-z="'+pc+'" data-kind="P" data-tip="'+cmEsc(cmPcTip(pc))+'">'+
    '<div class="cmr1">'+cmSwatch(cmRgbPC(pc),pc,cmPcTip(pc),'src'+(sel?' on':''))+
    '<span class="cmlab"><input class="cmname" type="text" value="'+cmEsc(zoneDisplayName('95PC',pc))+'" data-game="95PC" data-i="'+pc+'" data-tip="Rename this 95 PC zone"></span></div>'+
    '<div class="cmr2"><span class="cmarrow">\u2192</span>'+
    (dest!=null?cmSwatch(cmRgbCons(dest),dest,cmConsTip(dest),'dest'):'<span class="cmsw dest empty" aria-hidden="true"></span>')+
    '<select class="cmdest" data-tip="'+cmEsc(cmConsoleLabel())+' zone this 95 PC colour belongs to">'+opts.join('')+'</select>'+
    (dest!=null?'<input class="cmname cmdestname" type="text" value="'+cmEsc(zoneDisplayName(cmConsoleGame(),dest))+'" data-game="'+cmConsoleGame()+'" data-i="'+dest+'" data-tip="Rename this '+cmEsc(cmConsoleLabel())+' zone">':'')+
    (unc?'<span class="cmunc">uncertain</span>':'')+acts+'</div></div>'}
function cmRowCons(cons){
  const who=cmPcsFor(cons),pri=+cmPri()[String(cons)],sel=CM.selCons===cons;
  const unc=who.some(p=>{const e=cmEntry(p);return e&&e.uncertain});
  const opts=who.length?who.map(p=>'<option value="'+p+'"'+(p===pri?' selected':'')+'>#'+p+'  '+cmEsc(zoneDisplayName('95PC',p))+'</option>').join(''):'<option value="">none mapped</option>';
  const shown=who.filter(p=>CM.showExtras||p<=191);
  const priPc=who.includes(pri)?pri:who[0];
  // Neutral chips (no zone colours, so no red next to green): number + name, star = priority, x = remove.
  const chips=shown.map(p=>'<span class="cmchip'+(p===priPc?' pri':'')+(p===CM.selPc?' on':'')+'" data-pc="'+p+'">'+
    '<button type="button" data-ico-lock class="cmchipsel" data-tip="'+cmEsc(cmPcTip(p))+'">'+(p===priPc?'\u2605 ':'')+'#'+p+' '+cmEsc(zoneDisplayName('95PC',p))+'</button>'+
    '<button type="button" data-ico-lock class="cmchipx" data-tip="Remove: 95 PC #'+p+' will no longer map to this '+cmEsc(cmConsoleLabel())+' zone">\u00d7</button></span>').join('');
  return '<div class="cmrow'+(sel?' on':'')+(unc?' uncertain':'')+'" data-z="'+cons+'" data-kind="C" data-tip="'+cmEsc(cmConsTip(cons))+'">'+
    '<div class="cmr1">'+cmSwatch(cmRgbCons(cons),cons,cmConsTip(cons),'src'+(sel?' on':''))+
    '<span class="cmlab"><input class="cmname" type="text" value="'+cmEsc(zoneDisplayName(cmConsoleGame(),cons))+'" data-game="'+cmConsoleGame()+'" data-i="'+cons+'" data-tip="Rename this '+cmEsc(cmConsoleLabel())+' zone"></span></div>'+
    '<div class="cmr2"><span class="cmarrow" data-tip="Priority: the PC zone this zone recolours to">\u2192</span>'+
    (priPc!=null?cmSwatch(cmRgbPC(priPc),priPc,cmPcTip(priPc),'dest'):'<span class="cmsw dest empty"></span>')+
    '<select class="cmpripick" data-tip="95 PC zone this '+cmEsc(cmConsoleLabel())+' zone recolours to (reverse priority)">'+opts+'</select>'+
    (priPc!=null?'<input class="cmname cmdestname" type="text" value="'+cmEsc(zoneDisplayName('95PC',priPc))+'" data-game="95PC" data-i="'+priPc+'" data-tip="Rename this 95 PC zone">':'')+
    '</div><div class="cmchips">'+(chips||'<span class="cmunmap">no PC zones map here</span>')+'</div>'+
    '</div>'}

function cmSpaOptions(){
  const src=cmSrcGame(),anims=(CM.anims[src]&&CM.anims[src].anims)||[];
  let h='';
  for(const a of anims){
    const any=Object.values(a.dirs||{}).some(s=>(s.f||[]).length);
    if(!any)continue;
    const lab=a.alias?a.alias+'  ('+a.name+')':a.name;
    h+='<option value="'+cmEsc(a.name)+'"'+(a.name===CM.anim.name?' selected':'')+'>'+cmEsc(lab)+'</option>'}
  return h}
function cmDirButtons(){
  const src=cmSrcGame(),names=cmDirNames(src),a=cmAnimByName(src,CM.anim.name);
  let h='';
  for(let d=0;d<8;d++){
    const seq=a&&(a.dirs[d]||a.dirs[String(d)]);
    const on=CM.anim.dir===d,empty=!seq||!(seq.f||[]).length;
    h+='<button type="button" class="cmdir'+(on?' on':'')+'" data-d="'+d+'" '+(empty?'disabled':'')+' data-tip="'+cmEsc(names[d]||('dir '+d))+'">'+cmEsc(names[d]||d)+'</button>'}
  return h}
function cmFrameOptions(){
  const src=cmSrcGame(),frs=cmSeqFrames(src,CM.anim.name,CM.anim.dir);
  return frs.map((f,i)=>'<option value="'+i+'"'+(i===CM.anim.step?' selected':'')+'>'+(i+1)+' / '+frs.length+'  #'+f+'</option>').join('')}

function cmPickIsOn(z){
  if(cmIsPcSrc()){const e=CM.selPc!=null&&cmEntry(CM.selPc);return !!(e&&e.console===z)}
  return CM.selCons!=null&&cmPcsFor(CM.selCons).includes(z)}
function cmTargetZones(){
  if(cmIsPcSrc())return cmConsoles();
  const {groups,extra}=cmPcList();const a=[];for(const[,idxs]of groups)a.push(...idxs);return a.concat(extra)}
function cmPickAdd(z){
  if(cmIsPcSrc()){
    if(CM.selPc==null){cmHint('Select a 95 PC zone in the list first');return}
    cmAssign(CM.selPc,z);return}
  if(CM.selCons==null){cmHint('Select a '+cmConsoleLabel()+' zone in the list first');return}
  if(cmPcsFor(CM.selCons).includes(z)){CM.selPc=z;cmPaintList();cmDrawPair();cmHint('Focused 95 PC #'+z+'  '+zoneDisplayName('95PC',z));return}
  cmAddPc(CM.selCons,z)}
function cmPickHtml(){
  const tgt=cmIsPcSrc()?'C':'P';
  const lab=cmIsPcSrc()?'Add a '+cmConsoleLabel()+' zone':'Add a 95 PC zone';
  const open=CM.pickOpen!==false;
  const cells=cmTargetZones().map(i=>{
    const rgb=tgt==='P'?cmRgbPC(i):cmRgbCons(i);
    const name=zoneDisplayName(tgt==='P'?'95PC':cmConsoleGame(),i);
    const tip=tgt==='P'?cmPcTip(i):cmConsTip(i);
    return '<button type="button" data-ico-lock class="cmpick'+(cmPickIsOn(i)?' on':'')+'" data-z="'+i+'" data-kind="'+tgt+'" data-tip="'+cmEsc(tip)+'">'+
      '<span class="cmsw" style="background:'+cmCss(rgb)+';color:'+cmInk(rgb)+'" data-ico-lock>'+i+'</span>'+
      '<span class="cmpickn">'+cmEsc(name)+'</span></button>'}).join('');
  return '<div id="cmpicker"'+(open?' class="open"':'')+'>'+
    '<button type="button" id="cmpicktog" data-tip="Hover a zone to preview its dotted outline on the target sprite. Click to add it to the selected row (or set that console zone, in a PC\u2192console view).">'+cmEsc(lab)+(open?' \u25be':' \u25b8')+'</button>'+
    '<div id="cmpickgrid">'+cells+'</div></div>'}

function cmRender(){
  if(!CM.open||!CM.map)return;
  const teamP=CM.pal.P.mode==='pcteam'||CM.pal.P.mode==='gteam';
  const teamC=CM.pal.C.mode==='gteam'||CM.pal.C.mode==='pcteam';
  const pair=cmPair();
  const linkNote=pair.link?(pair.link.how==='map'?'Linked through the Animation Map (approved SPA alignment).':'Census frame match'+(pair.link.score!=null?' (score '+pair.link.score.toFixed(2)+')':'.')):(pair.pc==null||pair.cons==null?'No linked frame for this step.':'');
  const leftG=cmIsPcSrc()?'P':'C', rightG=cmIsPcSrc()?'C':'P';
  const leftLab=cmSrcLabel(),rightLab=cmDstLabel();
  const leftF=cmIsPcSrc()?pair.pc:pair.cons,rightF=cmIsPcSrc()?pair.cons:pair.pc;
  $('#cmtop').innerHTML=
    '<label class="cmcompact">Mapping <select id="cmdir" data-tip="Which mapping you are looking at. All four are views of the same stored 95 PC \u2192 console map.">'+
      CM_DIR_OPTS.map(([v,l])=>'<option value="'+v+'"'+(CM.dir===v?' selected':'')+'>'+l+'</option>').join('')+'</select></label>'+
    '<label class="cmcompact" data-tip="Outline every colour zone (off by default). Hover is a thin dotted outline; selection is a heavy solid outline."><input type="checkbox" id="cmoutall"'+(CM.outlineAll?' checked':'')+'> Outline all zones</label>'+
    '<label class="cmcompact" data-tip="Dim every pixel that is not in a highlighted zone, as in Colour Zones."><input type="checkbox" id="cmdim"'+(CM.dimOthers?' checked':'')+'> Dim others</label>'+
    '<label class="cmcompact czdimamt" data-tip="Dim strength for pixels that are not in a highlighted zone. 0% = real colours, 100% = fully dimmed. Same control as Colour Zones.">Dim <input type="range" id="cmdimamt" min="0" max="100" value="'+Math.round(CM.dimAmt*100)+'" step="1" '+(CM.dimOthers?'':'disabled')+'> <span id="cmdimamtv">'+Math.round(CM.dimAmt*100)+'%</span></label>'+
    '<label class="cmcompact czdimamt" data-tip="How strongly to tint highlighted zones in the Colour Zones highlight colours. 0% = real colours, 100% = full highlight colour (as in Colour Zones).">Highlight <input type="range" id="cmhiamt" min="0" max="100" value="'+Math.round(CM.hiAmt*100)+'" step="1"> <span id="cmhiamtv">'+Math.round(CM.hiAmt*100)+'%</span></label>'+
    '<button type="button" id="cmfit" data-tip="Reset zoom and pan so both sprites fit, origin-aligned.">Fit</button>'+
    '<p id="cminfo"></p>';
  const legend=cmIsPcSrc()
    ?'<b>Swatch</b> = 95 PC zone \u2022 <b>\u2192</b> = the one '+cmEsc(cmConsoleLabel())+' zone it maps to. Click a zone on the '+cmEsc(cmConsoleLabel())+' sprite or in the list below to assign it.'
    :'<b>Swatch</b> = '+cmEsc(cmConsoleLabel())+' zone \u2022 <b>\u2192</b> = priority PC zone \u2022 <b>Chips</b> = PC zones mapped here (\u2605 priority, \u00d7 removes). Hover a chip to preview it; click to focus it. Add a zone from the list below or by clicking the 95 PC sprite.';
  let list='';
  if(cmIsPcSrc()){
    const {groups,extra}=cmPcList();
    for(const[title,idxs]of groups)list+='<div class="cmpcgrp"><b>'+cmEsc(title)+'</b>'+idxs.map(cmRowPc).join('')+'</div>';
    if(extra.length)list+='<div class="cmpcgrp"><b>Also mapped</b>'+extra.map(cmRowPc).join('')+'</div>';
  }else{
    list+='<div class="cmpcgrp"><b>'+cmEsc(cmConsoleLabel())+' zones</b>'+cmConsoles().map(cmRowCons).join('')+'</div>';
  }
  const w=CM.sideW||320;
  $('#cmbody').innerHTML=
    '<aside id="cmside" style="width:'+w+'px;flex:0 0 '+w+'px">'+
      '<div id="cmhandle" data-tip="Drag to resize this pane"></div>'+
      '<div class="cmpals">'+
        '<label class="cmpal"><b>95 PC palette</b><select id="cmpalP">'+cmPalOptions('P')+'</select>'+
          '<select id="cmteamP" '+(teamP?'':'hidden')+'>'+cmTeamOpts(CM.pal.P)+'</select>'+
          '<select id="cmsideP" '+(teamP?'':'hidden')+'><option value="home"'+(CM.pal.P.side==='home'?' selected':'')+'>Home</option><option value="away"'+(CM.pal.P.side==='away'?' selected':'')+'>Away</option></select></label>'+
        '<label class="cmpal"><b>'+cmEsc(cmConsoleLabel())+' palette</b><select id="cmpalC">'+cmPalOptions('C')+'</select>'+
          '<select id="cmteamC" '+(teamC?'':'hidden')+'>'+cmTeamOpts(CM.pal.C)+'</select>'+
          '<select id="cmsideC" '+(teamC?'':'hidden')+'><option value="home"'+(CM.pal.C.side==='home'?' selected':'')+'>Home</option><option value="away"'+(CM.pal.C.side==='away'?' selected':'')+'>Away</option></select></label>'+
      '</div>'+
      '<div class="cmlegend">'+legend+'</div>'+
      '<div id="cmlist">'+list+'</div>'+
      cmPickHtml()+
      '<p class="cmtyped"><label><input type="checkbox" id="cmextras"'+(CM.showExtras?' checked':'')+'> Show other console indices</label></p>'+
    '</aside>'+
    '<div id="cmmain">'+
      '<div id="cmstage">'+
        '<div class="cmpanel" data-side="'+leftG+'"><div class="cmplab">'+cmEsc(leftLab)+'</div><div class="cmcvwrap"><canvas id="cmcvL"></canvas></div><div class="cmfrm">'+(leftF!=null?'#'+leftF:'no frame')+'</div></div>'+
        '<div class="cmpanel" data-side="'+rightG+'"><div class="cmplab">'+cmEsc(rightLab)+'</div><div class="cmcvwrap"><canvas id="cmcvR"></canvas></div><div class="cmfrm">'+(rightF!=null?'#'+rightF:'no linked frame')+'</div></div>'+
      '</div>'+
      '<div id="cmbar">'+
        '<label class="cmcompact">SPA <select id="cmspa" data-tip="Animation (SPA) on the '+cmEsc(leftLab)+' side. The other side follows a linked pair when one exists.">'+cmSpaOptions()+'</select></label>'+
        '<span class="cmdirs" role="group" aria-label="Direction">'+cmDirButtons()+'</span>'+
        '<label class="cmcompact">Frame <select id="cmframe" data-tip="Frame within this SPA and direction.">'+cmFrameOptions()+'</select></label>'+
        '<span class="cmlinknote">'+cmEsc(linkNote)+'</span>'+
      '</div>'+
    '</div>';
  cmBind();cmInfo();cmWireSide();
  CM.view.user=false;
  requestAnimationFrame(()=>{cmFit(false);cmDrawPair();cmFocusList()})}

function cmBind(){
  $('#cmdir').onchange=async()=>{
    const d=$('#cmdir').value;if(d===CM.dir)return;
    const prevCons=cmConsoleGame();
    CM.dir=d;
    if(cmConsoleGame()!==prevCons){
      CM.pal.C.mode=cmConsoleGame()==='94S'?'snesguide':'abdulgen';
      await cmBuildLinks()}
    cmDefaultAnim();cmRender()};
  $('#cmoutall').onchange=()=>{CM.outlineAll=$('#cmoutall').checked;cmDrawPair()};
  $('#cmdim').onchange=()=>{CM.dimOthers=$('#cmdim').checked;$('#cmdimamt').disabled=!CM.dimOthers;cmDrawPair()};
  const hookRange=(id,key,lab)=>{const el=$(id);if(!el)return;el.oninput=()=>{CM[key]=+el.value/100;$(lab).textContent=Math.round(+el.value)+'%';cmDrawPair()}};
  hookRange('#cmdimamt','dimAmt','#cmdimamtv');hookRange('#cmhiamt','hiAmt','#cmhiamtv');
  $('#cmfit').onclick=()=>cmFit(true);
  const hookPal=(which,modeId,teamId,sideId)=>{
    const mode=$(modeId),team=$(teamId),side=$(sideId);
    const apply=()=>{
      CM.pal[which].mode=mode.value;
      const need=CM.pal[which].mode==='gteam'||CM.pal[which].mode==='pcteam';
      team.hidden=side.hidden=!need;
      if(need){CM.pal[which].team=team.value;CM.pal[which].side=side.value;
        const html=cmTeamOpts(CM.pal[which]);if(team.innerHTML!==html){team.innerHTML=html;team.value=CM.pal[which].team}}
      cmDrawPair()};
    mode.onchange=apply;if(team)team.onchange=apply;if(side)side.onchange=apply};
  hookPal('P','#cmpalP','#cmteamP','#cmsideP');hookPal('C','#cmpalC','#cmteamC','#cmsideC');
  $('#cmextras').onchange=()=>{CM.showExtras=$('#cmextras').checked;cmRender()};
  $('#cmspa').onchange=()=>{CM.anim.name=$('#cmspa').value;
    const frs=cmSeqFrames(cmSrcGame(),CM.anim.name,CM.anim.dir);
    if(!frs.length){const a=cmAnimByName(cmSrcGame(),CM.anim.name);const d=Object.keys((a&&a.dirs)||{}).map(Number).find(x=>cmSeqFrames(cmSrcGame(),CM.anim.name,x).length);if(d!=null)CM.anim.dir=d}
    CM.anim.step=0;cmApplyAnim();cmRender()};
  $$('#cmbar .cmdir').forEach(b=>b.onclick=()=>{CM.anim.dir=+b.dataset.d;CM.anim.step=0;cmApplyAnim();cmRender()});
  $('#cmframe').onchange=()=>{CM.anim.step=+$('#cmframe').value;cmApplyAnim();cmDrawPair();cmPaintBar()};
  $$('#cmlist .cmrow').forEach(row=>{
    const z=+row.dataset.z,kind=row.dataset.kind;
    row.addEventListener('click',e=>{if(e.target.closest('input,select,button'))return;kind==='P'?cmSelectPc(z):cmSelectCons(z)});
    row.addEventListener('mouseenter',()=>{CM.hover={kind,zone:z};cmDrawPair()});
    row.addEventListener('mouseleave',()=>{if(CM.hover&&CM.hover.zone===z){CM.hover=null;cmDrawPair()}});
    const dest=row.querySelector('.cmdest');if(dest)dest.onchange=()=>cmAssign(z,dest.value===''?null:+dest.value);
    const pri=row.querySelector('.cmpri');if(pri)pri.onclick=e=>{e.stopPropagation();cmTogglePri(z)};
    const pripick=row.querySelector('.cmpripick');if(pripick)pripick.onchange=()=>{
      if(pripick.value==='')return;const pc=+pripick.value;
      if(+cmPri()[String(z)]===pc)return;
      cmSetPri(z,pc);CM.selCons=z;CM.selPc=pc;cmCommit();cmRender();
      cmHint('Priority for '+cmConsoleLabel()+' #'+z+' is now 95 PC #'+pc)};
    row.querySelectorAll('.cmname').forEach(name=>{
      name.onclick=e=>e.stopPropagation();
      name.onchange=()=>{const v=name.value.trim();if(!v)return;
        const g=name.dataset.game,i=+name.dataset.i;if(zoneDisplayName(g,i)===v)return;
        cmSetName(g,i,v);cmCommit();cmRender();cmHint('Renamed '+g+' #'+i+' to '+v)}});
    const srcSw=row.querySelector('.cmsw.src');if(srcSw)srcSw.onclick=e=>{e.stopPropagation();kind==='P'?cmSelectPc(z):cmSelectCons(z)};
    row.querySelectorAll('.cmsw.dest').forEach(sw=>{
      const dz=+sw.textContent;
      sw.onclick=e=>{e.stopPropagation();if(kind==='C')cmSelectPc(dz);else cmSelectCons(dz)};
      sw.addEventListener('mouseenter',e=>{e.stopPropagation();CM.hover={kind:kind==='C'?'P':'C',zone:dz};cmDrawPair()});
      sw.addEventListener('mouseleave',()=>{CM.hover={kind,zone:z};cmDrawPair()})});
    row.querySelectorAll('.cmchip').forEach(ch=>{
      const pc=+ch.dataset.pc;
      ch.querySelector('.cmchipsel').onclick=e=>{e.stopPropagation();CM.selCons=z;CM.selPc=pc;cmPaintList();cmDrawPair()};
      ch.querySelector('.cmchipx').onclick=e=>{e.stopPropagation();cmRemovePc(z,pc)};
      ch.addEventListener('mouseenter',e=>{e.stopPropagation();CM.hover={kind:'P',zone:pc};cmDrawPair()});
      ch.addEventListener('mouseleave',()=>{CM.hover={kind:'C',zone:z};cmDrawPair()})});
  });
  const tog=$('#cmpicktog');if(tog)tog.onclick=()=>{CM.pickOpen=CM.pickOpen===false;cmRender()};
  $$('#cmpickgrid .cmpick').forEach(b=>{
    const z=+b.dataset.z,kind=b.dataset.kind;
    b.addEventListener('mouseenter',()=>{CM.hover={kind,zone:z};cmDrawPair()});
    b.addEventListener('mouseleave',()=>{if(CM.hover&&CM.hover.kind===kind&&CM.hover.zone===z){CM.hover=null;cmDrawPair()}});
    b.onclick=()=>cmPickAdd(z)});
  cmBindCanvas($('#cmcvL'));cmBindCanvas($('#cmcvR'));
  if(CM._ro)CM._ro.disconnect();
  const stage=$('#cmstage');
  if(stage&&typeof ResizeObserver!=='undefined'){CM._ro=new ResizeObserver(()=>{if(!CM.view.user)cmFit(false);cmDrawPair()});CM._ro.observe(stage)}
}
function cmPaintBar(){
  const fr=$('#cmframe');if(fr){const cur=fr.value;fr.innerHTML=cmFrameOptions();if([...fr.options].some(o=>o.value===cur))fr.value=cur}
  const note=$('#cmbar .cmlinknote');if(note){const pair=cmPair();note.textContent=pair.link?(pair.link.how==='map'?'Linked through the Animation Map (approved SPA alignment).':'Census frame match'+(pair.link.score!=null?' (score '+pair.link.score.toFixed(2)+')':'.')):(pair.pc==null||pair.cons==null?'No linked frame for this step.':'')}
  const cap=side=>{const p=document.querySelector('.cmpanel[data-side="'+side+'"] .cmfrm');const pair=cmPair();if(!p)return;
    if(side==='P')p.textContent=pair.pc!=null?'#'+pair.pc:'no linked frame';
    else p.textContent=pair.cons!=null?'#'+pair.cons:'no linked frame'};
  cap('P');cap('C')}
function cmPaintList(){
  $$('#cmlist .cmrow').forEach(r=>{
    const z=+r.dataset.z,kind=r.dataset.kind;
    const on=kind==='P'?CM.selPc===z:CM.selCons===z;
    r.classList.toggle('on',on);
    const sw=r.querySelector('.cmsw.src');if(sw)sw.classList.toggle('on',on);
  });
  $$('#cmlist .cmchip').forEach(ch=>ch.classList.toggle('on',+ch.dataset.pc===CM.selPc));
  $$('#cmpickgrid .cmpick').forEach(b=>b.classList.toggle('on',cmPickIsOn(+b.dataset.z)));
  cmPaintHover();cmInfo()}
function cmPaintHover(){
  $$('#cmlist .cmrow').forEach(r=>{
    const z=+r.dataset.z,kind=r.dataset.kind;
    const hov=!!(CM.hover&&CM.hover.kind===kind&&CM.hover.zone===z);
    r.classList.toggle('hov',hov&&!r.classList.contains('on'))});
  $$('#cmlist .cmchip').forEach(ch=>{
    const hov=!!(CM.hover&&CM.hover.kind==='P'&&CM.hover.zone===+ch.dataset.pc);
    ch.classList.toggle('hov',hov&&!ch.classList.contains('on'))});
  $$('#cmpickgrid .cmpick').forEach(b=>{
    const hov=!!(CM.hover&&CM.hover.kind===b.dataset.kind&&CM.hover.zone===+b.dataset.z);
    b.classList.toggle('hov',hov&&!b.classList.contains('on'))})}
function cmWireSide(){
  const h=$('#cmhandle'),side=$('#cmside');if(!h||!side)return;
  const MIN=220,MAX=()=>Math.max(MIN,Math.min(560,Math.floor(innerWidth*0.5)));
  const apply=w=>{w=Math.max(MIN,Math.min(MAX(),Math.round(w)));CM.sideW=w;side.style.width=w+'px';side.style.flex='0 0 '+w+'px';return w};
  let drag=null;
  h.onmousedown=e=>{if(e.button!==0)return;e.preventDefault();drag={x:e.clientX,w:CM.sideW||side.offsetWidth};h.classList.add('drag');document.body.classList.add('cmsidedrag')};
  const move=e=>{if(!drag)return;apply(drag.w+(e.clientX-drag.x));if(!CM.view.user)cmFit(false);cmDrawPair()};
  const up=()=>{if(!drag)return;drag=null;h.classList.remove('drag');document.body.classList.remove('cmsidedrag')};
  addEventListener('mousemove',move);addEventListener('mouseup',up);
}

/* ---------- sprites: zoom/pan + Colour Zones outlines / dim ---------- */
function cmOrigin(game,f,fr){
  const o=CM.origins[game]&&(CM.origins[game][f]||CM.origins[game][+f]);
  return o?o:[Math.floor((fr.w||1)/2),Math.floor((fr.h||1)/2)]}
function cmUnionBox(pair){
  let L=4,T=4,R=4,B=4;
  const acc=(game,f)=>{const fr=f!=null&&CM.frames[game]&&CM.frames[game][f];if(!fr)return;
    const[ox,oy]=cmOrigin(game,f,fr);L=Math.max(L,ox);T=Math.max(T,oy);R=Math.max(R,fr.w-ox);B=Math.max(B,fr.h-oy)};
  acc('95PC',pair.pc);acc(cmConsoleGame(),pair.cons);
  return {L,T,R,B,cw:L+R,ch:T+B}}
function cmFit(redraw){
  const wrap=$('#cmcvL')&&$('#cmcvL').parentElement;if(!wrap)return;
  const W=Math.max(80,wrap.clientWidth),H=Math.max(80,wrap.clientHeight);
  const box=cmUnionBox(cmPair()),pad=16;
  const z=Math.max(4,Math.min(48,Math.floor(Math.min((W-pad)/Math.max(1,box.cw),(H-pad)/Math.max(1,box.ch)))));
  const cx=(-box.L+box.R)/2,cy=(-box.T+box.B)/2;
  CM.view.z=z;CM.view.panX=-cx*z;CM.view.panY=-cy*z;CM.view.user=false;
  if(redraw!==false)cmDrawPair()}
function cmHlFor(side){
  // Highlight fill: the picked zone plus every mapped partner, so the group stays visible.
  if(side==='P'){
    if(cmIsPcSrc())return CM.selPc!=null?[CM.selPc]:[];
    return CM.selCons!=null?cmPcsFor(CM.selCons):[]}
  if(cmIsPcSrc()){const e=CM.selPc!=null&&cmEntry(CM.selPc);return e&&e.console!=null?[e.console]:[]}
  return CM.selCons!=null?[CM.selCons]:[]}
function cmSelFor(side){
  // Heavy selected outline: the focused zone on this sprite (the clicked chip, not every mapped PC zone).
  if(side==='P')return CM.selPc!=null?[CM.selPc]:[];
  if(cmIsPcSrc()){const e=CM.selPc!=null&&cmEntry(CM.selPc);return e&&e.console!=null?[e.console]:[]}
  return CM.selCons!=null?[CM.selCons]:[]}
function cmHoverFor(side){
  if(!CM.hover)return null;
  if(CM.hover.kind==='P'&&side==='P')return CM.hover.zone;
  if(CM.hover.kind==='C'&&side==='C')return CM.hover.zone;
  return null}
// Edges are cached per decoded frame object (WeakMap), never by size: different frames of the same size
// used to share one cache entry and drew another frame's outline.
const CM_EDGES=new WeakMap();
function cmEdges(fr,zone){
  let per=CM_EDGES.get(fr);if(!per){per=new Map();CM_EDGES.set(fr,per)}
  let a=per.get(zone);if(a)return a;
  const w=fr.w,h=fr.h,px=fr.px;a=[];
  for(let i=0;i<px.length;i++){if(px[i]!==zone)continue;const x=i%w,y=(i/w)|0;
    if(y===0||px[i-w]!==zone)a.push(x,y,x+1,y);if(y===h-1||px[i+w]!==zone)a.push(x,y+1,x+1,y+1);
    if(x===0||px[i-1]!==zone)a.push(x,y,x,y+1);if(x===w-1||px[i+1]!==zone)a.push(x+1,y,x+1,y+1)}
  per.set(zone,a);return a}
function cmDimTo(c,a){const y=(c[0]*.3+c[1]*.59+c[2]*.11)*.28+16;return a>=1?[y,y,y]:a<=0?c.slice():c.map(ch=>ch+(y-ch)*a)}
function cmMix(c,t,a){return a<=0?c.slice():a>=1?t.slice():c.map((q,i)=>Math.round(q+(t[i]-q)*a))}
function cmDrawPair(){
  if(!CM.open)return;
  const pair=cmPair();
  const left=cmIsPcSrc()?'P':'C',right=cmIsPcSrc()?'C':'P';
  const draw=(id,side)=>{
    const game=side==='P'?'95PC':cmConsoleGame();
    const f=side==='P'?pair.pc:pair.cons;
    const fr=f!=null&&CM.frames[game]&&CM.frames[game][f];
    const pal=cmPanelPal(side);
    const tr=side==='P'?255:0;
    cmDrawSprite($(id),fr,pal,tr,{game,f,side});
    const cap=document.querySelector('.cmpanel[data-side="'+side+'"] .cmfrm');
    if(cap)cap.textContent=f!=null?'#'+f:'no linked frame';
  };
  draw('#cmcvL',left);draw('#cmcvR',right);cmPaintHover()}
function cmDrawSprite(cv,fr,pal,tr,opt){
  if(!cv)return;
  const wrap=cv.parentElement,W=Math.max(40,wrap.clientWidth||200),H=Math.max(40,wrap.clientHeight||200);
  const dpr=window.devicePixelRatio||1;
  if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr)}
  cv.style.width=W+'px';cv.style.height=H+'px';
  const ctx=cv.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.imageSmoothingEnabled=false;
  ctx.fillStyle='#101010';ctx.fillRect(0,0,W,H);
  const z=CM.view.z,ox=W/2+CM.view.panX,oy=H/2+CM.view.panY;
  if(!fr){cv._cm=null;return}
  const[orx,ory]=cmOrigin(opt.game,opt.f,fr);
  const x0=ox-orx*z,y0=oy-ory*z;
  cv._cm={fr,tr,z,x0,y0,orx,ory,side:opt.side,game:opt.game,f:opt.f,W,H};
  ctx.fillStyle='#242424';ctx.fillRect(x0,y0,fr.w*z,fr.h*z);
  const hl=cmHlFor(opt.side),sel=cmSelFor(opt.side),hov=cmHoverFor(opt.side);
  const dim=CM.dimOthers&&hl.length>0,amt=CM.dimAmt,hiAmt=CM.hiAmt;
  const cols=(typeof CZ_HL!=='undefined'?CZ_HL:[[255,212,0],[0,229,255],[255,110,199],[255,255,255],[230,159,0],[77,157,255]]);
  const tmp=document.createElement('canvas');tmp.width=fr.w;tmp.height=fr.h;
  const im=tmp.getContext('2d').createImageData(fr.w,fr.h),d=im.data;
  for(let i=0;i<fr.px.length;i++){
    const v=fr.px[i],o=i*4;
    if(v===tr){d[o]=16;d[o+1]=16;d[o+2]=16;d[o+3]=255;continue}
    let c=(pal[v]||[160,160,160]).slice();
    const h=hl.length?hl.indexOf(v):-1;
    if(h>=0)c=cmMix(c,cols[h%cols.length],hiAmt);
    else if(dim)c=cmDimTo(c,amt);
    d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}
  tmp.getContext('2d').putImageData(im,0,0);
  ctx.imageSmoothingEnabled=false;ctx.mozImageSmoothingEnabled=false;ctx.webkitImageSmoothingEnabled=false;
  ctx.drawImage(tmp,0,0,fr.w,fr.h,x0,y0,fr.w*z,fr.h*z);
  const stroke=(zone,kind)=>{if(zone==null)return;cmStrokeOutline(ctx,cmEdges(fr,zone),x0,y0,z,kind)};
  if(CM.outlineAll){
    const seen=new Set();
    for(let i=0;i<fr.px.length;i++){const v=fr.px[i];if(v===tr||seen.has(v))continue;seen.add(v);if(!sel.includes(v)&&v!==hov)stroke(v,'all')}}
  for(const zi of sel)stroke(zi,'sel');
  if(hov!=null&&!sel.includes(hov))stroke(hov,'hover')}
// Hover is a thin dotted outline; selected is a heavy solid (black + yellow) double stroke.
// Distinguished by thickness and pattern, not hue alone; no red/green. Dark under-stroke so it reads on any fill.
function cmStrokeOutline(ctx,e,sx,sy,z,kind){
  if(!e.length)return;ctx.save();ctx.beginPath();
  for(let i=0;i<e.length;i+=4){ctx.moveTo(sx+e[i]*z,sy+e[i+1]*z);ctx.lineTo(sx+e[i+2]*z,sy+e[i+3]*z)}
  ctx.lineCap='round';ctx.lineJoin='round';
  if(kind==='sel'){
    const w=z>=16?4:z>=12?3.25:z>=8?2.6:z>=6?2:1.4,under=z>=8?2.2:1.2;
    ctx.setLineDash([]);
    ctx.lineWidth=w+under;ctx.strokeStyle='rgba(0,0,0,.95)';ctx.stroke();
    ctx.lineWidth=w;ctx.strokeStyle='#F0E442';ctx.stroke();
    ctx.lineWidth=Math.max(1,w*0.35);ctx.strokeStyle='#101418';ctx.stroke()}
  else if(kind==='hover'){
    const w=z>=16?2:z>=12?1.6:z>=8?1.25:1,under=z>=8?1.2:.7;
    ctx.setLineDash([]);
    ctx.lineWidth=w+under;ctx.strokeStyle='rgba(0,0,0,.88)';ctx.stroke();
    ctx.lineWidth=w;ctx.strokeStyle='#ffffff';
    ctx.setLineDash([Math.max(1.2,z*0.22),Math.max(2.4,z*0.6)]);ctx.stroke()}
  else{
    const w=z>=16?2:z>=8?1.4:1;
    ctx.setLineDash([]);
    ctx.lineWidth=w+1;ctx.strokeStyle='rgba(0,0,0,.7)';ctx.stroke();
    ctx.lineWidth=w;ctx.strokeStyle='#d0d0d0';
    ctx.setLineDash([.1,w*3.15]);ctx.stroke()}
  ctx.restore()}
function cmHit(cv,e){
  const d=cv._cm;if(!d)return null;
  const r=cv.getBoundingClientRect();
  const mx=e.clientX-r.left,my=e.clientY-r.top;
  const px=Math.floor((mx-d.x0)/d.z),py=Math.floor((my-d.y0)/d.z);
  if(px<0||py<0||px>=d.fr.w||py>=d.fr.h)return null;
  const v=d.fr.px[py*d.fr.w+px];if(v===d.tr)return null;
  return {x:px,y:py,v,side:d.side,game:d.game}}
function cmBindCanvas(cv){
  if(!cv)return;
  cv.addEventListener('wheel',e=>{
    e.preventDefault();
    const d=cv._cm;if(!d)return;
    const r=cv.getBoundingClientRect();
    const mx=e.clientX-r.left,my=e.clientY-r.top;
    const z=CM.view.z,worldX=(mx-(d.W/2+CM.view.panX))/z,worldY=(my-(d.H/2+CM.view.panY))/z;
    const z2=Math.max(2,Math.min(64,z*(e.deltaY<0?1.12:1/1.12)));
    CM.view.z=z2;CM.view.panX=mx-d.W/2-worldX*z2;CM.view.panY=my-d.H/2-worldY*z2;CM.view.user=true;
    cmDrawPair()},{passive:false});
  let drag=null;
  cv.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;
    cv.setPointerCapture(e.pointerId);
    drag={x:e.clientX,y:e.clientY,panX:CM.view.panX,panY:CM.view.panY,moved:false}});
  cv.addEventListener('pointermove',e=>{
    if(drag){
      const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
      if(!drag.moved&&dx*dx+dy*dy>16)drag.moved=true;
      if(drag.moved){CM.view.panX=drag.panX+dx;CM.view.panY=drag.panY+dy;CM.view.user=true;cmDrawPair();cv.style.cursor='grabbing'}
      return}
    const h=cmHit(cv,e);
    const next=h?{kind:h.side,zone:h.v}:null;
    const same=(!next&&!CM.hover)||(next&&CM.hover&&next.kind===CM.hover.kind&&next.zone===CM.hover.zone);
    if(!same){CM.hover=next;cmDrawPair()}
    if(h){const t=h.side==='P'?cmPcTip(h.v):cmConsTip(h.v);if(typeof showTip==='function')showTip('Pixel ('+h.x+', '+h.y+')\n'+t,e)}
    else if(typeof tip!=='undefined')tip.style.display='none';
    cv.style.cursor=h?'crosshair':'grab'});
  const end=e=>{
    if(!drag)return;
    const moved=drag.moved;drag=null;cv.style.cursor='grab';
    if(moved)return;
    const h=cmHit(cv,e);
    if(!h)return;
    const src=cmIsPcSrc()?'P':'C';
    if(h.side===src){h.side==='P'?cmSelectPc(h.v):cmSelectCons(h.v);return}
    if(cmIsPcSrc()){
      if(CM.selPc==null){cmHint('Select a 95 PC zone in the list first');return}
      cmAssign(CM.selPc,h.v)}
    else{
      if(CM.selCons==null){cmHint('Select a '+cmConsoleLabel()+' zone in the list first');return}
      cmAddPc(CM.selCons,h.v)}};
  cv.addEventListener('pointerup',end);
  cv.addEventListener('pointercancel',()=>{drag=null});
  cv.addEventListener('pointerleave',()=>{if(typeof tip!=='undefined')tip.style.display='none';if(!drag&&CM.hover){CM.hover=null;cmDrawPair()}})}

function cmHelp(){
  modal('<h2>Colour map</h2><ul>'+
    '<li>The compact <b>Mapping</b> control chooses the view: <b>95 PC \u2192 94 Genesis</b>, <b>95 PC \u2192 94 SNES</b>, <b>94 Genesis \u2192 95 PC</b>, or <b>94 SNES \u2192 95 PC</b>. All four are views of the same stored map: each 95 PC zone maps to one console zone (many-to-one). The console\u2192PC views are where you pick <b>reverse priority</b> (which PC zone a console zone recolours to) and can rename both sides.</li>'+
    '<li>Palette pickers sit in the <b>left-hand pane</b> (drag the edge to resize). Each side has the same palette list as the rest of the tagger, including team palettes and ported palettes that update as you edit the map. Defaults: 95 PC guide (<code>abdul_palette_complete.act</code>) and, on Genesis, Abdul\'s fight-PSD palette. Zone-view / debug index colours are not used.</li>'+
    '<li>The two sprites are a linked pair when one exists (approved Animation Map SPA alignment first, then a census frame match). Pick an <b>SPA</b>, a <b>direction / facing</b>, and a <b>frame</b> within that SPA. 95 PC frames count from 0, console frames from 1. Wheel to zoom and drag to pan; both panels stay in sync (same origin spot). <b>Fit</b> resets that view. Abdul\'s tags are not changed.</li>'+
    '<li>Outlines: a <b>thin dotted</b> line on hover, a <b>heavy solid</b> (double) line on the selected zone and its mapped zone, plus a row highlight. Distinguished by thickness and pattern, not hue alone (no red or green). <b>Dim others</b> and <b>Highlight</b> match Colour Zones. <b>Outline all zones</b> is off by default. Click a zone on the <b>source</b> sprite (or in the list) to select it; the list scrolls to that row. Click a zone on the <b>target</b> sprite to add or assign it to the selected row; a status line says what changed.</li>'+
    '<li>Rename a zone in the list (both 95 PC and console names). In the console\u2192PC views, chips show the mapped PC zones: hover to preview, click to focus (the chip is not removed), \u00d7 to remove. A compact list under the rows lets you hover-preview and add any target-palette zone. Names and mappings are stored in <code>data/colour_zone_map.json</code>.</li>'+
    '<li><b>Undo</b> / <b>Redo</b> in the toolbar (Ctrl+Z / Ctrl+Y) cover mapping edits: add or remove a chip, priority, PC\u2192console reassignment, and zone renames.</li>'+
    '<li>Uncertain prefills (for example Genesis #37 \u2194 PC 174) are marked. Prefills come from the existing tables, not new guesses.</li>'+
    '<li><b>Save</b> (Ctrl+S) writes only <code>data/colour_zone_map.json</code>. Frame pixels and tags are never changed. <b>Esc</b> or <b>Back to sheet</b> returns to the sheet.</li></ul>')}

if($('#cmbtn'))$('#cmbtn').onclick=()=>CM.open?requestView('sheet'):requestView('cm');
document.addEventListener('keydown',e=>{
  if(!CM.open)return;
  if(!$('#modal').hidden){if(typeof leaveModalKey==='function'&&leaveModalKey(e)){e.stopImmediatePropagation();return}if(e.key==='Escape'){$('#modal').hidden=true;e.stopImmediatePropagation()}return}
  if((e.ctrlKey||e.metaKey)&&(e.key==='z'||e.key==='Z'||e.key==='y'||e.key==='Y')){
    e.preventDefault();e.stopImmediatePropagation();
    if(e.target&&typeof e.target.blur==='function')e.target.blur();
    if(e.key==='y'||e.key==='Y'||e.shiftKey)cmRedo();else cmUndo();return}
  const typ=e.target&&((e.target.tagName==='INPUT'&&(e.target.type==='text'||e.target.type==='number'))||e.target.tagName==='TEXTAREA'||e.target.tagName==='SELECT');
  if(typ){if(e.key==='Escape'){e.target.blur();e.stopImmediatePropagation()}return}
  if(e.key==='Escape'){requestView('sheet');e.stopImmediatePropagation()}
},true);
window.CM=CM;
