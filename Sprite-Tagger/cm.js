/* Colour map view, v2: map each 95 PC colour zone to one 94 Genesis or 94 SNES zone
   (many PC zones may share one console zone). Saved to data/colour_zone_map.json.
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
const CM={open:false,map:null,saved:null,zones:{},sel:null,showExtras:false,target:'G',
  frames:{},origins:{},tags:{},links:null,hover:null,
  prev:{pc:0,cons:null},
  pal:{P:{mode:'pcguide',team:'BOS',side:'home'},C:{mode:'abdulgen',team:'BOS',side:'home'}}};

function cmEsc(s){return (typeof esc==='function'?esc:function(x){return String(x).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))})(s)}
function cmInk(rgb){if(!rgb)return '#fff';const[r,g,b]=rgb;return (0.299*r+0.587*g+0.114*b)>150?'#101418':'#fff'}
function cmCss(rgb){return rgb?'rgb('+rgb[0]+','+rgb[1]+','+rgb[2]+')':'#3a3a3a'}
function cmConsoleGame(){return CM.target==='S'?'94S':'94G'}
function cmConsoleLabel(){return CM.target==='S'?'94 SNES':'94 Genesis'}
function cmPcBlock(){return (CM.map&&(CM.target==='S'?CM.map.pc_to_snes:CM.map.pc_to_genesis))||{}}
function cmEntry(pc){return cmPcBlock()[String(pc)]||null}
function cmPri(){return ((CM.map&&CM.map.reverse_priority)||{})[CM.target==='S'?'snes':'genesis']||{}}
function cmSetPri(console,pc){if(!CM.map.reverse_priority)CM.map.reverse_priority={genesis:{},snes:{}};CM.map.reverse_priority[CM.target==='S'?'snes':'genesis'][String(console)]=+pc}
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
  if(!N||!S||!S.zones)return;
  const key=cmNameKey(S.game),block=N[key];if(!block)return;
  for(const[i,name]of Object.entries(block)){
    const idx=+i;if(!name)continue;
    if(S.zname[idx])S.zname[idx]={...S.zname[idx],name};
    const e=(S.zones.entries||[]).find(z=>z.index===idx);if(e)e.name=name}}
function cmRgbPC(i){const e=CM.zones.P&&CM.zones.P[i];return e&&e.rgb?e.rgb:null}
function cmRgbCons(i){
  const pal=CM.target==='S'?((XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{}):(XP.abdulgen||{});
  return pal[i]||pal[String(i)]||null}
function cmPcList(){
  const used=new Set(CM_PC_GROUPS.flatMap(g=>g[1]));
  const mapped=Object.keys(cmPcBlock()).map(Number).filter(i=>cmEntry(i)&&cmEntry(i).console!=null);
  const extra=mapped.filter(i=>!used.has(i)&&i<=191);
  const hidden=mapped.filter(i=>!used.has(i)&&i>191);
  return {groups:CM_PC_GROUPS,extra:extra.sort((a,b)=>a-b),hidden:hidden.sort((a,b)=>a-b)}}
function cmConsoles(){
  const line=CM_LINE.slice();
  if(CM.showExtras){
    const more=Object.keys(CM.zones[CM.target]||{}).map(Number).filter(i=>i&&!line.includes(i)&&i!==255);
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

/* ---------- open / close / load ---------- */
async function cmOpen(){
  if(typeof AM!=='undefined'&&AM.open)amClose();
  if(typeof CZ!=='undefined'&&CZ.open)czClose();
  if(typeof SB!=='undefined'&&SB.open)sbClose();
  if(!$('#zoomview').hidden)closeZoom();
  if(!$('#modal').hidden){$('#modal').hidden=true;$('#modalbox').classList.remove('skbox')}
  CM.open=true;$('#cmview').hidden=false;document.body.classList.add('cm');cmBtn();tip.style.display='none';
  $('#cmmain').innerHTML='<div class="cmdim">Loading the colour map, frames and links\u2026</div>';
  try{await cmLoad()}catch(e){$('#cmmain').innerHTML='<div class="cmwarn">Could not load the colour map ('+cmEsc(e.message)+'). Run serve.py.</div>';return}
  if(!CM.open)return;
  if(CM.sel==null)CM.sel=144; // a typical body zone
  cmRender()}
