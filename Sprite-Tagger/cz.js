/* Colour Zones view (Genesis first). Name what is inside each palette zone (index), and label pixels
   per sprite with those sub-names. Data lives in data/<game>.zones.json, never in the tag file.
   Frame pixels are never changed: this only reads S.frames and draws on a canvas. Sprites are placed
   on their own origin (0,0) from data/origins_*.json, the same convention as the preview. */
'use strict';
// Overlay colours: no red and no green (colour-blind safe), high contrast on the dimmed grey sprites.
const CZ_HL=[[255,212,0],[0,229,255],[255,110,199],[255,255,255],[230,159,0],[77,157,255]];  // highlighted zones
const CZ_LC=[[86,180,233],[255,255,255],[230,159,0],[176,124,255],[255,110,199],[40,110,255],[0,229,255],[255,212,0]]; // sub-name labels (sky blue first: unlike the yellow first highlight)
const CZ_ZL=[1,2,3,4,5,6,8,10,12,16,20,24,32,40,48];
const CZ_TOOLS=[['zone','Zone','Z','Click a pixel to pick its colour zone (same as clicking the zone in the left list; Ctrl/Shift+click adds more). In every other tool, Ctrl+click on a pixel picks its zone'],
  ['hand','Hand','H','Pan the view (or scroll / two-finger drag, hold Space, or drag with the middle button)'],
  ['pencil','Pencil','B','Paint single pixels with the current sub-name label (only pixels of that label\'s zone change)'],
  ['eraser','Eraser','E','Remove the label from single pixels'],
  ['rect','Rectangle','M','Drag a rectangle to select pixels (across several sprites too)'],
  ['poly','Polygon','L','Click points, then click the first point, double-click or press Enter to close. Esc cancels'],
  ['magic','Magic','W','Select the connected pixels of the same zone (4-neighbour) in one sprite']];
const CZ_MODES=[['replace','Replace','New selection replaces the old one'],['add','Add','Add to the selection (hold Shift, or key +)'],['sub','Subtract','Remove from the selection (hold Alt, or key -)']];
const CZ={open:false,frames:[],kof:new Map(),cols:8,z:6,ox:8,oy:8,hl:[],act:null,sub:null,tool:'zone',mode:'replace',all:[],solo:false,hz:null,edges:new Map(),
  sel:new Map(),poly:null,drag:null,hover:null,actF:null,cache:new Map(),ver:0,lab:new Map(),need:false,space:false,cnt:{},box:{L:0,T:0,cw:8,ch:8},hint:''};

/* ---------- data ---------- */
function czGameOK(g){return !!(GAMES[g]&&GAMES[g].czones)}
function czEmpty(game,base){const g=GAMES[game];return{format:'nhl-sprite-colour-zones',version:1,game,frame_base:base??1,
  palette_zones:'../zones/'+g.zones.split('/').pop(),frames_file:'../'+g.frames,
  about:'Colour Zones data for the Sprite Tagger. zones: per palette index, an optional name and a list of sub-names (what is inside that zone). labels: per frame, per "<index>/<sub id>", the pixels (runs over the row-major frame bitmap) given that sub-name, with state suggested or approved. Frame pixels are never changed.',
  zones:{},labels:{}}}
function czText(o){return JSON.stringify(o,(k,v)=>k==='runs'?'\u0000'+JSON.stringify(v):v,1).replace(/"\\u0000([^"]*)"/g,'$1')+'\n'}
function czReset(){CZ.edges.clear();CZ.hz=null;CZ.all=[];CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel=new Map();CZ.poly=null;CZ.actF=null;CZ.lab.clear();CZ.cache.clear();CZ.ver++}
function czZone(i,make){let z=S.cz.zones[i];if(!z&&make)z=S.cz.zones[i]={name:'',subs:[],next:1};return z}
function czZoneKeep(i){const z=S.cz.zones[i];if(z&&!z.name&&!z.subs.length&&!z.request&&!z.approved)delete S.cz.zones[i]}
// Zone status for the tagger and for whoever processes the file:
//  not started -> sub-zones defined (>=1 sub-name, no pixels labelled) -> suggested (any suggested label) -> approved
//  (every label approved and the zone was marked approved with "Approve zone"). 'request' is a separate marker.
const CZ_ST=[['none','not started'],['defined','sub-zones defined'],['suggested','suggested'],['labelled','labelled'],['approved','approved']];
function czStatus(i){
  const z=S.cz.zones[i];if(!z||!z.subs.length)return 'none';
  let lab=0,sug=0;const pre=i+'/';
  for(const L of Object.values(S.cz.labels))for(const[k,e]of Object.entries(L))if(k.startsWith(pre)){lab++;if(e.state==='suggested')sug++}
  if(sug)return 'suggested';if(!lab)return 'defined';return z.approved?'approved':'labelled'}
function czStatusName(st){return(CZ_ST.find(x=>x[0]===st)||[0,st])[1]}
// Writes the derived status into every zone entry so the data file shows it (called before each edit snapshot).
function czSyncStatus(){for(const i of Object.keys(S.cz.zones)){const z=S.cz.zones[i],st=czStatus(+i);if(z.approved&&(st==='suggested'||st==='defined'))delete z.approved;z.status=st}}
function czApproveZone(i){let n=0;const pre=i+'/';
  for(const[f,L]of Object.entries(S.cz.labels)){let ch=false;const c={};for(const[k,e]of Object.entries(L)){if(k.startsWith(pre)&&e.state!=='approved'){c[k]={...e,state:'approved'};ch=true;n++}else c[k]=e}if(ch)S.cz.labels[f]=c}
  const z=czZone(i,true);z.approved=true;return n}
function czKey(i,id){return i+'/'+id}
function czParse(k){const j=k.indexOf('/');return{zone:+k.slice(0,j),id:k.slice(j+1)}}
function czSubOf(k){if(!k)return null;const p=czParse(k);const z=S.cz.zones[p.zone];const s=z&&z.subs.find(s=>s.id===p.id);return s?{zone:p.zone,id:p.id,s,n:z.subs.indexOf(s)}:null}
function czLabCol(k){const o=czSubOf(k);return CZ_LC[(o?o.n:0)%CZ_LC.length]}
function czLabName(k){const o=czSubOf(k);return o?o.s.name:k}
function czZoneName(i){const z=S.cz&&S.cz.zones[i];return (z&&z.name)||''}
function czFileName(i){return (S.zname[i]||{}).name||'?'}
function rgb(c){return 'rgb('+c.map(Math.round).join(',')+')'}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
// decoded labels of a frame: m[i] = 0 (none) or 1 + index into keys. Cached until the entry object changes.
function czMasks(f){
  const src=S.cz.labels[f];const c=CZ.lab.get(f);if(c&&c.src===src)return c;
  const fr=S.frames[f];const m=new Uint16Array(fr.px.length);const keys=src?Object.keys(src):[];
  keys.forEach((k,j)=>{for(const[a,l]of src[k].runs||[])m.fill(j+1,a,a+l)});
  const o={src,keys,m};CZ.lab.set(f,o);return o}
function czGetLab(f,i){const o=czMasks(f);const j=o.m[i];return j?o.keys[j-1]:null}
// Set pixels idx of frame f to label key (null = remove). A label that gains pixels from a human edit becomes approved.
function czWrite(f,idx,key,state='approved',src='human'){
  const o=czMasks(f);const old=S.cz.labels[f]||{};const keys=[...o.keys];const m=new Uint16Array(o.m);
  let j=0;if(key){j=keys.indexOf(key)+1;if(!j){keys.push(key);j=keys.length}}
  let n=0;for(const i of idx){if(m[i]===j)continue;m[i]=j;n++}
  if(!n)return 0;
  const out={};
  keys.forEach((k,jj)=>{const mk=new Uint8Array(m.length);let any=0;for(let i=0;i<m.length;i++)if(m[i]===jj+1){mk[i]=1;any=1}
    if(!any)return;const runs=encodeRuns(mk);out[k]=k===key?{runs,state,src}:{...old[k],runs}});
  if(Object.keys(out).length)S.cz.labels[f]=out;else delete S.cz.labels[f];
  CZ.ver++;return n}
