/* Colour map view: map each 94S and Genesis (93G/94G) colour index to one 95 PC zone.
   Saved to data/colour_zone_map.json. Frame pixels and tags are never changed. */
'use strict';
const CM_FILE='colour_zone_map.json';
const CM_ABOUT='Maps each 94S and Genesis (93G/94G) colour index to one 95 PC zone. Prefills come from existing zone and backport tables. Abdul corrects them here. Frame pixels and tags are never changed.';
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
const CM={open:false,map:null,saved:null,zones:{},sel:null,showExtras:false,
  prev:{game:'94G',frame:1},frames:{},loading:null};

function cmEsc(s){return (typeof esc==='function'?esc:function(x){return String(x).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))})(s)}
function cmInk(rgb){if(!rgb)return '#fff';const[r,g,b]=rgb;return (0.299*r+0.587*g+0.114*b)>150?'#101418':'#fff'}
function cmCss(rgb){return rgb?'rgb('+rgb[0]+','+rgb[1]+','+rgb[2]+')':'#3a3a3a'}
function cmBlock(sys){return (CM.map&&(sys==='S'?CM.map.snes_to_pc:CM.map.genesis_to_pc))||{}}
function cmEntry(sys,i){return cmBlock(sys)[String(i)]||null}
function cmPcName(i){const e=CM.zones.P&&CM.zones.P[i];return e?e.name:('PC '+i)}
function cmPcRgb(i){const e=CM.zones.P&&CM.zones.P[i];return e&&e.rgb?e.rgb:null}
function cmSrcRgb(sys,i){
  const pal=sys==='S'?((XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{}):(XP.abdulgen||{});
  const c=pal[i]||pal[String(i)];
  return c||null; // never fall back to zone-view / debug colours
}
function cmSrcName(sys,i){const e=cmEntry(sys,i);if(e&&e.name)return e.name;const z=CM.zones[sys]&&CM.zones[sys][i];return z?z.name:('index '+i)}
function cmLine(){return [33,34,35,36,37,38,39,40,41,42,43,44,45,46,47]}
function cmIndices(sys){
  const keys=Object.keys(cmBlock(sys)).map(Number).sort((a,b)=>a-b);
  if(CM.showExtras)return keys;
  const line=new Set(cmLine());
  return keys.filter(i=>line.has(i));
}
function cmText(){
  if(!CM.map)return null;
  const x={format:'nhl-colour-zone-map',version:1,about:CM.map.about||CM_ABOUT,
    produced_by:CM.map.produced_by||'scripts/build_colour_zone_map.py',
    palettes:CM.map.palettes||{pc:'zones/pc95.json (colours from abdul_palette_complete.act)',genesis:'palettes/abdul_genesis_fight_psd.json',snes:'palettes/snes94_guide.json'}};
  const pack=block=>{
    const o={};for(const k of Object.keys(block||{}).map(Number).sort((a,b)=>a-b)){
      const e=block[String(k)],row={name:e.name,pc:e.pc==null?null:e.pc,prefill:e.prefill==null?null:e.prefill,prefill_from:e.prefill_from||null};
      if(e.also_pc&&e.also_pc.length)row.also_pc=e.also_pc;o[String(k)]=row}
    return o};
  x.genesis_to_pc=pack(CM.map.genesis_to_pc);x.snes_to_pc=pack(CM.map.snes_to_pc);
  return JSON.stringify(x,null,1)+'\n'}
function cmDirty(){return !!(CM.map&&CM.saved!=null&&cmText()!==CM.saved)}

/* ---------- open / close ---------- */
async function cmOpen(){
  if(typeof AM!=='undefined'&&AM.open)amClose();
  if(typeof CZ!=='undefined'&&CZ.open)czClose();
  if(typeof SB!=='undefined'&&SB.open)sbClose();
  if(!$('#zoomview').hidden)closeZoom();
  if(!$('#modal').hidden){$('#modal').hidden=true;$('#modalbox').classList.remove('skbox')}
  CM.open=true;$('#cmview').hidden=false;document.body.classList.add('cm');cmBtn();tip.style.display='none';
  $('#cmmain').innerHTML='<div class="cmdim">Loading palettes and the colour map\u2026</div>';
  try{await cmLoad()}catch(e){$('#cmmain').innerHTML='<div class="cmwarn">Could not load the colour map ('+cmEsc(e.message)+'). Run serve.py.</div>';return}
  if(!CM.open)return;
  cmRender();cmPreview()}
function cmClose(){CM.open=false;document.body.classList.remove('cm');$('#cmview').hidden=true;cmBtn();if(typeof render==='function')render()}
function cmBtn(){const b=$('#cmbtn');if(!b)return;b.textContent=CM.open?'Back to sheet':'Colour map';b.classList.toggle('on',CM.open);
  b.dataset.tip=CM.open?'Back to the sheet of frames (Esc)':'Colour map: assign each SNES and Genesis colour to a 95 PC zone. Saved to data/colour_zone_map.json. Does not change frames or tags.'}
async function cmLoad(){
  if(CM.map&&CM.zones.P)return;
  const [pmap,pc,gen,snes]=await Promise.all([
    getJSON('data/'+CM_FILE),getJSON('zones/pc95.json'),getJSON('zones/genesis94.json'),getJSON('zones/snes94.json')]);
  if(!pmap||pmap.format!=='nhl-colour-zone-map')throw new Error('data/'+CM_FILE+' is missing or the wrong format');
  CM.map=pmap;CM.saved=cmText();
  const idx=z=>{const o={};for(const e of z.entries||[])o[e.index]=e;return o};
  CM.zones={P:idx(pc),G:idx(gen),S:idx(snes)};
}

/* ---------- assign ---------- */
function cmSelect(sys,i){CM.sel={sys,i:+i};cmRender()}
function cmAssign(pc){
  if(!CM.sel){cmHint('Click a Genesis or SNES colour first, then a 95 PC zone.');return}
  const e=cmEntry(CM.sel.sys,CM.sel.i);if(!e)return;
  e.pc=pc==null?null:+pc;cmRender();cmPreview()}
function cmReset(sys,i){const e=cmEntry(sys,i);if(!e)return;e.pc=e.prefill==null?null:e.prefill;if(CM.sel&&CM.sel.sys===sys&&CM.sel.i===i){}cmRender();cmPreview()}
function cmHint(t){CM.hint=t;cmInfo();clearTimeout(CM.hintT);CM.hintT=setTimeout(()=>{CM.hint='';cmInfo()},5000)}
function cmCounts(block){
  const vals=Object.values(block||{});
  return {n:vals.length,mapped:vals.filter(e=>e.pc!=null).length,edited:vals.filter(e=>e.pc!==e.prefill).length}}
function cmInfo(){
  const el=$('#cminfo');if(!el||!CM.map)return;
  const g=cmCounts(CM.map.genesis_to_pc),s=cmCounts(CM.map.snes_to_pc);
  el.innerHTML='<span class="cmleft">'+(CM.hint?'<b class="cmhint">'+cmEsc(CM.hint)+'</b>':'Click a Genesis or SNES colour, then a 95 PC zone to map it. Save writes data/'+CM_FILE+' only.')+'</span>'+
    '<span class="cmright">Genesis '+g.mapped+'/'+g.n+' mapped'+(g.edited?' \u2022 '+g.edited+' edited':'')+
    ' \u2022 SNES '+s.mapped+'/'+s.n+' mapped'+(s.edited?' \u2022 '+s.edited+' edited':'')+
    ' \u2022 '+(cmDirty()?'<b class="cmdirty">unsaved</b>':'saved')+'</span>'}

/* ---------- swatches / rows ---------- */
function cmSwatch(rgb,i,tip,cls){
  const ink=cmInk(rgb);
  return '<button type="button" class="cmsw '+(cls||'')+'" style="background:'+cmCss(rgb)+';color:'+ink+'" data-tip="'+cmEsc(tip)+'">'+i+'</button>'}
function cmPcTip(i){
  const rgb=cmPcRgb(i),e=CM.zones.P&&CM.zones.P[i];
  let t='95 PC  #'+i+'  '+cmPcName(i);
  if(e&&e.group)t+='\nGroup: '+e.group;
  if(rgb)t+='\nRGB '+rgb.join(', ');
  t+='\nPalette: Abdul\'s 95 PC guide (abdul_palette_complete.act)';
  return t}
function cmSrcTip(sys,i){
  const plat=sys==='S'?'94 SNES':'Genesis (93G / 94G)';
  const rgb=cmSrcRgb(sys,i),e=cmEntry(sys,i);
  let t=plat+'  #'+i+'  '+cmSrcName(sys,i);
  if(rgb)t+='\nRGB '+rgb.join(', ');
  t+='\nPalette: '+(sys==='S'?'94S guide (snes94_guide.json)':'Abdul\'s Genesis palette (fight PSD)');
  if(e){
    if(e.pc!=null)t+='\nMaps to 95 PC  #'+e.pc+'  '+cmPcName(e.pc);
    else t+='\nNot mapped yet';
    if(e.prefill!=null)t+='\nPrefill: PC #'+e.prefill+(e.prefill_from?'  ('+e.prefill_from+')':'');
    else t+='\nPrefill: none (no existing table entry)';
    if(e.also_pc&&e.also_pc.length)t+='\nAlso in the source tables: '+e.also_pc.map(n=>'#'+n+' '+cmPcName(n)).join(', ');
    if(e.pc!==e.prefill)t+='\nEdited from the prefill';
  }
  return t}
function cmPcGrid(){
  let h='<div id="cmpc"><h2 class="cmhead">95 PC zones</h2><p class="cmnote">Abdul\'s 95 PC guide palette. Click a zone to assign it to the selected Genesis or SNES colour.</p>';
  for(const[title,idxs]of CM_PC_GROUPS){
    h+='<div class="cmpcgrp"><b>'+cmEsc(title)+'</b><div class="cmpcrow">';
    for(const i of idxs){
      const on=CM.sel&&cmEntry(CM.sel.sys,CM.sel.i)&&cmEntry(CM.sel.sys,CM.sel.i).pc===i;
      h+='<span class="cmpccell" data-pc="'+i+'">'+cmSwatch(cmPcRgb(i),i,cmPcTip(i),on?'on':'')+'<span class="cmlab">'+cmEsc(cmPcName(i))+'</span></span>'}
    h+='</div></div>'}
  h+='<p class="cmtyped"><label>Or type a 95 PC index <input id="cmpcnum" type="number" min="0" max="254" data-tip="Any 95 PC palette index, including ones not shown above"></label> <button type="button" id="cmpcgo" data-tip="Map the selected Genesis or SNES colour to this 95 PC index">Map to this zone</button></p></div>';
  return h}
function cmRow(sys,i){
  const e=cmEntry(sys,i)||{pc:null,prefill:null};
  const sel=CM.sel&&CM.sel.sys===sys&&CM.sel.i===i;
  const edited=e.pc!==e.prefill;
  const dest=e.pc!=null?cmSwatch(cmPcRgb(e.pc),e.pc,cmPcTip(e.pc),'dest')+'<span class="cmlab"><b>#'+e.pc+'</b> '+cmEsc(cmPcName(e.pc))+'</span>':'<span class="cmunmap">not mapped</span>';
  let acts='<button type="button" class="cmclear" data-tip="Clear this mapping">Clear</button>';
  if(edited)acts+='<button type="button" class="cmreset" data-tip="Restore the prefill (PC '+(e.prefill==null?'none':'#'+e.prefill)+')">Reset</button>';
  return '<div class="cmrow'+(sel?' on':'')+(edited?' edited':'')+'" data-sys="'+sys+'" data-i="'+i+'" data-tip="'+cmEsc(cmSrcTip(sys,i))+'">'+
    cmSwatch(cmSrcRgb(sys,i),i,cmSrcTip(sys,i),'src')+
    '<span class="cmlab"><b>#'+i+'</b> '+cmEsc(cmSrcName(sys,i))+'</span>'+
    '<span class="cmarrow" aria-hidden="true">\u2192</span>'+dest+
    '<span class="cmacts">'+acts+'</span></div>'}
function cmCol(sys,title,palNote){
  const idxs=cmIndices(sys);
  return '<section class="cmcol" data-sys="'+sys+'"><h2 class="cmhead">'+cmEsc(title)+'</h2><p class="cmnote">'+cmEsc(palNote)+'</p>'+
    idxs.map(i=>cmRow(sys,i)).join('')+'</section>'}

function cmRender(){
  if(!CM.open||!CM.map)return;
  const main=$('#cmmain');
  main.innerHTML=cmPcGrid()+
    '<div id="cmright"><div id="cmcols">'+
      cmCol('G','Genesis  (93G / 94G)',"Abdul's Genesis palette (fight PSD). Same colours on 93G and 94G.")+
      cmCol('S','94 SNES',"94S guide palette. Click a colour, then a 95 PC zone.")+
    '</div>'+
    '<div id="cmprevwrap"><h2 class="cmhead">Preview</h2>'+
      '<div class="cmprevbar">'+
        '<label>Game <select id="cmgame" data-tip="Which game the preview frame comes from"><option value="94G">94G (Genesis)</option><option value="93G">93G (Genesis exclusives)</option><option value="94S">94S (SNES)</option></select></label>'+
        '<button type="button" id="cmfprev" data-tip="Previous frame">Prev</button>'+
        '<label>Frame <input id="cmframe" type="number" min="0" data-tip="Frame number (Genesis and SNES count from 1)"></label>'+
        '<button type="button" id="cmfnext" data-tip="Next frame">Next</button>'+
        '<label class="cmex"><input type="checkbox" id="cmextras"'+(CM.showExtras?' checked':'')+' data-tip="Show ice chips, blood and other non-player indices, including unmapped ones"> Show other indices</label>'+
      '</div>'+
      '<div id="cmprev">'+
        '<div class="cmpanel"><div class="cmpcap" id="cmcap0"></div><canvas id="cmcv0"></canvas></div>'+
        '<div class="cmpanel"><div class="cmpcap" id="cmcap1"></div><canvas id="cmcv1"></canvas></div>'+
      '</div><p id="cmprevnote" class="cmnote"></p></div></div>';
  $('#cmgame').value=CM.prev.game;$('#cmframe').value=CM.prev.frame;
  cmBind();cmInfo();cmPreview()}
function cmBind(){
  $$('#cmpc .cmpccell').forEach(el=>el.onclick=()=>cmAssign(+el.dataset.pc));
  const go=$('#cmpcgo');if(go)go.onclick=()=>{const n=parseInt($('#cmpcnum').value,10);if(Number.isInteger(n)&&n>=0&&n<=254)cmAssign(n);else cmHint('Type a 95 PC index from 0 to 254.')};
  if($('#cmpcnum'))$('#cmpcnum').onkeydown=e=>{if(e.key==='Enter'){e.stopPropagation();go.onclick()}};
  $$('#cmcols .cmrow').forEach(row=>{
    row.onclick=e=>{
      if(e.target.closest('.cmclear')){e.stopPropagation();CM.sel={sys:row.dataset.sys,i:+row.dataset.i};cmAssign(null);return}
      if(e.target.closest('.cmreset')){e.stopPropagation();cmReset(row.dataset.sys,+row.dataset.i);return}
      cmSelect(row.dataset.sys,+row.dataset.i)}});
  $('#cmgame').onchange=()=>{CM.prev.game=$('#cmgame').value;cmPreview()};
  $('#cmframe').onchange=$('#cmframe').onkeydown=e=>{if(e.type==='keydown'&&e.key!=='Enter')return;if(e.key==='Enter')e.stopPropagation();const n=parseInt($('#cmframe').value,10);if(Number.isInteger(n)){CM.prev.frame=n;cmPreview()}};
  $('#cmfprev').onclick=()=>cmStepFrame(-1);$('#cmfnext').onclick=()=>cmStepFrame(1);
  $('#cmextras').onchange=()=>{CM.showExtras=$('#cmextras').checked;cmRender();cmPreview()}}

/* ---------- preview ---------- */
function cmDecodeFrames(j){const out={};for(const[k,v]of Object.entries(j.frames||{})){const b=atob(v.b64),a=new Uint8Array(b.length);for(let i=0;i<a.length;i++)a[i]=b.charCodeAt(i);out[k]={w:v.w,h:v.h,px:a}}return out}
async function cmLoadFrames(game){
  if(CM.frames[game])return CM.frames[game];
  const g=GAMES[game];if(!g)throw new Error('unknown game '+game);
  const j=await getJSON(g.frames);CM.frames[game]=cmDecodeFrames(j);return CM.frames[game]}
function cmDraw(cv,fr,pal,tr,scale){
  const w=fr.w,h=fr.h,z=scale||8;cv.width=w*z;cv.height=h*z;cv.style.width=w*z+'px';cv.style.height=h*z+'px';
  const ctx=cv.getContext('2d');ctx.imageSmoothingEnabled=false;
  const im=ctx.createImageData(w,h);const d=im.data;
  for(let i=0;i<fr.px.length;i++){
    const v=fr.px[i],o=i*4;
    if(v===tr){d[o]=40;d[o+1]=40;d[o+2]=40;d[o+3]=255;continue}
    const c=pal[v]||pal[String(v)]||[160,160,160];
    d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255}
  const tmp=document.createElement('canvas');tmp.width=w;tmp.height=h;tmp.getContext('2d').putImageData(im,0,0);
  ctx.imageSmoothingEnabled=false;ctx.drawImage(tmp,0,0,w*z,h*z)}
function cmSrcPal(game){
  const pal=new Array(256).fill(null);
  const src=game==='94S'?((XP.xpal&&XP.xpal.snesguide&&XP.xpal.snesguide.S)||{}):(XP.abdulgen||{});
  for(const k in src)pal[+k]=src[k];
  return pal}
function cmMapPal(game){
  const pal=new Array(256).fill(null);
  const sys=game==='94S'?'S':'G';const block=cmBlock(sys);
  for(const[k,e]of Object.entries(block)){
    if(e&&e.pc!=null){const c=cmPcRgb(e.pc);if(c)pal[+k]=c}}
  return pal}
async function cmPreview(){
  if(!CM.open||!CM.map)return;
  const game=CM.prev.game;let frame=CM.prev.frame;
  const cap0=$('#cmcap0'),cap1=$('#cmcap1'),note=$('#cmprevnote');
  if(!cap0)return;
  const plat=game==='94S'?'94 SNES':(game+'  Genesis');
  const srcPalName=game==='94S'?"94S guide palette":"Abdul's Genesis palette";
  try{
    const frames=await cmLoadFrames(game);
    const keys=Object.keys(frames).map(Number).sort((a,b)=>a-b);
    if(!frames[frame]&&!frames[String(frame)]){
      if(keys.length){frame=keys[0];CM.prev.frame=frame;if($('#cmframe'))$('#cmframe').value=frame}
    }
    const fr=frames[frame]||frames[String(frame)];
    if(!fr){cap0.textContent=plat+' original';cap1.textContent=plat+' recoloured to 95 PC';note.textContent='No frame '+frame+' in '+game+'.';return}
    const tr=game==='95PC'?255:0;
    const srcPal=cmSrcPal(game),mapPal=cmMapPal(game);
    // Unmapped pixels keep the original Abdul / guide colour (no debug stand-in).
    for(let i=0;i<256;i++)if(!mapPal[i]&&srcPal[i])mapPal[i]=srcPal[i];
    const z=Math.max(7,Math.min(14,Math.floor(260/Math.max(fr.w,fr.h))));
    cmDraw($('#cmcv0'),fr,srcPal,tr,z);cmDraw($('#cmcv1'),fr,mapPal,tr,z);
    cap0.textContent=plat+'  #'+frame+'  original  ('+srcPalName+')';
    cap1.textContent=plat+'  #'+frame+'  recoloured to 95 PC  (Abdul\'s 95 PC palette)';
    const used={};for(const v of fr.px)if(v!==tr)used[v]=(used[v]||0)+1;
    const sys=game==='94S'?'S':'G';
    const unmapped=Object.keys(used).map(Number).filter(i=>{const e=cmEntry(sys,i);return !e||e.pc==null}).sort((a,b)=>a-b);
    note.textContent=unmapped.length?('Unmapped colours in this frame stay in the original palette: '+unmapped.map(i=>'#'+i+' '+cmSrcName(sys,i)).join(', ')+'.'):'Every colour in this frame has a 95 PC zone.';
  }catch(e){note.textContent='Could not load '+game+' frames ('+e.message+').'}}
function cmStepFrame(d){
  const game=CM.prev.game,frames=CM.frames[game];if(!frames){CM.prev.frame=Math.max(1,CM.prev.frame+d);cmPreview();return}
  const keys=Object.keys(frames).map(Number).sort((a,b)=>a-b);if(!keys.length)return;
  let i=keys.indexOf(+CM.prev.frame);if(i<0)i=d>0?-1:0;
  i=(i+d+keys.length)%keys.length;CM.prev.frame=keys[i];if($('#cmframe'))$('#cmframe').value=CM.prev.frame;cmPreview()}

function cmHelp(){
  modal('<h2>Colour map</h2><ul>'+
    '<li>This view maps each <b>94 SNES</b> and <b>Genesis (93G / 94G)</b> colour index to one <b>95 PC zone</b>. It does not change frame pixels or tags.</li>'+
    '<li>Swatches use Abdul\'s palettes: the 95 PC guide (<code>abdul_palette_complete.act</code>), the Genesis fight-PSD palette, and the 94S guide. Zone-view / debug colours are not used.</li>'+
    '<li>The file is prefilled from the existing zone and backport tables. Hover a colour for its name, RGB, the prefill source, and any other 95 PC zones those tables mention.</li>'+
    '<li>Click a Genesis or SNES colour, then a 95 PC zone. <b>Clear</b> removes a mapping; <b>Reset</b> restores the prefill.</li>'+
    '<li>The preview shows a frame in its own Abdul / guide palette next to the same frame recoloured through the map. Unmapped colours keep the original palette.</li>'+
    '<li><b>Save</b> (Ctrl+S) writes <code>data/colour_zone_map.json</code> only. <b>Esc</b> or <b>Back to sheet</b> returns to the sheet.</li></ul>')}

if($('#cmbtn'))$('#cmbtn').onclick=()=>CM.open?requestView('sheet'):requestView('cm');
document.addEventListener('keydown',e=>{
  if(!CM.open)return;
  if(!$('#modal').hidden){if(typeof leaveModalKey==='function'&&leaveModalKey(e)){e.stopImmediatePropagation();return}if(e.key==='Escape'){$('#modal').hidden=true;e.stopImmediatePropagation()}return}
  const typ=e.target&&((e.target.tagName==='INPUT'&&(e.target.type==='text'||e.target.type==='number'))||e.target.tagName==='TEXTAREA'||e.target.tagName==='SELECT');
  if(typ){if(e.key==='Escape'){e.target.blur();e.stopImmediatePropagation()}return}
  if(e.key==='Escape'){requestView('sheet');e.stopImmediatePropagation()}
},true);