function cmClose(){CM.open=false;document.body.classList.remove('cm');$('#cmview').hidden=true;cmBtn();if(typeof render==='function')render()}
function cmBtn(){const b=$('#cmbtn');if(!b)return;b.textContent=CM.open?'Back to sheet':'Colour map';b.classList.toggle('on',CM.open);
  b.dataset.tip=CM.open?'Back to the sheet of frames (Esc)':'Colour map: map each 95 PC colour zone to a 94 Genesis or 94 SNES zone. Saved to data/colour_zone_map.json. Does not change frames or tags.'}
async function cmLoad(){
  if(CM.map&&CM.map.version===2&&CM.zones.P&&CM.links)return;
  const [pmap,pc,gen,snes]=await Promise.all([
    getJSON('data/'+CM_FILE),getJSON('zones/pc95.json'),getJSON('zones/genesis94.json'),getJSON('zones/snes94.json')]);
  if(!pmap||pmap.format!=='nhl-colour-zone-map')throw new Error('data/'+CM_FILE+' is missing or the wrong format');
  if(pmap.version!==2||!pmap.pc_to_genesis)throw new Error('data/'+CM_FILE+' is not version 2 (run scripts/build_colour_zone_map.py)');
  CM.map=pmap;if(typeof XP!=='undefined')XP.zoneNames=pmap.names||XP.zoneNames;
  if(typeof applyZoneNames==='function')applyZoneNames();
  const idx=z=>{const o={};for(const e of z.entries||[])o[e.index]=e;return o};
  CM.zones={P:idx(pc),G:idx(gen),S:idx(snes)};
  CM.saved=cmText();
  await cmLoadAssets();
  await cmBuildLinks();
  if(!CM._pickedFrame){CM.prev.pc=cmDefaultPc();CM._pickedFrame=true}}