// For a later auto-suggest step: czSuggest(frame, '43/s1', [pixel indices]) stores a suggested label.
function czSuggest(f,key,idx){return czWrite(f,idx,key,'suggested','auto')}

/* ---------- open / layout ---------- */
function czOpen(){
  if(!S.tags)return;
  if(!czGameOK(S.game))return status('<b>Colour Zones</b> is for the Genesis sets (94G, 93G) for now.');
  if(!$('#zoomview').hidden)closeZoom();
  CZ.open=true;$('#czview').hidden=false;document.body.classList.add('cz');tip.style.display='none';czBtn();
  $('#czonlysel').checked=S.sel.size>1;czSetFrames();czFit();czPanel();czTools();updHistBtns();
}
function czClose(){CZ.open=false;CZ.poly=null;$('#czview').hidden=true;document.body.classList.remove('cz');czBtn();render();updateSide()}
function czBtn(){const b=$('#czbtn');b.textContent=CZ.open?'Back to sheet':'Colour Zones';b.classList.toggle('on',CZ.open);
  b.dataset.tip=CZ.open?'Back to the sheet of frames (Esc when nothing is selected)':(czGameOK(S.game)?CZBTN_TIP:b.dataset.tip)}
function czSetFrames(){
  const useSel=$('#czonlysel').checked&&S.sel.size;
  let fs=S.order.slice();if(useSel){fs=fs.filter(f=>S.sel.has(f));if(!fs.length)fs=[...S.sel].sort((a,b)=>a-b)}
  CZ.all=fs;
  if(CZ.solo){if(CZ.actF==null||!fs.includes(CZ.actF))CZ.actF=fs.length?fs[0]:null;fs=CZ.actF!=null?[CZ.actF]:[]}
  CZ.frames=fs;CZ.kof=new Map(fs.map((f,k)=>[f,k]));
  let L=0,R=1,T=0,B=1;
  for(const f of fs){const fr=S.frames[f];const[ox,oy]=originOf(f,fr);L=Math.max(L,ox);T=Math.max(T,oy);R=Math.max(R,fr.w-ox);B=Math.max(B,fr.h-oy)}
  CZ.box={L,T,cw:L+R+4,ch:T+B+4};
  CZ.cols=CZ.solo?1:Math.max(1,Math.min(60,+$('#czcols').value||8));
  const c={};for(const f of fs)for(const v of S.frames[f].px)if(v!==S.tr)c[v]=(c[v]||0)+1;CZ.cnt=c;
  for(const f of [...CZ.sel.keys()])if(!CZ.kof.has(f))CZ.sel.delete(f);
  if(CZ.actF!=null&&!CZ.kof.has(CZ.actF))CZ.actF=null;
  czFramesUI();czDraw();
}
function czFramesUI(){
  const i=CZ.actF!=null?CZ.all.indexOf(CZ.actF):-1;
  $('#czpos').textContent=(CZ.actF!=null&&i>=0?'#'+CZ.actF+'  ('+(i+1)+' of '+CZ.all.length+')':CZ.all.length+' sprite'+(CZ.all.length===1?'':'s'));
  $('#czsolo').textContent=CZ.solo?'Active only':'All sprites';$('#czsolo').classList.toggle('on',CZ.solo);$('#czcols').disabled=CZ.solo;
  $('#czprev').disabled=$('#cznext').disabled=!CZ.all.length;
  $$('#czclass button').forEach(b=>{const e=CZ.actF!=null&&T(CZ.actF);b.disabled=!e;b.classList.toggle('on',!!e&&e.class.value===b.dataset.cls)});
  if(document.activeElement!==$('#czgoto'))$('#czgoto').value=CZ.actF!=null?CZ.actF:'';
}
// change the active sprite by d steps through the current list (wraps)
function czStepFrame(d){
  const L=CZ.all;if(!L.length)return;let i=CZ.actF!=null?L.indexOf(CZ.actF):-1;
  i=i<0?(d>0?0:L.length-1):(i+d+L.length)%L.length;CZ.actF=L[i];
  if(CZ.solo){czSetFrames();czFit()}else{czFramesUI();czReveal(CZ.actF)}
  czPanel()}
function czGoto(n){
  if(!Number.isInteger(n))return;
  if(!CZ.all.includes(n))return czHint('Frame #'+n+' is not in the current list (check Show, Filter and Selected only).');
  CZ.actF=n;if(CZ.solo){czSetFrames();czFit()}else{czFramesUI();czReveal(n)}czPanel()}
function czSetSolo(on){CZ.solo=on;if(on&&CZ.actF==null)CZ.actF=CZ.all[0]??null;czSetFrames();czFit();czPanel()}
function czStageWH(){const cv=$('#czcv');return[cv.clientWidth||800,cv.clientHeight||600]}
function czFit(){
  const[W,H]=czStageWH();const need=CZ.cols*CZ.box.cw;let z=1;
  const rows=Math.max(1,Math.ceil(CZ.frames.length/CZ.cols));   // a single sprite is fitted to the height as well
  for(const v of CZ_ZL)if(v*need<=W-16&&(!CZ.solo||v*rows*CZ.box.ch<=H-16))z=v;
  CZ.z=z;CZ.ox=8;CZ.oy=8;czZoomUI();czDraw()}
function czZoomUI(){
  const s=$('#czzsel');const zs=CZ_ZL.includes(CZ.z)?CZ_ZL:[...CZ_ZL,CZ.z].sort((a,b)=>a-b);
  if([...s.options].map(o=>+o.value).join()!==zs.join())s.innerHTML=zs.map(v=>'<option value="'+v+'">'+v+'x</option>').join('');
  s.value=String(CZ.z)}
function czZoomTo(z2,mx,my,keepFine){
  z2=Math.max(1,Math.min(48,Math.round(+z2||1)));const[W,H]=czStageWH();if(mx==null){mx=W/2;my=H/2}
  const wx=(mx-CZ.ox)/CZ.z,wy=(my-CZ.oy)/CZ.z;CZ.z=z2;if(!keepFine)CZ._zFine=z2;CZ.ox=Math.round(mx-wx*z2);CZ.oy=Math.round(my-wy*z2);czZoomUI();czDraw()}
function czStep(d,mx,my){let i=CZ_ZL.indexOf(CZ.z);if(i<0)i=CZ_ZL.findIndex(v=>v>CZ.z)-(d>0?1:0);
  i=Math.max(0,Math.min(CZ_ZL.length-1,i+d));czZoomTo(CZ_ZL[i],mx,my)}
function czWheelPx(e,axis){
  const d=axis==='x'?e.deltaX:e.deltaY;
  if(e.deltaMode===1)return d*16;if(e.deltaMode===2)return d*((axis==='x'?e.currentTarget.clientWidth:e.currentTarget.clientHeight)||400);
  return d}
function czWheelZoom(e,mx,my){
  const dy=czWheelPx(e,'y');
  // Discrete mouse-wheel notches (or line/page mode): one allowed list step.
  if(e.deltaMode!==0||Math.abs(dy)>=80){czStep(dy<0?1:-1,mx,my);return}
  // Small trackpad pinch deltas (ctrlKey wheel): scale continuously, snap to a crisp integer 1–48.
  CZ._zFine=Math.max(1,Math.min(48,(CZ._zFine||CZ.z)*Math.pow(2,-dy/240)));
  const z2=Math.round(CZ._zFine);if(z2!==CZ.z)czZoomTo(z2,mx,my,true)}
function czOnWheel(e){
  e.preventDefault();const[mx,my]=czMXY(e);
  if(e.ctrlKey||e.metaKey){czWheelZoom(e,mx,my);return}
  let dx=czWheelPx(e,'x'),dy=czWheelPx(e,'y');
  if(e.shiftKey&&!dx){dx=dy;dy=0}
  CZ.ox-=Math.round(dx);CZ.oy-=Math.round(dy);czDraw()}
function czSpriteXY(k,f){const{cw,ch,L,T}=CZ.box;const[ox,oy]=originOf(f,S.frames[f]);return[(k%CZ.cols)*cw+2+L-ox,((k/CZ.cols)|0)*ch+2+T-oy]}
function czHit(mx,my){
  const{cw,ch}=CZ.box;const wx=(mx-CZ.ox)/CZ.z,wy=(my-CZ.oy)/CZ.z;if(wx<0||wy<0)return null;
  const c=Math.floor(wx/cw),r=Math.floor(wy/ch);if(c>=CZ.cols)return null;const k=r*CZ.cols+c;if(k>=CZ.frames.length)return null;
  const f=CZ.frames[k],fr=S.frames[f];const[sx,sy]=czSpriteXY(k,f);const x=Math.floor(wx-sx),y=Math.floor(wy-sy);
  const ins=x>=0&&y>=0&&x<fr.w&&y<fr.h;const i=ins?y*fr.w+x:-1;
  return{f,k,x,y,i,v:ins?fr.px[i]:null,wx,wy,ins:ins&&fr.px[i]!==S.tr}}
function czReveal(f){const k=CZ.kof.get(f);if(k==null)return;const[W,H]=czStageWH();const{cw,ch}=CZ.box;
  const x=(k%CZ.cols)*cw*CZ.z,y=((k/CZ.cols)|0)*ch*CZ.z;
  if(CZ.ox+x<0||CZ.ox+x+cw*CZ.z>W)CZ.ox=Math.round(W/2-x-cw*CZ.z/2);
  if(CZ.oy+y<0||CZ.oy+y+ch*CZ.z>H)CZ.oy=Math.round(H/2-y-ch*CZ.z/2);czDraw()}

/* ---------- hover outline + zone pick ---------- */
// Segments (x0,y0,x1,y1 in sprite pixels) around the pixels of one palette index. Frames never change, so cached for good.
function czEdges(f,zone){
  const key=f+':'+zone;let a=CZ.edges.get(key);if(a)return a;
  const fr=S.frames[f],w=fr.w,h=fr.h,px=fr.px;a=[];
  for(let i=0;i<px.length;i++){if(px[i]!==zone)continue;const x=i%w,y=(i/w)|0;
    if(y===0||px[i-w]!==zone)a.push(x,y,x+1,y);if(y===h-1||px[i+w]!==zone)a.push(x,y+1,x+1,y+1);
    if(x===0||px[i-1]!==zone)a.push(x,y,x,y+1);if(x===w-1||px[i+1]!==zone)a.push(x+1,y,x+1,y+1)}
  CZ.edges.set(key,a);return a}
function czSetHover(z){
  if(z===CZ.hz)return;CZ.hz=z;
  $$('#czzones .czrow').forEach(r=>r.classList.toggle('hov',z!=null&&+r.dataset.i===z));
  czDraw()}
// The one place a zone gets picked: used by a click on its swatch in the list and by a click on a pixel of it.
function czPickZone(i,additive){
  if(additive){const j=CZ.hl.indexOf(i);if(j>=0)CZ.hl.splice(j,1);else CZ.hl.push(i)}
  else CZ.hl=CZ.hl.length===1&&CZ.hl[0]===i?[]:[i];
  CZ.act=CZ.hl.includes(i)?i:(CZ.hl.at(-1)??i);
  if(CZ.sub&&czParse(CZ.sub).zone!==CZ.act)CZ.sub=null;
  czPruneSel();CZ.ver++;czPanel();czDraw();czInfo();
  const r=$('#czzones .czrow[data-i="'+CZ.act+'"]');if(r)r.scrollIntoView({block:'nearest'})}

/* ---------- drawing ---------- */
function czSprite1x(f){
  const c=CZ.cache.get(f);if(c&&c.ver===CZ.ver)return c.cv;
  const fr=S.frames[f];const cv=c?c.cv:document.createElement('canvas');cv.width=fr.w;cv.height=fr.h;
  const ctx=cv.getContext('2d');const im=ctx.createImageData(fr.w,fr.h);const d=im.data;
  const hl=CZ.hl,dim=$('#czdim').checked&&hl.length>0,showL=$('#czlabels').checked;
  const lab=showL?czMasks(f):null;const lc=lab?lab.keys.map(czLabCol):null;const sug=lab?lab.keys.map(k=>S.cz.labels[f][k].state==='suggested'):null;
  for(let i=0;i<fr.px.length;i++){const v=fr.px[i];if(v===S.tr){d[i*4+3]=0;continue}
    let c=S.pal[v];const h=hl.length?hl.indexOf(v):-1;
    if(h>=0)c=CZ_HL[h%CZ_HL.length];else if(dim){const y=(c[0]*.3+c[1]*.59+c[2]*.11)*.28+16;c=[y,y,y]}
    if(lab&&lab.m[i]&&(!hl.length||h>=0||!dim)){const j=lab.m[i]-1;c=lc[j];if(sug[j])c=c.map(x=>x*.55)}
    d[i*4]=c[0];d[i*4+1]=c[1];d[i*4+2]=c[2];d[i*4+3]=255}
  ctx.putImageData(im,0,0);CZ.cache.set(f,{ver:CZ.ver,cv});return cv}