async function cmLoadAssets(){
  const games=['95PC','94G','94S'];
  await Promise.all(games.map(async g=>{
    const G=GAMES[g];if(!G)return;
    // 94S sheet frames are exclusives only; Animation Map keeps every SNES frame in 94s.anim.frames.json.
    const frameUrl=(typeof AM_GAMES!=='undefined'&&AM_GAMES[g]&&AM_GAMES[g].frames)||(g==='94S'?'frames/94s.anim.frames.json':G.frames);
    if(!CM.frames[g]){const j=await getJSON(frameUrl);CM.frames[g]=cmDecodeFrames(j)}
    if(!CM.origins[g]){const o=await getJSON(G.origins).catch(()=>null);CM.origins[g]=indexOrigins(o)}
    if(!CM.tags[g])CM.tags[g]=await getJSON(G.tags).catch(()=>null)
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
  const p=CM.prev.pc,cons=cmConsoleGame();
  const link=CM.links&&CM.links.cons===cons&&CM.links.toC[p];
  const c=CM.prev.consOverride!=null?CM.prev.consOverride:(link?link.f:null);
  return {pc:p,cons:c,link,game:cons}}
function cmDefaultPc(){
  const toC=CM.links&&CM.links.toC||{};
  const keys=Object.keys(toC).map(Number).sort((a,b)=>a-b);
  const prefer=keys.find(f=>cmClass('95PC',f)==='player'&&(toC[f].how==='map'||(toC[f].score||0)>=0.85));
  return prefer!=null?prefer:(keys[0]!=null?keys[0]:0)}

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
  if(mode==='gguide')mode=(game==='95PC'?'pcguide':game==='94S'?'snesguide':'abdulgen'); // never debug index colours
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

/* ---------- assign / select ---------- */
function cmSelect(pc){CM.sel=pc==null?null:+pc;cmPaintList();cmDrawPair()}
function cmAssign(pc,console){
  const key=String(pc);let e=cmEntry(pc);
  if(!e){e={console:null,prefill:null,prefill_from:null};(CM.target==='S'?CM.map.pc_to_snes:CM.map.pc_to_genesis)[key]=e}
  e.console=console==null||console===''?null:+console;
  const pri=cmPri();
  if(e.console!=null&&pri[String(e.console)]==null)cmSetPri(e.console,pc);
  CM.sel=+pc;cmRender()}
function cmTogglePri(pc){const e=cmEntry(pc);if(!e||e.console==null)return;cmSetPri(e.console,pc);cmRender()}
function cmHint(t){CM.hint=t;cmInfo();clearTimeout(CM.hintT);CM.hintT=setTimeout(()=>{CM.hint='';cmInfo()},5000)}
function cmCounts(){
  const b=cmPcBlock(),vals=Object.values(b).filter(e=>e&&e.console!=null);
  const dest=new Set(vals.map(e=>e.console));
  return {mapped:vals.length,dest:dest.size,uncertain:vals.filter(e=>e.uncertain).length,edited:vals.filter(e=>e.console!==e.prefill).length}}
function cmInfo(){
  const el=$('#cminfo');if(!el||!CM.map)return;
  const c=cmCounts(),lab=cmConsoleLabel();
  el.innerHTML='<span class="cmleft">'+(CM.hint?'<b class="cmhint">'+cmEsc(CM.hint)+'</b>':'Each 95 PC zone maps to one '+lab+' zone. Save writes data/'+CM_FILE+' only.')+'</span>'+
    '<span class="cmright">'+c.mapped+' PC zones \u2192 '+c.dest+' '+lab+' zones'+(c.uncertain?' \u2022 '+c.uncertain+' uncertain':'')+(c.edited?' \u2022 '+c.edited+' edited':'')+
    ' \u2022 '+(cmDirty()?'<b class="cmdirty">unsaved</b>':'saved')+'</span>'}

/* ---------- render ---------- */
function cmPalOptions(which){
  const skip=new Set(['gguide']); // never debug index colours
  const cur=CM.pal[which].mode;
  let h='';
  $$('#palmode option').forEach(o=>{
    if(skip.has(o.value))return;
    h+='<option value="'+cmEsc(o.value)+'" data-tip="'+cmEsc(o.dataset.tip||o.textContent)+'"'+(o.value===cur?' selected':'')+'>'+cmEsc(o.textContent)+'</option>'});
  return h}
function cmTeamOpts(st){
  const kind=st.mode==='gteam'?'g94':'pc95';
  const T=(kind==='g94'?XP.g94:XP.pc95)&& (kind==='g94'?XP.g94:XP.pc95).teams;
  if(!T)return '';
  const ks=Object.keys(T);const cur=ks.includes(st.team)?st.team:(ks.includes('BOS')?'BOS':ks[0]);
  st.team=cur;
  return ks.map(k=>'<option value="'+cmEsc(k)+'"'+(k===cur?' selected':'')+'>'+cmEsc(k)+'</option>').join('')}
function cmSwatch(rgb,i,tip,cls){
  return '<button type="button" class="cmsw '+(cls||'')+'" style="background:'+cmCss(rgb)+';color:'+cmInk(rgb)+'" data-tip="'+cmEsc(tip)+'">'+i+'</button>'}
function cmPcTip(i){
  const e=cmEntry(i),rgb=cmRgbPC(i);
  let t='95 PC  #'+i+'  '+zoneDisplayName('95PC',i);
  if(rgb)t+='\nRGB '+rgb.join(', ');
  t+='\nPalette: Abdul\'s 95 PC guide (abdul_palette_complete.act)';
  if(e&&e.console!=null)t+='\nMaps to '+cmConsoleLabel()+'  #'+e.console+'  '+zoneDisplayName(cmConsoleGame(),e.console);
  else t+='\nNot mapped yet';
  if(e&&e.prefill!=null)t+='\nPrefill: '+cmConsoleLabel()+' #'+e.prefill+(e.prefill_from?'  ('+e.prefill_from+')':'');
  if(e&&e.uncertain)t+='\nUncertain: check this mapping';
  if(e&&e.console!=null&&+cmPri()[String(e.console)]===i)t+='\nPriority for the reverse (console \u2192 95 PC) recolour';
  return t}
function cmConsTip(i){
  const rgb=cmRgbCons(i);
  let t=cmConsoleLabel()+'  #'+i+'  '+zoneDisplayName(cmConsoleGame(),i);
  if(rgb)t+='\nRGB '+rgb.join(', ');
  const who=Object.keys(cmPcBlock()).map(Number).filter(p=>{const e=cmEntry(p);return e&&e.console===i}).sort((a,b)=>a-b);
  if(who.length)t+='\n95 PC zones that map here: '+who.map(p=>'#'+p+' '+zoneDisplayName('95PC',p)).join(', ');
  const pri=cmPri()[String(i)];if(pri!=null)t+='\nReverse priority: 95 PC #'+pri+'  '+zoneDisplayName('95PC',pri);
  return t}

function cmRow(pc){
  const e=cmEntry(pc)||{console:null,prefill:null};
  const sel=CM.sel===pc, edited=e.console!==e.prefill, unc=!!e.uncertain;
  const dest=e.console;
  const who=dest!=null?Object.keys(cmPcBlock()).map(Number).filter(p=>{const x=cmEntry(p);return x&&x.console===dest}):[];
  const isPri=dest!=null&&+cmPri()[String(dest)]===pc;
  const opts=['<option value="">not mapped</option>'].concat(cmConsoles().map(c=>'<option value="'+c+'"'+(c===dest?' selected':'')+'>#'+c+'  '+cmEsc(zoneDisplayName(cmConsoleGame(),c))+'</option>'));
  let acts='';
  if(who.length>1&&dest!=null)acts+='<button type="button" class="cmpri'+(isPri?' on':'')+'" data-tip="When several 95 PC zones map to this '+cmConsoleLabel()+' zone, this one supplies the colour for a console\u219295 PC recolour">'+(isPri?'Priority for reverse':'Use for reverse')+'</button>';
  return '<div class="cmrow'+(sel?' on':'')+(edited?' edited':'')+(unc?' uncertain':'')+'" data-pc="'+pc+'" data-tip="'+cmEsc(cmPcTip(pc))+'">'+
    cmSwatch(cmRgbPC(pc),pc,cmPcTip(pc),'src'+(sel?' on':''))+
    '<span class="cmlab"><b>#'+pc+'</b> <input class="cmname" type="text" value="'+cmEsc(zoneDisplayName('95PC',pc))+'" data-tip="Rename this 95 PC zone. The name is saved in the colour map and shown wherever zones are listed."></span>'+
    '<span class="cmarrow" aria-hidden="true">\u2192</span>'+
    (dest!=null?cmSwatch(cmRgbCons(dest),dest,cmConsTip(dest),'dest'):'<span class="cmsw dest empty" aria-hidden="true"></span>')+
    '<select class="cmdest" data-tip="'+cmEsc(cmConsoleLabel())+' zone this 95 PC colour belongs to">'+opts.join('')+'</select>'+
    (unc?'<span class="cmunc" data-tip="This prefill is uncertain and should be checked (Genesis #37 was mapped to waist 3 light / PC 174).">uncertain</span>':'')+
    '<span class="cmacts">'+acts+'</span></div>'}

function cmRender(){
  if(!CM.open||!CM.map)return;
  const teamP=cmIsPcMode(CM.pal.P.mode)&&CM.pal.P.mode==='pcteam'||CM.pal.P.mode==='gteam';
  const teamC=CM.pal.C.mode==='gteam'||CM.pal.C.mode==='pcteam';
  const pair=cmPair();
  const linkNote=pair.link?(pair.link.how==='map'?'Linked through the Animation Map (approved SPA alignment).':'Census frame match'+(pair.link.score!=null?' (score '+pair.link.score.toFixed(2)+')':'.')):(pair.cons!=null?'Manual console frame (not a stored link).':'No linked '+cmConsoleLabel()+' frame.');
  $('#cmtop').innerHTML=
    '<div class="cmmapsel" role="tablist" aria-label="Which mapping is being edited">'+
      '<button type="button" data-t="G" class="'+(CM.target==='G'?'on':'')+'" data-tip="Edit the 95 PC to 94 Genesis mapping (93G uses the same Genesis palette)">95 PC \u2192 94 Genesis</button>'+
      '<button type="button" data-t="S" class="'+(CM.target==='S'?'on':'')+'" data-tip="Edit the 95 PC to 94 SNES mapping">95 PC \u2192 94 SNES</button>'+
    '</div>'+
    '<div class="cmpals">'+
      '<label class="cmpal"><b>95 PC palette</b><select id="cmpalP">'+cmPalOptions('P')+'</select>'+
        '<select id="cmteamP" '+(teamP?'':'hidden')+'>'+cmTeamOpts(CM.pal.P)+'</select>'+
        '<select id="cmsideP" '+(teamP?'':'hidden')+'><option value="home"'+(CM.pal.P.side==='home'?' selected':'')+'>Home</option><option value="away"'+(CM.pal.P.side==='away'?' selected':'')+'>Away</option></select></label>'+
      '<label class="cmpal"><b>'+cmEsc(cmConsoleLabel())+' palette</b><select id="cmpalC">'+cmPalOptions('C')+'</select>'+
        '<select id="cmteamC" '+(teamC?'':'hidden')+'>'+cmTeamOpts(CM.pal.C)+'</select>'+
        '<select id="cmsideC" '+(teamC?'':'hidden')+'><option value="home"'+(CM.pal.C.side==='home'?' selected':'')+'>Home</option><option value="away"'+(CM.pal.C.side==='away'?' selected':'')+'>Away</option></select></label>'+
    '</div>'+
    '<p id="cminfo"></p>';
  const {groups,extra}=cmPcList();
  let list='';
  for(const[title,idxs]of groups)list+='<div class="cmpcgrp"><b>'+cmEsc(title)+'</b>'+idxs.map(cmRow).join('')+'</div>';
  if(extra.length)list+='<div class="cmpcgrp"><b>Also mapped</b>'+extra.map(cmRow).join('')+'</div>';
  $('#cmmain').innerHTML=
    '<div id="cmstage">'+
      '<div class="cmpanel" data-side="P"><div class="cmplab">95 PC</div><div class="cmcvwrap"><canvas id="cmcvP"></canvas></div><div class="cmfrm">#'+(pair.pc)+'</div></div>'+
      '<div class="cmpanel" data-side="C"><div class="cmplab">'+cmEsc(cmConsoleLabel())+'</div><div class="cmcvwrap"><canvas id="cmcvC"></canvas></div><div class="cmfrm">'+(pair.cons!=null?'#'+pair.cons:'no linked frame')+'</div></div>'+
    '</div>'+
    '<div class="cmprevbar">'+
      '<button type="button" id="cmfprev" data-tip="Previous 95 PC frame">Prev</button>'+
      '<label>95 PC frame <input id="cmfpc" type="number" min="0" value="'+pair.pc+'" data-tip="95 PC frame number (counts from 0)"></label>'+
      '<span class="cmlink">\u2194</span>'+
      '<label>'+cmEsc(cmConsoleLabel())+' frame <input id="cmfcons" type="number" min="1" value="'+(pair.cons!=null?pair.cons:'')+'" data-tip="Console frame (counts from 1). A linked pair is filled in when one exists."></label>'+
      '<button type="button" id="cmfnext" data-tip="Next 95 PC frame">Next</button>'+
      '<span class="cmlinknote">'+cmEsc(linkNote)+'</span>'+
    '</div>'+
    '<p class="cmnote">Click a 95 PC zone below, or a pixel on either sprite. Every 95 PC colour zone is outlined on the PC sprite. The selected zone is highlighted in bright yellow with a black dash, and the '+cmEsc(cmConsoleLabel())+' zone it maps to is highlighted the same way.</p>'+
    '<div id="cmlist">'+list+'</div>'+
    '<p class="cmtyped"><label><input type="checkbox" id="cmextras"'+(CM.showExtras?' checked':'')+'> Show other console indices (ice chips, blood, unused)</label></p>';
  if(CM.pal.P.mode==='abdulgen'&&CM.target==='S'){/* keep */}
  if(CM.target==='S'&&CM.pal.C.mode==='abdulgen'){/* allowed: Abdul Genesis ported via live map if we handle it; live pal falls back to buildPal */}
  cmBind();cmInfo();cmDrawPair()}

function cmBind(){
  $$('#cmtop .cmmapsel button').forEach(b=>b.onclick=async()=>{
    const t=b.dataset.t;if(t===CM.target)return;
    CM.target=t;CM.prev.consOverride=null;
    CM.pal.C.mode=t==='S'?'snesguide':'abdulgen';
    await cmBuildLinks();cmRender()});
  const hookPal=(which,modeId,teamId,sideId)=>{
    const mode=$(modeId),team=$(teamId),side=$(sideId);
    const apply=()=>{
      CM.pal[which].mode=mode.value;
      const need=CM.pal[which].mode==='gteam'||CM.pal[which].mode==='pcteam';
      team.hidden=side.hidden=!need;
      if(need){CM.pal[which].team=team.value;CM.pal[which].side=side.value;
        const html=cmTeamOpts(CM.pal[which]);if(team.innerHTML!==html){team.innerHTML=html;team.value=CM.pal[which].team}}
      cmDrawPair()};
    mode.onchange=apply;if(team)team.onchange=apply;if(side)side.onchange=apply;
  };
  hookPal('P','#cmpalP','#cmteamP','#cmsideP');hookPal('C','#cmpalC','#cmteamC','#cmsideC');
  $$('#cmlist .cmrow').forEach(row=>{
    const pc=+row.dataset.pc;
    row.addEventListener('click',e=>{if(e.target.closest('input,select,button'))return;cmSelect(pc)});
    const dest=row.querySelector('.cmdest');if(dest)dest.onchange=()=>cmAssign(pc,dest.value===''?null:+dest.value);
    const pri=row.querySelector('.cmpri');if(pri)pri.onclick=e=>{e.stopPropagation();cmTogglePri(pc)};
    const name=row.querySelector('.cmname');
    if(name){name.onclick=e=>e.stopPropagation();name.onchange=()=>{const v=name.value.trim();if(v){cmSetName('95PC',pc,v);cmPaintList();cmInfo()}}}
  });
  $('#cmextras').onchange=()=>{CM.showExtras=$('#cmextras').checked;cmRender()};
  $('#cmfprev').onclick=()=>cmStepFrame(-1);$('#cmfnext').onclick=()=>cmStepFrame(1);
  $('#cmfpc').onchange=$('#cmfpc').onkeydown=e=>{if(e.type==='keydown'&&e.key!=='Enter')return;if(e.key==='Enter')e.stopPropagation();const n=parseInt($('#cmfpc').value,10);if(Number.isInteger(n)){CM.prev.pc=n;CM.prev.consOverride=null;cmRender()}};
  $('#cmfcons').onchange=$('#cmfcons').onkeydown=e=>{if(e.type==='keydown'&&e.key!=='Enter')return;if(e.key==='Enter')e.stopPropagation();const n=parseInt($('#cmfcons').value,10);CM.prev.consOverride=Number.isInteger(n)?n:null;cmRender()};
  const hit=(cv,side)=>e=>{
    const h=cmHit(cv,e);if(!h)return;
    if(side==='P')cmSelect(h.v);
    else{
      const who=Object.keys(cmPcBlock()).map(Number).filter(p=>{const x=cmEntry(p);return x&&x.console===h.v});
      const pri=+cmPri()[String(h.v)];
      cmSelect(who.includes(pri)?pri:(who[0]!=null?who[0]:null));
    }};
  const p=$('#cmcvP'),c=$('#cmcvC');
  if(p)p.onclick=e=>hit(p,'P')(e);if(c)c.onclick=e=>hit(c,'C')(e);
  if(p)p.onmousemove=e=>cmHoverTip(p,e,'95PC');if(c)c.onmousemove=e=>cmHoverTip(c,e,cmConsoleGame());
}

function cmPaintList(){
  $$('#cmlist .cmrow').forEach(r=>{
    const pc=+r.dataset.pc;r.classList.toggle('on',CM.sel===pc);
    const sw=r.querySelector('.cmsw.src');if(sw)sw.classList.toggle('on',CM.sel===pc)
  });
  cmInfo()}

/* ---------- sprites ---------- */
function cmHit(cv,e){
  const d=cv._cm;if(!d)return null;
  const r=cv.getBoundingClientRect();
  const x=Math.floor((e.clientX-r.left)*cv.width/r.width),y=Math.floor((e.clientY-r.top)*cv.height/r.height);
  const px=x-d.ox,py=y-d.oy;
  if(px<0||py<0||px>=d.fr.w*d.z||py>=d.fr.h*d.z)return null;
  const sx=Math.floor(px/d.z),sy=Math.floor(py/d.z);
  const v=d.fr.px[sy*d.fr.w+sx];if(v===d.tr)return null;
  return {x:sx,y:sy,v}}
function cmHoverTip(cv,e,game){
  const h=cmHit(cv,e);
  if(!h){tip.style.display='none';return}
  const t=game==='95PC'?cmPcTip(h.v):cmConsTip(h.v);
  showTip('Pixel ('+h.x+', '+h.y+')\n'+t,e)}
function cmOrigin(game,f,fr){
  const o=CM.origins[game]&&(CM.origins[game][f]||CM.origins[game][+f]);
  return o?o:[Math.floor((fr.w||1)/2),Math.floor((fr.h||1)/2)]}
function cmDrawPair(){
  if(!CM.open)return;
  const pair=cmPair();
  const frP=CM.frames['95PC']&&CM.frames['95PC'][pair.pc];
  const frC=pair.cons!=null&&CM.frames[pair.game]&&CM.frames[pair.game][pair.cons];
  const palP=cmPanelPal('P'),palC=cmPanelPal('C');
  // Shared origin-anchored box so the pair lines up, then the box is centred in each column.
  let L=8,T=8,R=8,B=8;
  const acc=(game,f,fr)=>{if(!fr)return;const[ox,oy]=cmOrigin(game,f,fr);L=Math.max(L,ox);T=Math.max(T,oy);R=Math.max(R,fr.w-ox);B=Math.max(B,fr.h-oy)};
  acc('95PC',pair.pc,frP);acc(pair.game,pair.cons,frC);
  const box={L,T,cw:L+R+2,ch:T+B+2};
  const z=Math.max(6,Math.min(12,Math.floor(240/Math.max(box.cw,box.ch))));
  const selCons=(()=>{const e=CM.sel!=null&&cmEntry(CM.sel);return e&&e.console!=null?e.console:null})();
  cmDrawSprite($('#cmcvP'),frP,palP,255,{game:'95PC',f:pair.pc,box,z,outlines:true,hi:CM.sel});
  cmDrawSprite($('#cmcvC'),frC,palC,0,{game:pair.game,f:pair.cons,box,z,outlines:false,hi:selCons});
  const capP=$('#cmstage .cmpanel[data-side="P"] .cmfrm');
  const capC=$('#cmstage .cmpanel[data-side="C"] .cmfrm');
  if(capP)capP.textContent='#'+pair.pc;
  if(capC)capC.textContent=pair.cons!=null?'#'+pair.cons:'no linked frame'}
function cmDrawSprite(cv,fr,pal,tr,opt){
  if(!cv)return;
  const z=opt.z||8,box=opt.box||{L:0,T:0,cw:(fr?fr.w:8),ch:(fr?fr.h:8)};
  const W=box.cw*z,H=box.ch*z;cv.width=W;cv.height=H;cv.style.width=W+'px';cv.style.height=H+'px';
  const ctx=cv.getContext('2d');ctx.imageSmoothingEnabled=false;
  ctx.fillStyle='#2a2a2a';ctx.fillRect(0,0,W,H);
  if(!fr){cv._cm=null;return}
  const[ox,oy]=cmOrigin(opt.game,opt.f,fr);
  const x0=(box.L-ox)*z,y0=(box.T-oy)*z;
  cv._cm={fr,tr,z,ox:x0,oy:y0};
  const tmp=document.createElement('canvas');tmp.width=fr.w;tmp.height=fr.h;
  const im=tmp.getContext('2d').createImageData(fr.w,fr.h),d=im.data;
  for(let i=0;i<fr.px.length;i++){
    const v=fr.px[i],o=i*4;
    if(v===tr){d[o]=42;d[o+1]=42;d[o+2]=42;d[o+3]=255;continue}
    const c=pal[v]||[160,160,160];d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}
  tmp.getContext('2d').putImageData(im,0,0);
  ctx.drawImage(tmp,0,0,fr.w,fr.h,x0,y0,fr.w*z,fr.h*z);
  // Outlines: every non-transparent PC zone, then a strong highlight (yellow wash + yellow/black dash).
  if(opt.outlines)cmStrokeEdges(ctx,fr,tr,x0,y0,z,null,'#f7f7f7',1,false);
  if(opt.hi!=null){
    ctx.save();ctx.fillStyle='rgba(240,228,66,0.38)';
    for(let y=0;y<fr.h;y++)for(let x=0;x<fr.w;x++){
      if(fr.px[y*fr.w+x]!==opt.hi)continue;
      ctx.fillRect(x0+x*z,y0+y*z,z,z)}
    ctx.restore();
    cmStrokeEdges(ctx,fr,tr,x0,y0,z,opt.hi,'#F0E442',3,true)}}
function cmStrokeEdges(ctx,fr,tr,x0,y0,z,only,color,width,dashed){
  const w=fr.w,h=fr.h,px=fr.px,at=(x,y)=>(x<0||y<0||x>=w||y>=h)?tr:px[y*w+x];
  ctx.save();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineJoin='miter';
  if(dashed){ctx.setLineDash([4,3]);ctx.strokeStyle='#F0E442';ctx.shadowColor='#000';ctx.shadowBlur=0}
  ctx.beginPath();
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const v=at(x,y);if(v===tr)continue;if(only!=null&&v!==only)continue;
    const X=x0+x*z,Y=y0+y*z;
    if(at(x,y-1)!==v){ctx.moveTo(X,Y+0.5);ctx.lineTo(X+z,Y+0.5)}
    if(at(x,y+1)!==v){ctx.moveTo(X,Y+z-0.5);ctx.lineTo(X+z,Y+z-0.5)}
    if(at(x-1,y)!==v){ctx.moveTo(X+0.5,Y);ctx.lineTo(X+0.5,Y+z)}
    if(at(x+1,y)!==v){ctx.moveTo(X+z-0.5,Y);ctx.lineTo(X+z-0.5,Y+z)}
  }
  if(dashed){ctx.stroke();ctx.strokeStyle='#101418';ctx.lineWidth=Math.max(1,width-2);ctx.setLineDash([4,3]);ctx.lineDashOffset=3.5;ctx.stroke();ctx.restore();return}
  ctx.stroke();ctx.restore()}
function cmStepFrame(d){
  const frames=CM.frames['95PC']||{};
  const keys=Object.keys(frames).map(Number).sort((a,b)=>a-b);if(!keys.length)return;
  let i=keys.indexOf(+CM.prev.pc);if(i<0)i=d>0?-1:0;
  i=(i+d+keys.length)%keys.length;CM.prev.pc=keys[i];CM.prev.consOverride=null;cmRender()}

function cmHelp(){
  modal('<h2>Colour map</h2><ul>'+
    '<li>The selector at the top is the mapping you are editing: <b>95 PC \u2192 94 Genesis</b> or <b>95 PC \u2192 94 SNES</b>. Each 95 PC colour zone maps to exactly one console zone. Many PC zones may share one console zone.</li>'+
    '<li>When several 95 PC zones map to the same console zone, <b>Use for reverse</b> picks which PC zone supplies the colour for a console\u219295 PC (ported) palette.</li>'+
    '<li>The two sprites are a linked pair when one exists (approved Animation Map SPA alignment first, then a census frame match). 95 PC frames count from 0, console frames from 1. Abdul\'s tags are not changed. Each panel is labelled with its platform. Sprites sit on their origin, centred in the column.</li>'+
    '<li>Every 95 PC colour zone is outlined on the PC sprite. Click a zone in the list or a pixel on a sprite: the selected PC zone is highlighted in bright yellow with a black dash, and the console zone it maps to is highlighted the same way. No red or green chrome.</li>'+
    '<li>Each side has its own palette, including team palettes (try Boston home) and ported palettes. A ported palette uses this mapping and updates as you edit it. Defaults: 95 PC guide (<code>abdul_palette_complete.act</code>) and, on Genesis, Abdul\'s fight-PSD palette. Zone-view / debug index colours are not used.</li>'+
    '<li>Rename a zone in the list. Names are stored in <code>data/colour_zone_map.json</code> and shown wherever zones are listed.</li>'+
    '<li>Uncertain prefills (for example Genesis #37 \u2194 PC 174) are marked. Prefills come from the existing tables, not new guesses.</li>'+
    '<li><b>Save</b> (Ctrl+S) writes only <code>data/colour_zone_map.json</code>. Frame pixels and tags are never changed. <b>Esc</b> or <b>Back to sheet</b> returns to the sheet.</li></ul>')}

if($('#cmbtn'))$('#cmbtn').onclick=()=>CM.open?requestView('sheet'):requestView('cm');
document.addEventListener('keydown',e=>{
  if(!CM.open)return;
  if(!$('#modal').hidden){if(typeof leaveModalKey==='function'&&leaveModalKey(e)){e.stopImmediatePropagation();return}if(e.key==='Escape'){$('#modal').hidden=true;e.stopImmediatePropagation()}return}
  const typ=e.target&&((e.target.tagName==='INPUT'&&(e.target.type==='text'||e.target.type==='number'))||e.target.tagName==='TEXTAREA'||e.target.tagName==='SELECT');
  if(typ){if(e.key==='Escape'){e.target.blur();e.stopImmediatePropagation()}return}
  if(e.key==='Escape'){requestView('sheet');e.stopImmediatePropagation()}
},true);
window.CM=CM;