function czDraw(){if(!CZ.need){CZ.need=true;requestAnimationFrame(czPaint)}}
function czPaint(){
  CZ.need=false;if(!CZ.open)return;
  const cv=$('#czcv');const W=cv.clientWidth,H=cv.clientHeight;const dpr=devicePixelRatio||1;
  if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr)}
  const ctx=cv.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.imageSmoothingEnabled=false;
  ctx.fillStyle='#101010';ctx.fillRect(0,0,W,H);
  const z=CZ.z,{cw,ch}=CZ.box,n=CZ.frames.length,cols=CZ.cols;const showL=$('#czlabels').checked;
  const c0=Math.max(0,Math.floor(-CZ.ox/(cw*z))),c1=Math.min(cols-1,Math.floor((W-CZ.ox)/(cw*z)));
  const r0=Math.max(0,Math.floor(-CZ.oy/(ch*z))),r1=Math.floor((H-CZ.oy)/(ch*z));
  ctx.font='bold 16px "Segoe UI", Arial, sans-serif';ctx.textBaseline='top';
  for(let r=r0;r<=r1;r++)for(let c=c0;c<=c1;c++){const k=r*cols+c;if(k>=n)break;const f=CZ.frames[k],fr=S.frames[f];
    const x=CZ.ox+c*cw*z,y=CZ.oy+r*ch*z;const[sxw,syw]=czSpriteXY(k,f);const sx=CZ.ox+sxw*z,sy=CZ.oy+syw*z;
    ctx.fillStyle='#242424';ctx.fillRect(x+z,y+z,(cw-2)*z,(ch-2)*z);
    ctx.fillStyle='#363636';ctx.fillRect(sx,sy,fr.w*z,fr.h*z);
    ctx.drawImage(czSprite1x(f),sx,sy,fr.w*z,fr.h*z);
    if(z>=12){ctx.strokeStyle='rgba(0,0,0,.45)';ctx.lineWidth=1;ctx.beginPath();
      for(let i=1;i<fr.w;i++){ctx.moveTo(sx+i*z+.5,sy);ctx.lineTo(sx+i*z+.5,sy+fr.h*z)}
      for(let i=1;i<fr.h;i++){ctx.moveTo(sx,sy+i*z+.5);ctx.lineTo(sx+fr.w*z,sy+i*z+.5)}ctx.stroke()}
    if(showL&&z>=6&&S.cz.labels[f]){const o=czMasks(f);const sug=o.keys.map(k=>S.cz.labels[f][k].state==='suggested');const d=Math.max(2,z>>2);
      ctx.fillStyle='#000';for(let i=0;i<o.m.length;i++)if(o.m[i]&&sug[o.m[i]-1]){const px=i%fr.w,py=(i/fr.w)|0;ctx.fillRect(sx+px*z+(z-d)/2,sy+py*z+(z-d)/2,d,d)}}
    const m=CZ.sel.get(f);if(m)czOutline(ctx,m,fr,sx,sy,z);
    if(CZ.hz!=null)czHoverOutline(ctx,czEdges(f,CZ.hz),sx,sy,z);
    if(f===CZ.actF){ctx.strokeStyle='#ffd400';ctx.lineWidth=3;ctx.strokeRect(x+z+1.5,y+z+1.5,(cw-2)*z-3,(ch-2)*z-3)}
    const t='#'+f;const tw=ctx.measureText(t).width;ctx.fillStyle='rgba(0,0,0,.8)';ctx.fillRect(x+z+2,y+z+2,tw+8,20);ctx.fillStyle='#fff';ctx.fillText(t,x+z+6,y+z+4);
  }
  if(CZ.drag&&CZ.drag.kind==='rect'){const d=CZ.drag;const a=Math.min(d.x0,d.x1),b=Math.min(d.y0,d.y1);ctx.setLineDash([6,4]);ctx.lineWidth=2;
    ctx.strokeStyle='#000';ctx.strokeRect(a+.5,b+.5,Math.abs(d.x1-d.x0),Math.abs(d.y1-d.y0));ctx.strokeStyle='#fff';ctx.lineDashOffset=5;ctx.strokeRect(a+.5,b+.5,Math.abs(d.x1-d.x0),Math.abs(d.y1-d.y0));ctx.setLineDash([]);ctx.lineDashOffset=0}
  if(CZ.poly&&CZ.poly.pts.length){const P=CZ.poly.pts.map(([wx,wy])=>[CZ.ox+wx*z,CZ.oy+wy*z]);
    ctx.lineWidth=3;ctx.strokeStyle='#000';ctx.beginPath();P.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));if(CZ.poly.cur)ctx.lineTo(...CZ.poly.cur);ctx.stroke();
    ctx.lineWidth=1.5;ctx.strokeStyle='#fff';ctx.stroke();
    P.forEach((p,i)=>{ctx.fillStyle=i?'#fff':'#ffd400';ctx.strokeStyle='#000';ctx.lineWidth=2;ctx.beginPath();ctx.arc(p[0],p[1],i?4:6,0,7);ctx.fill();ctx.stroke()})}
}
// hover: light round dots on a dark under-line, so it reads differently from the solid colour of a picked zone
// and from the dashed black/white line of a pixel selection
function czHoverOutline(ctx,e,sx,sy,z){
  if(!e.length)return;ctx.save();ctx.beginPath();
  for(let i=0;i<e.length;i+=4){ctx.moveTo(sx+e[i]*z,sy+e[i+1]*z);ctx.lineTo(sx+e[i+2]*z,sy+e[i+3]*z)}
  const w=z>=8?3:2;ctx.lineCap='round';ctx.setLineDash([]);ctx.lineWidth=w+2;ctx.strokeStyle='rgba(0,0,0,.75)';ctx.stroke();
  ctx.lineWidth=w;ctx.strokeStyle='#eaf6ff';ctx.setLineDash([.1,w*2.2]);ctx.stroke();ctx.restore()}
// marching-ants style outline of a pixel mask: black + white dashed edges, light fill inside
function czOutline(ctx,m,fr,sx,sy,z){
  ctx.fillStyle='rgba(255,255,255,.22)';ctx.beginPath();const w=fr.w,h=fr.h;
  for(let i=0;i<m.length;i++)if(m[i])ctx.rect(sx+(i%w)*z,sy+((i/w)|0)*z,z,z);ctx.fill();
  ctx.beginPath();
  for(let i=0;i<m.length;i++){if(!m[i])continue;const x=i%w,y=(i/w)|0,X=sx+x*z,Y=sy+y*z;
    if(y===0||!m[i-w]){ctx.moveTo(X,Y);ctx.lineTo(X+z,Y)}if(y===h-1||!m[i+w]){ctx.moveTo(X,Y+z);ctx.lineTo(X+z,Y+z)}
    if(x===0||!m[i-1]){ctx.moveTo(X,Y);ctx.lineTo(X,Y+z)}if(x===w-1||!m[i+1]){ctx.moveTo(X+z,Y);ctx.lineTo(X+z,Y+z)}}
  ctx.lineWidth=z>=4?3:2;ctx.strokeStyle='#000';ctx.setLineDash([]);ctx.stroke();
  ctx.lineWidth=z>=4?1.5:1;ctx.strokeStyle='#fff';ctx.setLineDash([4,3]);ctx.stroke();ctx.setLineDash([])}

/* ---------- selection ---------- */
// Every tool works inside the picked zone(s) only: a pixel of any other zone can never be selected, painted or erased.
function czPixOK(v){return v!==S.tr&&v!=null&&CZ.hl.includes(v)}
function czNeedZone(){if(CZ.hl.length)return false;czHint('Pick a colour zone first (Zone tool or the list). The tools only work inside the picked zone(s).');return true}
function czPruneSel(){for(const[f,m]of [...CZ.sel]){const px=S.frames[f].px;for(let i=0;i<m.length;i++)if(m[i]&&!CZ.hl.includes(px[i]))m[i]=0;if(!m.some(x=>x))CZ.sel.delete(f)}}
function czApplySel(hits,mode){
  if(mode==='replace')CZ.sel.clear();
  for(const[f,idx]of hits){let m=CZ.sel.get(f);if(!m){if(mode==='sub')continue;m=new Uint8Array(S.frames[f].px.length);CZ.sel.set(f,m)}
    for(const i of idx)m[i]=mode==='sub'?0:1;if(!m.some(x=>x))CZ.sel.delete(f)}
  czInfo();czDraw()}
function czRegion(x0,y0,x1,y1,test){const hits=new Map();if(czNeedZone())return hits;const{cw,ch}=CZ.box;
  const c0=Math.max(0,Math.floor(x0/cw)),c1=Math.min(CZ.cols-1,Math.floor(x1/cw)),r0=Math.max(0,Math.floor(y0/ch)),r1=Math.floor(y1/ch);
  for(let r=r0;r<=r1;r++)for(let c=c0;c<=c1;c++){const k=r*CZ.cols+c;if(k>=CZ.frames.length)continue;const f=CZ.frames[k],fr=S.frames[f];const[sx,sy]=czSpriteXY(k,f);
    const a=[];for(let y=Math.max(0,Math.floor(y0-sy-1));y<=Math.min(fr.h-1,Math.ceil(y1-sy));y++)for(let x=Math.max(0,Math.floor(x0-sx-1));x<=Math.min(fr.w-1,Math.ceil(x1-sx));x++){
      const cx=sx+x+.5,cy=sy+y+.5;if(cx<x0||cx>x1||cy<y0||cy>y1)continue;const i=y*fr.w+x;if(!czPixOK(fr.px[i]))continue;if(test&&!test(cx,cy))continue;a.push(i)}
    if(a.length)hits.set(f,a)}
  return hits}
function czInPoly(P,x,y){let ins=false;for(let i=0,j=P.length-1;i<P.length;j=i++){const[xi,yi]=P[i],[xj,yj]=P[j];if((yi>y)!==(yj>y)&&x<(xj-xi)*(y-yi)/(yj-yi)+xi)ins=!ins}return ins}
function czClosePoly(){const p=CZ.poly;CZ.poly=null;if(!p||p.pts.length<3){czDraw();return}
  const xs=p.pts.map(q=>q[0]),ys=p.pts.map(q=>q[1]);
  czApplySel(czRegion(Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys),(x,y)=>czInPoly(p.pts,x,y)),p.mode)}
function czMagic(h,mode){const fr=S.frames[h.f];const v=fr.px[h.i];if(v===S.tr||czNeedZone())return czApplySel(new Map(),mode);
  if(!czPixOK(v)){czHint('That pixel is zone '+v+', which is not picked. Magic select only works inside the picked zone(s).');return czApplySel(new Map(),mode)}
  const seen=new Uint8Array(fr.px.length),st=[h.i],a=[];
  while(st.length){const i=st.pop();if(seen[i]||fr.px[i]!==v)continue;seen[i]=1;a.push(i);const x=i%fr.w;
    if(x>0)st.push(i-1);if(x<fr.w-1)st.push(i+1);if(i>=fr.w)st.push(i-fr.w);if(i+fr.w<fr.px.length)st.push(i+fr.w)}
  czApplySel(new Map([[h.f,a]]),mode)}
function czSelCount(){let n=0;for(const m of CZ.sel.values())for(const x of m)n+=x;return n}
function czDeselect(){CZ.sel.clear();CZ.poly=null;czInfo();czDraw()}
function czApplyLabel(){
  if(!CZ.sub)return czHint('Pick a sub-name first (left panel), then Apply.');
  if(!CZ.sel.size)return czHint('Select pixels first (Rectangle, Polygon or Magic).');
  const zone=czParse(CZ.sub).zone;let n=0,skip=0;
  for(const[f,m]of CZ.sel){const fr=S.frames[f];const a=[];for(let i=0;i<m.length;i++)if(m[i]){if(fr.px[i]===zone&&czPixOK(fr.px[i]))a.push(i);else skip++}n+=czWrite(f,a,CZ.sub)}
  czEdited();czHint('Labelled '+n+' pixel(s) as "'+czLabName(CZ.sub)+'"'+(skip?' \u2022 '+skip+' selected pixel(s) are not zone '+zone+' and were left alone':''))}
function czClearLabels(){if(!CZ.sel.size)return czHint('Select pixels first.');let n=0;
  for(const[f,m]of CZ.sel){const px=S.frames[f].px;const a=[];for(let i=0;i<m.length;i++)if(m[i]&&czPixOK(px[i]))a.push(i);n+=czWrite(f,a,null)}
  czEdited();czHint('Removed labels from '+n+' pixel(s).')}
function czEdited(){czSyncStatus();afterEdit();CZ.ver++;czPanel();czDraw()}
function czRefresh(){if(!CZ.open)return;CZ.lab.clear();CZ.ver++;if(CZ.sub&&!czSubOf(CZ.sub))CZ.sub=null;czPanel();czDraw()}

/* ---------- pointer ---------- */
function czMXY(e){const b=$('#czcv').getBoundingClientRect();return[e.clientX-b.left,e.clientY-b.top]}
function czMode(e){return e.altKey?'sub':e.shiftKey?'add':CZ.mode}
function czPaintPix(h){
  if(!h||!h.ins)return;
  if(!czPixOK(h.v)){czNeedZone()||czHint('That pixel is zone '+h.v+', which is not picked. The '+(CZ.tool==='eraser'?'eraser':'pencil')+' only works inside the picked zone(s).');return}
  if(CZ.tool==='eraser'){if(czWrite(h.f,[h.i],null))CZ.drag.n++;return}
  const zone=czParse(CZ.sub).zone;if(h.v!==zone){czHint('That pixel is zone '+h.v+'; the label "'+czLabName(CZ.sub)+'" is for zone '+zone+'.');return}
  if(czWrite(h.f,[h.i],CZ.sub))CZ.drag.n++}
function czWire(){
  const cv=$('#czcv');
  cv.addEventListener('pointerdown',e=>{
    const[mx,my]=czMXY(e);const h=czHit(mx,my);cv.setPointerCapture(e.pointerId);
    if(e.button===1||e.button===0&&(CZ.tool==='hand'||CZ.space)){e.preventDefault();CZ.drag={kind:'pan',mx,my,ox:CZ.ox,oy:CZ.oy,moved:0,h};cv.style.cursor='grabbing';return}
    if(e.button!==0)return;
    if(h&&h.f!==CZ.actF){CZ.actF=h.f;czFramesUI();czPanel()}
    // Zone tool: a click picks the zone of the pixel, exactly like clicking its swatch. Other tools: Ctrl+click does.
    if(CZ.tool==='zone'||e.ctrlKey||e.metaKey){
      if(h&&h.ins)czPickZone(h.v,CZ.tool==='zone'?(e.ctrlKey||e.metaKey||e.shiftKey):e.shiftKey);
      return}
    const mode=czMode(e);
    if(CZ.tool==='pencil'||CZ.tool==='eraser'){
      if(CZ.tool==='pencil'&&!czSubOf(CZ.sub)){czHint('Pick a sub-name first (left panel). The pencil paints that label.');return}
      CZ.drag={kind:'paint',n:0,last:h&&h.i};czPaintPix(h);czDraw();return}
    if(CZ.tool==='rect'){CZ.drag={kind:'rect',x0:mx,y0:my,x1:mx,y1:my,mode};return}
    if(CZ.tool==='magic'){if(h&&h.ins)czMagic(h,mode);else czApplySel(new Map(),mode);czDraw();return}
    if(CZ.tool==='poly'){const w=[(mx-CZ.ox)/CZ.z,(my-CZ.oy)/CZ.z];
      if(!CZ.poly)CZ.poly={pts:[],mode};const P=CZ.poly.pts;
      if(P.length>=3){const[fx,fy]=P[0];if(Math.hypot(CZ.ox+fx*CZ.z-mx,CZ.oy+fy*CZ.z-my)<10||e.detail>=2){czClosePoly();return}}
      const L=P[P.length-1];if(!L||Math.hypot((L[0]-w[0])*CZ.z,(L[1]-w[1])*CZ.z)>2)P.push(w);czDraw()}
  });
  cv.addEventListener('pointermove',e=>{
    const[mx,my]=czMXY(e);const d=CZ.drag;
    if(d&&d.kind==='pan'){CZ.ox=d.ox+Math.round(mx-d.mx);CZ.oy=d.oy+Math.round(my-d.my);d.moved=1;czDraw();return}
    const h=czHit(mx,my);CZ.hover=h;czSetHover(h&&h.ins?h.v:null);
    if(d&&d.kind==='paint'&&h&&h.i!==d.last){d.last=h.i;czPaintPix(h);czDraw()}
    if(d&&d.kind==='rect'){d.x1=mx;d.y1=my;czDraw()}
    if(CZ.poly){CZ.poly.cur=[mx,my];czDraw()}
    czInfo();
  });
  const up=e=>{const d=CZ.drag;if(!d)return;CZ.drag=null;cv.style.cursor='';
    if(d.kind==='pan'&&!d.moved&&d.h&&d.h.f!==CZ.actF){CZ.actF=d.h.f;czFramesUI();czPanel();czDraw()}
    if(d.kind==='paint'){if(d.n){czEdited()}else czDraw()}
    if(d.kind==='rect'){const w=v=>v;const x0=(Math.min(d.x0,d.x1)-CZ.ox)/CZ.z,x1=(Math.max(d.x0,d.x1)-CZ.ox)/CZ.z,y0=(Math.min(d.y0,d.y1)-CZ.oy)/CZ.z,y1=(Math.max(d.y0,d.y1)-CZ.oy)/CZ.z;
      if(Math.abs(d.x1-d.x0)<3&&Math.abs(d.y1-d.y0)<3){czApplySel(new Map(),d.mode)}else czApplySel(czRegion(x0,y0,x1,y1),d.mode)}
    czInfo()};
  cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
  cv.addEventListener('dblclick',e=>{if(CZ.tool==='poly'&&CZ.poly)czClosePoly()});
  cv.addEventListener('wheel',czOnWheel,{passive:false});
  cv.addEventListener('auxclick',e=>{if(e.button===1)e.preventDefault()});
  // hover on the zone list by delegation: the rows are rebuilt on every pick, so per-row handlers would miss a leave
  const side=$('#czside');side.addEventListener('mouseover',e=>{const r=e.target.closest&&e.target.closest('#czzones .czrow');czSetHover(r?+r.dataset.i:null)});
  side.addEventListener('mouseleave',()=>czSetHover(null));
  cv.addEventListener('pointerleave',()=>{CZ.hover=null;czSetHover(null);czInfo()});
  new ResizeObserver(()=>czDraw()).observe(cv);
  $('#czbtn').onclick=()=>CZ.open?czClose():czOpen();
  $('#czprev').onclick=()=>czStepFrame(-1);$('#cznext').onclick=()=>czStepFrame(1);$('#czsolo').onclick=()=>czSetSolo(!CZ.solo);
  $('#czgoto').onkeydown=e=>{if(e.key==='Enter'){e.stopPropagation();czGoto(parseInt($('#czgoto').value,10));$('#czgoto').blur()}};
  $$('#czclass button').forEach(b=>b.onclick=()=>{if(CZ.actF==null)return;const keep=S.sel;S.sel=new Set([CZ.actF]);setClass(b.dataset.cls);S.sel=keep;pruneHiddenSel();czFramesUI()});
  $('#czzin').onclick=()=>czStep(1);$('#czzout').onclick=()=>czStep(-1);$('#czfit').onclick=czFit;$('#czzsel').onchange=e=>czZoomTo(+e.target.value);
  $('#czonlysel').onchange=()=>{czSetFrames();czPanel()};$('#czcols').onchange=()=>{czSetFrames();czFit()};
  $('#czdim').onchange=$('#czlabels').onchange=()=>{CZ.ver++;czDraw()};
  $('#czapply').onclick=czApplyLabel;$('#czclearlab').onclick=czClearLabels;$('#czdesel').onclick=czDeselect;
  $('#czdl').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([czText(S.cz)],{type:'application/json'}));a.download=GAMES[S.game].czones.split('/').pop();a.click()};
  addEventListener('keyup',e=>{if(e.key===' '&&CZ.space){CZ.space=false;$('#czcv').style.cursor=''}});
}
function czTools(){
  $('#cztools').innerHTML=CZ_TOOLS.map(([v,l,k,t])=>'<button data-tool="'+v+'" class="'+(CZ.tool===v?'on':'')+'" data-tip="'+esc(t)+' (key '+k+')">'+l+'</button>').join('');
  $('#czmodes').innerHTML=CZ_MODES.map(([v,l,t])=>'<button data-mode="'+v+'" class="'+(CZ.mode===v?'on':'')+'" data-tip="'+esc(t)+'">'+l+'</button>').join('');
  $$('#cztools button').forEach(b=>b.onclick=()=>{CZ.tool=b.dataset.tool;if(CZ.tool!=='poly')CZ.poly=null;czTools();czDraw()});
  $$('#czmodes button').forEach(b=>b.onclick=()=>{CZ.mode=b.dataset.mode;czTools()});
  $('#czcv').dataset.tool=CZ.tool;
}
// keyboard while the view is open. Returns nothing; the caller stops after this.
function czKeyDown(e){
  if(!e.key)return;
  if(!$('#modal').hidden){if(e.key==='Escape')$('#modal').hidden=true;return}
  const k=e.key;
  if((e.ctrlKey||e.metaKey)&&(k==='s'||k==='S')){e.preventDefault();save();return}
  if((e.ctrlKey||e.metaKey)&&(k==='d'||k==='D')){e.preventDefault();czDeselect();return}
  if((e.ctrlKey||e.metaKey)&&(k==='='||k==='+')){e.preventDefault();czStep(1);return}
  if((e.ctrlKey||e.metaKey)&&k==='-'){e.preventDefault();czStep(-1);return}
  if((e.ctrlKey||e.metaKey)&&k==='0'){e.preventDefault();czFit();return}
  if(e.ctrlKey||e.metaKey)return;
  if(k==='Alt'){e.preventDefault();return}
  if(e.target.tagName==='SELECT'&&k.startsWith('Arrow'))return;
  if(k==='ArrowLeft'||k==='ArrowRight'||k==='PageUp'||k==='PageDown'){e.preventDefault();czStepFrame(k==='ArrowLeft'||k==='PageUp'?-1:1);return}
  if(k===' '){e.preventDefault();if(!CZ.space){CZ.space=true;$('#czcv').style.cursor='grab'}return}
  if(k==='Escape'){if(CZ.poly){CZ.poly=null;czDraw()}else if(CZ.sel.size)czDeselect();else czClose();return}
  if(k==='Enter'){if(CZ.poly)czClosePoly();return}
  if(k==='Backspace'&&CZ.poly){CZ.poly.pts.pop();if(!CZ.poly.pts.length)CZ.poly=null;czDraw();return}
  if(k==='+'||k==='='){CZ.mode='add';czTools();return}
  if(k==='-'||k==='_'){CZ.mode='sub';czTools();return}
  const t=CZ_TOOLS.find(x=>x[2].toLowerCase()===k.toLowerCase());if(t){CZ.tool=t[0];if(t[0]!=='poly')CZ.poly=null;czTools();czDraw()}
}

/* ---------- side panel ---------- */
function czLabPx(key){let n=0,s=0;for(const L of Object.values(S.cz.labels)){if(L[key]){s++;for(const r of L[key].runs)n+=r[1]}}return[n,s]}
function czZoneStatusHTML(i,z){
  const st=czStatus(i),req=!!z.request;
  return '<h3>Status of zone '+i+'</h3><div class="czstat"><span class="czchip st-'+st+'">'+czStatusName(st)+'</span>'+(req?'<span class="czchip st-req">auto-split requested</span>':'')+'</div>'+
   '<div class="czbtns"><button id="czreq" class="'+(req?'on':'')+'" data-ico="'+(req?'check':'target')+'" data-ico-lock data-tip="'+(req?'Requested. Click to cancel the request':'Mark this zone as ready: ask for its pixels to be split into its sub-names automatically (using class, direction, orientation and the labels you already approved). The result comes back as suggested labels for you to correct and approve.')+'">'+(req?'Auto-split requested':'Request auto-split')+'</button>'+
   '<button id="czapprzone" data-ico="check" data-ico-lock data-tip="Approve every suggested label of this zone in all sprites and mark the zone approved"'+(st==='suggested'||st==='labelled'?'':' disabled')+'>Approve zone</button></div>'+
   (req&&!z.subs.length?'<div class="czwarn2">Add at least one sub-name first: auto-split needs the sub-zones to split into.</div>':'')}
function czSummaryHTML(){
  const c={none:0,defined:0,suggested:0,labelled:0,approved:0};let req=0;
  for(const e of S.zones.entries){if(e.index===S.tr)continue;c[czStatus(e.index)]++;if((S.cz.zones[e.index]||{}).request)req++}
  return '<div class="czsum"><span class="czchip st-none">not started '+c.none+'</span><span class="czchip st-defined">sub-zones defined '+c.defined+'</span><span class="czchip st-suggested">suggested '+c.suggested+'</span><span class="czchip st-labelled">labelled '+c.labelled+'</span><span class="czchip st-approved">approved '+c.approved+'</span><span class="czchip st-req">auto-split requested '+req+'</span></div>'}
function czPanel(){
  if(!CZ.open)return;const P=$('#czside');const act=CZ.act;let h='';
  // active zone editor
  if(act==null){h+='<h3>Zone names</h3><p class="czdim">Click a zone below to highlight its pixels in every sprite (Ctrl/Shift+click to add more). Then name the zone and list what is inside it.</p>'}
  else{const z=czZone(act)||{name:'',subs:[]};
    h+='<h3>Zone '+act+' <span class="czsw" style="background:'+rgb(S.pal[act])+'"></span></h3><div class="czdim">'+esc(czFileName(act))+'</div>'+
      '<div class="czdim czscope">Names and sub-names are game-wide: they apply to every frame of '+esc(S.game)+', not just the sprites shown here.</div>'+
      '<label class="czfield">Zone name (optional) <input type="text" id="czzname" value="'+esc(z.name)+'" placeholder="e.g. jersey"></label>'+
      '<div class="czlbl">Sub-names: what is inside zone '+act+'. Pick one to label pixels with it.</div><div id="czsubs">'+
      z.subs.map((s,n)=>{const key=czKey(act,s.id);return '<div class="czsub'+(CZ.sub===key?' on':'')+'" data-key="'+key+'"><span class="czsw" style="background:'+rgb(CZ_LC[n%CZ_LC.length])+'"></span>'+
        '<input type="text" class="czsubname" value="'+esc(s.name)+'">'+(px=>'<span class="czn'+(px[0]?'':' czempty')+'" data-tip="'+(px[0]?px[0]+' pixel(s) in '+px[1]+' sprite(s)':'Empty: no pixels yet. That is fine, pixels can be assigned later.')+'">'+px[0]+' px</span>')(czLabPx(key))+'<button class="czdel" data-ico="trash" data-ico-lock data-tip="Delete this sub-name (and its pixel labels)"></button></div>'}).join('')+
      (z.subs.length?'':'<div class="czdim">None yet.</div>')+'</div>'+
      '<div class="czadd"><input type="text" id="cznewsub" placeholder="e.g. skate boot"><button id="czaddsub">Add</button></div>'+
      '<div class="czdim">A sub-name does not need any pixels: add it now (0 px) and assign pixels later, by hand or by auto-split.</div>'+
      '<div class="czdim czscope"><b>Left / right means the player\'s own body side</b>, not the screen side. A mirrored or flipped frame keeps its body-side meaning (the player\'s left arm stays \u201cleft\u201d even when it is drawn on the right).</div>'+
      czZoneStatusHTML(act,z)}
  // active sprite labels
  const f=CZ.actF;
  if(f!=null){const L=S.cz.labels[f]||{};const ks=Object.keys(L);
    h+='<h3>Sprite #'+f+' labels</h3>'+(ks.length?'<table class="czlab">'+ks.map(k=>{const p=czParse(k),e=L[k],n=e.runs.reduce((a,b)=>a+b[1],0),sug=e.state==='suggested';
      return '<tr data-key="'+k+'"><td><span class="czsw" style="background:'+rgb(czLabCol(k))+'"></span></td><td><b>'+p.zone+'</b> '+esc(czLabName(k))+'</td><td class="czn">'+n+'</td><td><span class="czst'+(sug?'':' ok')+'">'+(sug?'suggested':'approved')+'</span></td><td>'+(sug?'<button class="czappr">Approve</button>':'')+'</td></tr>'}).join('')+'</table>'+
      '<button id="czapprall"'+(ks.some(k=>L[k].state==='suggested')?'':' disabled')+'>Approve all in sprite</button>':'<div class="czdim">No labels in this sprite yet.</div>')}
  const nsug=CZ.frames.filter(f=>Object.values(S.cz.labels[f]||{}).some(e=>e.state==='suggested')).length;
  h+='<div class="czsugbar"><span>'+nsug+' sprite(s) with suggested labels</span> <button id="cznextsug"'+(nsug?'':' disabled')+'>Next</button></div>';
  // zone list
  const all=$('#czallz')?$('#czallz').checked:false;
  const zs=S.zones.entries.filter(e=>e.index!==S.tr&&(all||CZ.cnt[e.index])).sort((a,b)=>a.index-b.index);
  h+='<h3>Zone status</h3>'+czSummaryHTML();
  h+='<h3>Colour zones <button id="czhlclear" data-tip="Clear the highlight"'+(CZ.hl.length?'':' disabled')+'>Clear</button></h3>'+
    '<label class="czdim"><input type="checkbox" id="czallz"'+(all?' checked':'')+'> List zones not in these sprites too</label><div id="czzones">'+
    zs.map(e=>{const i=e.index,hi=CZ.hl.indexOf(i),z=S.cz.zones[i],nm=czZoneName(i);
      return '<div class="czrow'+(hi>=0?' on':'')+(i===act?' act':'')+'" data-i="'+i+'" data-tip="'+esc(i+': '+czFileName(i)+(z&&z.subs.length?'\nsub-names: '+z.subs.map(s=>s.name).join(', '):''))+'">'+
        '<span class="czsw" style="background:'+rgb(S.pal[i])+'"></span><span class="czhl" style="background:'+(hi>=0?rgb(CZ_HL[hi%CZ_HL.length]):'transparent')+'"></span>'+
        '<span class="czidx">'+i+'</span><span class="czname">'+(nm?'<b>'+esc(nm)+'</b>':'<i>'+esc(czFileName(i))+'</i>')+(z&&z.subs.length?' <span class="czchip sm st-'+czStatus(i)+'">'+(czStatus(i)==='defined'?z.subs.length+' sub':czStatusName(czStatus(i)))+'</span>':'')+(z&&z.request?' <span class="czchip sm st-req">auto-split</span>':'')+'</span><span class="czn">'+(CZ.cnt[i]||0)+'</span></div>'}).join('')+'</div>';
  P.innerHTML=h;
  // wiring
  const zn=$('#czzname');if(zn)zn.onchange=()=>{const z=czZone(act,true);z.name=zn.value.trim();czZoneKeep(act);czEdited()};
  const rq=$('#czreq');if(rq)rq.onclick=()=>{const z=czZone(act,true);if(z.request)delete z.request;else if(!z.subs.length){czHint('Add at least one sub-name to zone '+act+' first: auto-split needs sub-zones to split into.');czZoneKeep(act);return}else z.request={kind:'auto-split',at:new Date().toISOString()};czZoneKeep(act);czEdited()};
  const az=$('#czapprzone');if(az)az.onclick=()=>{const n=czApproveZone(act);czEdited();czHint('Approved zone '+act+': '+n+' suggested label(s) approved.')};
  const add=()=>{const inp=$('#cznewsub');const nm=inp.value.trim();if(!nm)return;const z=czZone(act,true);const id='s'+(z.next||1);z.next=(z.next||1)+1;z.subs.push({id,name:nm});CZ.sub=czKey(act,id);czEdited();setTimeout(()=>{const i=$('#cznewsub');if(i)i.focus()},0)};
  if($('#czaddsub')){$('#czaddsub').onclick=add;$('#cznewsub').onkeydown=e=>{if(e.key==='Enter')add()}}
  $$('#czsubs .czsub').forEach(r=>{const key=r.dataset.key;
    r.onclick=e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='BUTTON')return;CZ.sub=CZ.sub===key?null:key;czPanel();czInfo()};
    r.querySelector('.czsubname').onfocus=()=>{if(CZ.sub!==key){CZ.sub=key;$$('#czsubs .czsub').forEach(x=>x.classList.toggle('on',x.dataset.key===key));czInfo()}};
    r.querySelector('.czsubname').onchange=e=>{const o=czSubOf(key);const v=e.target.value.trim();if(!o||!v){e.target.value=o?o.s.name:'';return}o.s.name=v;czEdited()};
    r.querySelector('.czdel').onclick=()=>{const o=czSubOf(key);if(!o)return;let n=0;for(const L of Object.values(S.cz.labels))if(L[key])n++;
      if(n&&!confirm('Delete "'+o.s.name+'" and its labels in '+n+' sprite(s)?'))return;
      for(const[f,L]of Object.entries(S.cz.labels)){if(L[key]){const c={...L};delete c[key];if(Object.keys(c).length)S.cz.labels[f]=c;else delete S.cz.labels[f]}}
      const z=S.cz.zones[o.zone];z.subs.splice(o.n,1);czZoneKeep(o.zone);if(CZ.sub===key)CZ.sub=null;czEdited()}});
  $$('#czside .czlab tr').forEach(r=>{const b=r.querySelector('.czappr');if(b)b.onclick=()=>{const L=S.cz.labels[CZ.actF];L[r.dataset.key]={...L[r.dataset.key],state:'approved'};S.cz.labels[CZ.actF]={...L};czEdited()}});
  const aa=$('#czapprall');if(aa)aa.onclick=()=>{const L=S.cz.labels[CZ.actF];const c={};for(const[k,e]of Object.entries(L))c[k]={...e,state:'approved'};S.cz.labels[CZ.actF]=c;czEdited()};
  const ns=$('#cznextsug');if(ns)ns.onclick=()=>{const k0=CZ.actF!=null?CZ.kof.get(CZ.actF):-1;const n=CZ.frames.length;
    for(let d=1;d<=n;d++){const f=CZ.frames[(k0+d)%n];if(Object.values(S.cz.labels[f]||{}).some(e=>e.state==='suggested')){CZ.actF=f;czReveal(f);czPanel();return}}};
  $('#czallz').onchange=czPanel;
  $('#czhlclear').onclick=()=>{CZ.hl=[];CZ.ver++;czPanel();czDraw()};
  $$('#czzones .czrow').forEach(r=>{const i=+r.dataset.i;
    r.onclick=e=>czPickZone(i,e.ctrlKey||e.metaKey||e.shiftKey);
    if(i===CZ.hz)r.classList.add('hov')});
  czInfo();
}
function czHint(t){CZ.hint=t;czInfo();clearTimeout(CZ.hintT);CZ.hintT=setTimeout(()=>{CZ.hint='';czInfo()},5000)}
function czInfo(){
  if(!CZ.open)return;const h=CZ.hover;let s='';
  if(CZ.hint)s='<b class="czwarn">'+esc(CZ.hint)+'</b>';
  else if(h&&h.i>=0&&h.v!==S.tr){const lab=czGetLab(h.f,h.i);const st=lab&&S.cz.labels[h.f][lab].state;
    s='<b>#'+h.f+'</b>  x '+h.x+', y '+h.y+'  \u2022  zone <b>'+h.v+'</b> '+esc(czZoneName(h.v)||czFileName(h.v))+(lab?'  \u2022  label <b>'+esc(czLabName(lab))+'</b> ('+st+')':'')}
  else if(h)s='<b>#'+h.f+'</b>';
  else s='Scroll or two-finger drag to pan (including sideways). Pinch or Ctrl+wheel zooms around the cursor. Space / middle-drag / Hand also pan. Shift = add, Alt = subtract.';
  const n=czSelCount();const cur=czSubOf(CZ.sub);
  $('#czinfo').innerHTML='<span class="czleft">'+s+'</span><span class="czright">'+(n?'Selected <b>'+n+'</b> px in '+CZ.sel.size+' sprite(s)  \u2022  ':'')+'Label: '+(cur?'<b>'+cur.zone+' \u00B7 '+esc(cur.s.name)+'</b>':'<i>none</i>')+'</span>';
  $('#czapply').textContent=cur?'Apply \u2192 '+(cur.s.name.length>16?cur.s.name.slice(0,15)+'\u2026':cur.s.name):'Apply';
}
function czHelp(){modal('<h2>Colour Zones</h2><ul>'+
 '<li><b>Header stays live</b>: Game, Show (players / goalies / excluded), Layer, Filter and Colours (palette, team, home / away) still work here and the view updates at once. Undo, Redo and Save are the header\'s.</li>'+
 '<li><b>Frames</b>: <b>Prev</b> / <b>Next</b> (or <kbd>\u2190</kbd> / <kbd>\u2192</kbd>) change the active sprite; type a number in the box and press Enter to jump to a frame. <b>All sprites</b> / <b>Active only</b> shows the whole list or just the active sprite. <i>Selected only</i> limits the list to the frames selected in the sheet. <b>Class of active sprite</b> sets Player / Goalie / Excluded (undoable). Each sprite sits on its own origin (0,0), not the puck hotspot.</li>'+
 '<li><b>Zoom</b> 1x to 48x around the cursor with a pinch or <kbd>Ctrl</kbd>+wheel (small trackpad pinches step smoothly through crisp integer zoom), the \u2212 / + buttons, or <kbd>Ctrl</kbd>+<kbd>=</kbd> / <kbd>Ctrl</kbd>+<kbd>-</kbd>. <b>Fit</b> (<kbd>Ctrl</kbd>+<kbd>0</kbd>) fits the columns to the width. A pixel grid appears from 12x. <b>Pan</b>: scroll or two-finger drag (including sideways), the Hand tool (<kbd>H</kbd>), hold <kbd>Space</kbd>, or drag with the middle button.</li>'+
 '<li><b>Hover</b> a zone, on a sprite pixel or on its row in the list, and a light dotted outline is drawn around that zone\'s pixels in every visible sprite. A zone you have picked is filled with a solid colour instead.</li>'+
 '<li><b>Pick a zone</b>: click its swatch in the list, or click a pixel of it with the <b>Zone</b> tool (<kbd>Z</kbd>, the default). Both do exactly the same thing. <kbd>Ctrl</kbd> or <kbd>Shift</kbd>+click adds or removes a zone. With any other tool, <kbd>Ctrl</kbd>+click on a pixel picks its zone (<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+click adds). Picked zones turn yellow, cyan, pink, white, orange, blue and everything else is dimmed. No red or green is used.</li>'+
 '<li><b>Game-wide names</b>: zone names, sub-names, requests and status belong to the palette index of the whole game, so they apply to every frame of the set, not only the sprites on screen. Pixel labels are per sprite.</li>'+
 '<li><b>Left / right = the player\'s own body side</b>, not the side of the screen. Mirrored or flipped frames keep the body-side meaning: name sub-zones \u201cleft yoke\u201d / \u201cright yoke\u201d for the player\'s left / right, whichever way the frame is drawn.</li>'+
 '<li><b>Name it</b>: the picked zone opens at the top of the panel. Give it an optional name and add sub-names for what is inside it (e.g. 43: skate boot, helmet stripe). Rename in place; the bin deletes.</li>'+
 '<li><b>Label pixels</b>: pick a sub-name, then use the <b>Pencil</b> (<kbd>B</kbd>) or select pixels and press <b>Apply</b>. Every tool works <b>only inside the picked zone(s)</b>: pixels of other zones can never be selected or painted, so a zone is only ever split into its own sub-names. A sub-name can exist with 0 px and get its pixels later. Only pixels of that sub-name\'s zone take the label; a pixel has at most one label. <b>Eraser</b> (<kbd>E</kbd>) removes labels.</li>'+
 '<li><b>Select</b>: <b>Rectangle</b> (<kbd>M</kbd>), <b>Polygon</b> (<kbd>L</kbd>; click points, click the first point / double-click / <kbd>Enter</kbd> to close, <kbd>Backspace</kbd> removes a point), <b>Magic</b> (<kbd>W</kbd>; the connected pixels of the same zone). Mode Replace / Add (<kbd>Shift</kbd> or <kbd>+</kbd>) / Subtract (<kbd>Alt</kbd> or <kbd>-</kbd>). <kbd>Ctrl</kbd>+<kbd>D</kbd> or <kbd>Esc</kbd> deselects.</li>'+
 '<li><b>Zone status and auto-split</b>: each zone is <i>not started</i> (no sub-names), <i>sub-zones defined</i>, <i>suggested</i> (has suggested labels), <i>labelled</i> or <i>approved</i> (<b>Approve zone</b> approves all its suggested labels). <b>Request auto-split</b> marks a zone as ready: the suggestions will be made from the sub-names, class, direction, orientation and the labels you approved, then you correct and approve them zone by zone. The summary above the zone list counts zones per status.</li>'+
 '<li><b>Suggested vs approved</b>: labels you make are approved. Labels from a future auto-suggest step show darker with a black dot; approve them one by one or with <b>Approve all in sprite</b>, or fix them with the tools (an edited label becomes approved). <b>Next</b> jumps to the next sprite with suggestions.</li>'+
 '<li><b>Save</b> writes <code>data/'+esc((GAMES[S.game].czones||'').split('/').pop())+'</code>; the tag file is only rewritten if a tag changed.</li></ul>')}
czWire();
