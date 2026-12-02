/* Colour Zones view (Genesis first). Name what is inside each palette zone (index), and label pixels
   per sprite with those sub-names. Data lives in data/<game>.zones.json, never in the tag file.
   Frame pixels are never changed: this only reads S.frames and draws on a canvas. Sprites are placed
   on their own origin (0,0) from data/origins_*.json, the same convention as the preview. */
'use strict';
// Overlay colours: no red and no green (colour-blind safe), high contrast on the dimmed grey sprites.
const CZ_HL=[[255,212,0],[0,229,255],[255,110,199],[255,255,255],[230,159,0],[77,157,255]];  // highlighted zones
const CZ_LC=[[86,180,233],[255,255,255],[230,159,0],[176,124,255],[255,110,199],[40,110,255],[0,229,255],[255,212,0]]; // sub-name labels (sky blue first: unlike the yellow first highlight)
const CZ_ZL=[1,2,3,4,5,6,8,10,12,16,20,24,32,40,48];
const CZ_TOOLS=[['hand','Hand','H','Pan the view (or hold Space, or drag with the middle button)'],
  ['pencil','Pencil','B','Paint single pixels with the current sub-name label (only pixels of that label\'s zone change)'],
  ['eraser','Eraser','E','Remove the label from single pixels'],
  ['rect','Rectangle','M','Drag a rectangle to select pixels (across several sprites too)'],
  ['poly','Polygon','L','Click points, then click the first point, double-click or press Enter to close. Esc cancels'],
  ['magic','Magic','W','Select the connected pixels of the same zone (4-neighbour) in one sprite']];
const CZ_MODES=[['replace','Replace','New selection replaces the old one'],['add','Add +','Add to the selection (hold Shift, or key +)'],['sub','Subtract \u2212','Remove from the selection (hold Alt, or key -)']];
const CZ={open:false,frames:[],kof:new Map(),cols:8,z:6,ox:8,oy:8,hl:[],act:null,sub:null,tool:'magic',mode:'replace',
  sel:new Map(),poly:null,drag:null,hover:null,actF:null,cache:new Map(),ver:0,lab:new Map(),need:false,space:false,cnt:{},box:{L:0,T:0,cw:8,ch:8},hint:''};

/* ---------- data ---------- */
function czGameOK(g){return !!(GAMES[g]&&GAMES[g].czones)}
function czEmpty(game,base){const g=GAMES[game];return{format:'nhl-sprite-colour-zones',version:1,game,frame_base:base??1,
  palette_zones:'../zones/'+g.zones.split('/').pop(),frames_file:'../'+g.frames,
  about:'Colour Zones data for the Sprite Tagger. zones: per palette index, an optional name and a list of sub-names (what is inside that zone). labels: per frame, per "<index>/<sub id>", the pixels (runs over the row-major frame bitmap) given that sub-name, with state suggested or approved. Frame pixels are never changed.',
  zones:{},labels:{}}}
function czText(o){return JSON.stringify(o,(k,v)=>k==='runs'?'\u0000'+JSON.stringify(v):v,1).replace(/"\\u0000([^"]*)"/g,'$1')+'\n'}
function czReset(){CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel=new Map();CZ.poly=null;CZ.actF=null;CZ.lab.clear();CZ.cache.clear();CZ.ver++}
function czZone(i,make){let z=S.cz.zones[i];if(!z&&make)z=S.cz.zones[i]={name:'',subs:[],next:1};return z}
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
  CZ.open=true;$('#czview').hidden=false;tip.style.display='none';
  $('#czonlysel').checked=S.sel.size>1;czSetFrames();czFit();czPanel();czTools();updHistBtns();
}
function czClose(){CZ.open=false;CZ.poly=null;$('#czview').hidden=true;render();updateSide()}
function czSetFrames(){
  const useSel=$('#czonlysel').checked&&S.sel.size;
  let fs=S.order.slice();if(useSel){fs=fs.filter(f=>S.sel.has(f));if(!fs.length)fs=[...S.sel].sort((a,b)=>a-b)}
  CZ.frames=fs;CZ.kof=new Map(fs.map((f,k)=>[f,k]));
  let L=0,R=1,T=0,B=1;
  for(const f of fs){const fr=S.frames[f];const[ox,oy]=originOf(f,fr);L=Math.max(L,ox);T=Math.max(T,oy);R=Math.max(R,fr.w-ox);B=Math.max(B,fr.h-oy)}
  CZ.box={L,T,cw:L+R+4,ch:T+B+4};
  CZ.cols=Math.max(1,Math.min(60,+$('#czcols').value||8));
  const c={};for(const f of fs)for(const v of S.frames[f].px)if(v!==S.tr)c[v]=(c[v]||0)+1;CZ.cnt=c;
  for(const f of [...CZ.sel.keys()])if(!CZ.kof.has(f))CZ.sel.delete(f);
  if(CZ.actF!=null&&!CZ.kof.has(CZ.actF))CZ.actF=null;
  $('#cztitle').textContent='Colour Zones \u2022 '+S.game+' \u2022 '+fs.length+' sprite'+(fs.length===1?'':'s');
  czDraw();
}
function czStageWH(){const cv=$('#czcv');return[cv.clientWidth||800,cv.clientHeight||600]}
function czFit(){
  const[W]=czStageWH();const need=CZ.cols*CZ.box.cw;let z=1;
  for(const v of CZ_ZL)if(v*need<=W-16)z=v;
  CZ.z=z;CZ.ox=8;CZ.oy=8;czZoomUI();czDraw()}
function czZoomUI(){const s=$('#czzsel');if(!s.options.length)s.innerHTML=CZ_ZL.map(v=>'<option value="'+v+'">'+v+'x</option>').join('');s.value=String(CZ.z)}
function czZoomTo(z2,mx,my){
  z2=Math.max(1,Math.min(48,z2));const[W,H]=czStageWH();if(mx==null){mx=W/2;my=H/2}
  const wx=(mx-CZ.ox)/CZ.z,wy=(my-CZ.oy)/CZ.z;CZ.z=z2;CZ.ox=Math.round(mx-wx*z2);CZ.oy=Math.round(my-wy*z2);czZoomUI();czDraw()}
function czStep(d,mx,my){let i=CZ_ZL.indexOf(CZ.z);if(i<0)i=CZ_ZL.findIndex(v=>v>CZ.z)-(d>0?1:0);
  i=Math.max(0,Math.min(CZ_ZL.length-1,i+d));czZoomTo(CZ_ZL[i],mx,my)}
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
function czPixOK(v){return v!==S.tr&&v!=null&&(!$('#czonlyz').checked||!CZ.hl.length||CZ.hl.includes(v))}
function czApplySel(hits,mode){
  if(mode==='replace')CZ.sel.clear();
  for(const[f,idx]of hits){let m=CZ.sel.get(f);if(!m){if(mode==='sub')continue;m=new Uint8Array(S.frames[f].px.length);CZ.sel.set(f,m)}
    for(const i of idx)m[i]=mode==='sub'?0:1;if(!m.some(x=>x))CZ.sel.delete(f)}
  czInfo();czDraw()}
function czRegion(x0,y0,x1,y1,test){const hits=new Map();const{cw,ch}=CZ.box;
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
function czMagic(h,mode){const fr=S.frames[h.f];const v=fr.px[h.i];if(v===S.tr)return czApplySel(new Map(),mode);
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
  for(const[f,m]of CZ.sel){const fr=S.frames[f];const a=[];for(let i=0;i<m.length;i++)if(m[i]){if(fr.px[i]===zone)a.push(i);else skip++}n+=czWrite(f,a,CZ.sub)}
  czEdited();czHint('Labelled '+n+' pixel(s) as "'+czLabName(CZ.sub)+'"'+(skip?' \u2022 '+skip+' selected pixel(s) are not zone '+zone+' and were left alone':''))}
function czClearLabels(){if(!CZ.sel.size)return czHint('Select pixels first.');let n=0;
  for(const[f,m]of CZ.sel){const a=[];for(let i=0;i<m.length;i++)if(m[i])a.push(i);n+=czWrite(f,a,null)}
  czEdited();czHint('Removed labels from '+n+' pixel(s).')}
function czEdited(){afterEdit();CZ.ver++;czPanel();czDraw()}
function czRefresh(){if(!CZ.open)return;CZ.lab.clear();CZ.ver++;if(CZ.sub&&!czSubOf(CZ.sub))CZ.sub=null;czPanel();czDraw()}

/* ---------- pointer ---------- */
function czMXY(e){const b=$('#czcv').getBoundingClientRect();return[e.clientX-b.left,e.clientY-b.top]}
function czMode(e){return e.altKey?'sub':e.shiftKey?'add':CZ.mode}
function czPaintPix(h){
  if(!h||!h.ins)return;
  if(CZ.tool==='eraser'){if(czWrite(h.f,[h.i],null))CZ.drag.n++;return}
  const zone=czParse(CZ.sub).zone;if(h.v!==zone){czHint('That pixel is zone '+h.v+'; the label "'+czLabName(CZ.sub)+'" is for zone '+zone+'.');return}
  if(czWrite(h.f,[h.i],CZ.sub))CZ.drag.n++}
function czWire(){
  const cv=$('#czcv');
  cv.addEventListener('pointerdown',e=>{
    const[mx,my]=czMXY(e);const h=czHit(mx,my);cv.setPointerCapture(e.pointerId);
    if(e.button===1||e.button===0&&(CZ.tool==='hand'||CZ.space)){e.preventDefault();CZ.drag={kind:'pan',mx,my,ox:CZ.ox,oy:CZ.oy,moved:0,h};cv.style.cursor='grabbing';return}
    if(e.button!==0)return;
    if(h&&h.f!==CZ.actF){CZ.actF=h.f;czPanel()}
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
    const h=czHit(mx,my);CZ.hover=h;
    if(d&&d.kind==='paint'&&h&&h.i!==d.last){d.last=h.i;czPaintPix(h);czDraw()}
    if(d&&d.kind==='rect'){d.x1=mx;d.y1=my;czDraw()}
    if(CZ.poly){CZ.poly.cur=[mx,my];czDraw()}
    czInfo();
  });
  const up=e=>{const d=CZ.drag;if(!d)return;CZ.drag=null;cv.style.cursor='';
    if(d.kind==='pan'&&!d.moved&&d.h&&d.h.f!==CZ.actF){CZ.actF=d.h.f;czPanel();czDraw()}
    if(d.kind==='paint'){if(d.n){czEdited()}else czDraw()}
    if(d.kind==='rect'){const w=v=>v;const x0=(Math.min(d.x0,d.x1)-CZ.ox)/CZ.z,x1=(Math.max(d.x0,d.x1)-CZ.ox)/CZ.z,y0=(Math.min(d.y0,d.y1)-CZ.oy)/CZ.z,y1=(Math.max(d.y0,d.y1)-CZ.oy)/CZ.z;
      if(Math.abs(d.x1-d.x0)<3&&Math.abs(d.y1-d.y0)<3){czApplySel(new Map(),d.mode)}else czApplySel(czRegion(x0,y0,x1,y1),d.mode)}
    czInfo()};
  cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
  cv.addEventListener('dblclick',e=>{if(CZ.tool==='poly'&&CZ.poly)czClosePoly()});
  cv.addEventListener('wheel',e=>{e.preventDefault();const[mx,my]=czMXY(e);czStep(e.deltaY<0?1:-1,mx,my)},{passive:false});
  cv.addEventListener('auxclick',e=>{if(e.button===1)e.preventDefault()});
  cv.addEventListener('pointerleave',()=>{CZ.hover=null;czInfo()});
  new ResizeObserver(()=>czDraw()).observe(cv);
  $('#czbtn').onclick=czOpen;$('#czclose').onclick=czClose;
  $('#czzin').onclick=()=>czStep(1);$('#czzout').onclick=()=>czStep(-1);$('#czfit').onclick=czFit;$('#czzsel').onchange=e=>czZoomTo(+e.target.value);
  $('#czonlysel').onchange=()=>{czSetFrames();czPanel()};$('#czcols').onchange=()=>{czSetFrames();czFit()};
  $('#czdim').onchange=$('#czlabels').onchange=()=>{CZ.ver++;czDraw()};$('#czonlyz').onchange=()=>czInfo();
  $('#czapply').onclick=czApplyLabel;$('#czclearlab').onclick=czClearLabels;$('#czdesel').onclick=czDeselect;
  $('#czundo').onclick=undo;$('#czredo').onclick=redo;$('#czsave').onclick=save;
  $('#czdl').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([czText(S.cz)],{type:'application/json'}));a.download=GAMES[S.game].czones.split('/').pop();a.click()};
  $('#czhelp').onclick=czHelp;
  addEventListener('keyup',e=>{if(e.key===' '&&CZ.space){CZ.space=false;$('#czcv').style.cursor=''}});
}
function czTools(){
  $('#cztools').innerHTML='<b>Tool</b> '+CZ_TOOLS.map(([v,l,k,t])=>'<button data-tool="'+v+'" class="'+(CZ.tool===v?'on':'')+'" data-tip="'+esc(t)+' (key '+k+')">'+l+'</button>').join('');
  $('#czmodes').innerHTML='<b>Select</b> '+CZ_MODES.map(([v,l,t])=>'<button data-mode="'+v+'" class="'+(CZ.mode===v?'on':'')+'" data-tip="'+esc(t)+'">'+l+'</button>').join('');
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
  if(k===' '){e.preventDefault();if(!CZ.space){CZ.space=true;$('#czcv').style.cursor='grab'}return}
  if(k==='Escape'){if(CZ.poly){CZ.poly=null;czDraw()}else if(CZ.sel.size)czDeselect();else czClose();return}
  if(k==='Enter'){if(CZ.poly)czClosePoly();return}
  if(k==='Backspace'&&CZ.poly){CZ.poly.pts.pop();if(!CZ.poly.pts.length)CZ.poly=null;czDraw();return}
  if(k==='+'||k==='='){CZ.mode='add';czTools();return}
  if(k==='-'||k==='_'){CZ.mode='sub';czTools();return}
  const t=CZ_TOOLS.find(x=>x[2].toLowerCase()===k.toLowerCase());if(t){CZ.tool=t[0];if(t[0]!=='poly')CZ.poly=null;czTools();czDraw()}
}

/* ---------- side panel ---------- */
function czLabPx(key){let n=0;for(const f of CZ.frames){const L=S.cz.labels[f];if(L&&L[key])for(const r of L[key].runs)n+=r[1]}return n}
function czPanel(){
  if(!CZ.open)return;const P=$('#czside');const act=CZ.act;let h='';
  // active zone editor
  if(act==null){h+='<h3>Zone names</h3><p class="czdim">Click a zone below to highlight its pixels in every sprite (Ctrl/Shift+click to add more). Then name the zone and list what is inside it.</p>'}
  else{const z=czZone(act)||{name:'',subs:[]};
    h+='<h3>Zone '+act+' <span class="czsw" style="background:'+rgb(S.pal[act])+'"></span></h3><div class="czdim">'+esc(czFileName(act))+'</div>'+
      '<label class="czfield">Zone name (optional) <input type="text" id="czzname" value="'+esc(z.name)+'" placeholder="e.g. jersey"></label>'+
      '<div class="czlbl">Sub-names: what is inside zone '+act+'. Pick one to label pixels with it.</div><div id="czsubs">'+
      z.subs.map((s,n)=>{const key=czKey(act,s.id);return '<div class="czsub'+(CZ.sub===key?' on':'')+'" data-key="'+key+'"><span class="czsw" style="background:'+rgb(CZ_LC[n%CZ_LC.length])+'"></span>'+
        '<input type="text" class="czsubname" value="'+esc(s.name)+'"><span class="czn">'+czLabPx(key)+' px</span><button class="czdel" data-tip="Delete this sub-name (and its pixel labels)">\u2715</button></div>'}).join('')+
      (z.subs.length?'':'<div class="czdim">None yet.</div>')+'</div>'+
      '<div class="czadd"><input type="text" id="cznewsub" placeholder="e.g. skate boot"><button id="czaddsub">+ Add</button></div>'}
  // active sprite labels
  const f=CZ.actF;
  if(f!=null){const L=S.cz.labels[f]||{};const ks=Object.keys(L);
    h+='<h3>Sprite #'+f+' labels</h3>'+(ks.length?'<table class="czlab">'+ks.map(k=>{const p=czParse(k),e=L[k],n=e.runs.reduce((a,b)=>a+b[1],0),sug=e.state==='suggested';
      return '<tr data-key="'+k+'"><td><span class="czsw" style="background:'+rgb(czLabCol(k))+'"></span></td><td><b>'+p.zone+'</b> '+esc(czLabName(k))+'</td><td class="czn">'+n+'</td><td><span class="czst'+(sug?'':' ok')+'">'+(sug?'suggested':'approved \u2714')+'</span></td><td>'+(sug?'<button class="czappr">Approve</button>':'')+'</td></tr>'}).join('')+'</table>'+
      '<button id="czapprall"'+(ks.some(k=>L[k].state==='suggested')?'':' disabled')+'>\u2714 Approve all in sprite</button>':'<div class="czdim">No labels in this sprite yet.</div>')}
  const nsug=CZ.frames.filter(f=>Object.values(S.cz.labels[f]||{}).some(e=>e.state==='suggested')).length;
  h+='<div class="czsugbar"><span>'+nsug+' sprite(s) with suggested labels</span> <button id="cznextsug"'+(nsug?'':' disabled')+'>Next \u25B6</button></div>';
  // zone list
  const all=$('#czallz')?$('#czallz').checked:false;
  const zs=S.zones.entries.filter(e=>e.index!==S.tr&&(all||CZ.cnt[e.index])).sort((a,b)=>a.index-b.index);
  h+='<h3>Colour zones <button id="czhlclear" data-tip="Clear the highlight"'+(CZ.hl.length?'':' disabled')+'>Clear</button></h3>'+
    '<label class="czdim"><input type="checkbox" id="czallz"'+(all?' checked':'')+'> List zones not in these sprites too</label><div id="czzones">'+
    zs.map(e=>{const i=e.index,hi=CZ.hl.indexOf(i),z=S.cz.zones[i],nm=czZoneName(i);
      return '<div class="czrow'+(hi>=0?' on':'')+(i===act?' act':'')+'" data-i="'+i+'" data-tip="'+esc(i+': '+czFileName(i)+(z&&z.subs.length?'\nsub-names: '+z.subs.map(s=>s.name).join(', '):''))+'">'+
        '<span class="czsw" style="background:'+rgb(S.pal[i])+'"></span><span class="czhl" style="background:'+(hi>=0?rgb(CZ_HL[hi%CZ_HL.length]):'transparent')+'"></span>'+
        '<span class="czidx">'+i+'</span><span class="czname">'+(nm?'<b>'+esc(nm)+'</b>':'<i>'+esc(czFileName(i))+'</i>')+(z&&z.subs.length?' <span class="czcnt">'+z.subs.length+' sub</span>':'')+'</span><span class="czn">'+(CZ.cnt[i]||0)+'</span></div>'}).join('')+'</div>';
  P.innerHTML=h;
  // wiring
  const zn=$('#czzname');if(zn)zn.onchange=()=>{const z=czZone(act,true);z.name=zn.value.trim();if(!z.name&&!z.subs.length)delete S.cz.zones[act];czEdited()};
  const add=()=>{const inp=$('#cznewsub');const nm=inp.value.trim();if(!nm)return;const z=czZone(act,true);const id='s'+(z.next||1);z.next=(z.next||1)+1;z.subs.push({id,name:nm});CZ.sub=czKey(act,id);czEdited();setTimeout(()=>{const i=$('#cznewsub');if(i)i.focus()},0)};
  if($('#czaddsub')){$('#czaddsub').onclick=add;$('#cznewsub').onkeydown=e=>{if(e.key==='Enter')add()}}
  $$('#czsubs .czsub').forEach(r=>{const key=r.dataset.key;
    r.onclick=e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='BUTTON')return;CZ.sub=CZ.sub===key?null:key;czPanel();czInfo()};
    r.querySelector('.czsubname').onfocus=()=>{if(CZ.sub!==key){CZ.sub=key;$$('#czsubs .czsub').forEach(x=>x.classList.toggle('on',x.dataset.key===key));czInfo()}};
    r.querySelector('.czsubname').onchange=e=>{const o=czSubOf(key);const v=e.target.value.trim();if(!o||!v){e.target.value=o?o.s.name:'';return}o.s.name=v;czEdited()};
    r.querySelector('.czdel').onclick=()=>{const o=czSubOf(key);if(!o)return;let n=0;for(const L of Object.values(S.cz.labels))if(L[key])n++;
      if(n&&!confirm('Delete "'+o.s.name+'" and its labels in '+n+' sprite(s)?'))return;
      for(const[f,L]of Object.entries(S.cz.labels)){if(L[key]){const c={...L};delete c[key];if(Object.keys(c).length)S.cz.labels[f]=c;else delete S.cz.labels[f]}}
      const z=S.cz.zones[o.zone];z.subs.splice(o.n,1);if(!z.name&&!z.subs.length)delete S.cz.zones[o.zone];if(CZ.sub===key)CZ.sub=null;czEdited()}});
  $$('#czside .czlab tr').forEach(r=>{const b=r.querySelector('.czappr');if(b)b.onclick=()=>{const L=S.cz.labels[CZ.actF];L[r.dataset.key]={...L[r.dataset.key],state:'approved'};S.cz.labels[CZ.actF]={...L};czEdited()}});
  const aa=$('#czapprall');if(aa)aa.onclick=()=>{const L=S.cz.labels[CZ.actF];const c={};for(const[k,e]of Object.entries(L))c[k]={...e,state:'approved'};S.cz.labels[CZ.actF]=c;czEdited()};
  const ns=$('#cznextsug');if(ns)ns.onclick=()=>{const k0=CZ.actF!=null?CZ.kof.get(CZ.actF):-1;const n=CZ.frames.length;
    for(let d=1;d<=n;d++){const f=CZ.frames[(k0+d)%n];if(Object.values(S.cz.labels[f]||{}).some(e=>e.state==='suggested')){CZ.actF=f;czReveal(f);czPanel();return}}};
  $('#czallz').onchange=czPanel;
  $('#czhlclear').onclick=()=>{CZ.hl=[];CZ.ver++;czPanel();czDraw()};
  $$('#czzones .czrow').forEach(r=>r.onclick=e=>{const i=+r.dataset.i;
    if(e.ctrlKey||e.metaKey||e.shiftKey){const j=CZ.hl.indexOf(i);if(j>=0)CZ.hl.splice(j,1);else CZ.hl.push(i)}
    else CZ.hl=CZ.hl.length===1&&CZ.hl[0]===i?[]:[i];
    CZ.act=CZ.hl.includes(i)?i:(CZ.hl.at(-1)??i);if(CZ.sub&&czParse(CZ.sub).zone!==CZ.act)CZ.sub=null;CZ.ver++;czPanel();czDraw();czInfo()});
  czInfo();
}
function czHint(t){CZ.hint=t;czInfo();clearTimeout(CZ.hintT);CZ.hintT=setTimeout(()=>{CZ.hint='';czInfo()},5000)}
function czInfo(){
  if(!CZ.open)return;const h=CZ.hover;let s='';
  if(CZ.hint)s='<b class="czwarn">'+esc(CZ.hint)+'</b>';
  else if(h&&h.i>=0&&h.v!==S.tr){const lab=czGetLab(h.f,h.i);const st=lab&&S.cz.labels[h.f][lab].state;
    s='<b>#'+h.f+'</b>  x '+h.x+', y '+h.y+'  \u2022  zone <b>'+h.v+'</b> '+esc(czZoneName(h.v)||czFileName(h.v))+(lab?'  \u2022  label <b>'+esc(czLabName(lab))+'</b> ('+st+')':'')}
  else if(h)s='<b>#'+h.f+'</b>';
  else s='Wheel = zoom, Space/middle-drag = pan. Shift = add, Alt = subtract.';
  const n=czSelCount();const cur=czSubOf(CZ.sub);
  $('#czinfo').innerHTML='<span class="czleft">'+s+'</span><span class="czright">'+(n?'Selected <b>'+n+'</b> px in '+CZ.sel.size+' sprite(s)  \u2022  ':'')+'Label: '+(cur?'<b>'+cur.zone+' \u00B7 '+esc(cur.s.name)+'</b>':'<i>none</i>')+'</span>';
  $('#czapply').textContent=cur?'Apply selection \u2192 '+cur.s.name:'Apply selection \u2192 label';
}
function czHelp(){modal('<h2>Colour Zones</h2><ul>'+
 '<li><b>Which sprites</b>: the frames shown in the sheet (same Show / Filter), or tick <i>Selected frames only</i>. Each sprite sits on its own origin (0,0), not the puck hotspot. <b>Columns</b> sets how many per row.</li>'+
 '<li><b>Zoom</b> 1x to 48x with the mouse wheel (around the cursor), the \u2212 / + buttons, or <kbd>Ctrl</kbd>+<kbd>=</kbd> / <kbd>Ctrl</kbd>+<kbd>-</kbd>. <b>Fit</b> (<kbd>Ctrl</kbd>+<kbd>0</kbd>) fits the columns to the width. A pixel grid appears from 12x. <b>Pan</b>: Hand tool, hold <kbd>Space</kbd>, or drag with the middle button.</li>'+
 '<li><b>Highlight a zone</b>: click it in the list (Ctrl/Shift+click for several). Its pixels turn yellow (then cyan, pink, white, orange, blue for more zones) in every sprite and everything else is dimmed to grey. No red or green is used.</li>'+
 '<li><b>Name it</b>: the clicked zone opens at the top of the panel. Give it an optional name and add sub-names for what is inside it (e.g. 43: skate boot, helmet stripe). Rename in place; \u2715 deletes.</li>'+
 '<li><b>Label pixels</b>: pick a sub-name, then use the <b>Pencil</b> (<kbd>B</kbd>) or select pixels and press <b>Apply selection</b>. Only pixels of that sub-name\'s zone take the label; a pixel has at most one label. <b>Eraser</b> (<kbd>E</kbd>) removes labels.</li>'+
 '<li><b>Select</b>: <b>Rectangle</b> (<kbd>M</kbd>), <b>Polygon</b> (<kbd>L</kbd>; click points, click the first point / double-click / <kbd>Enter</kbd> to close, <kbd>Backspace</kbd> removes a point), <b>Magic</b> (<kbd>W</kbd>; the connected pixels of the same zone). Mode Replace / Add (<kbd>Shift</kbd> or <kbd>+</kbd>) / Subtract (<kbd>Alt</kbd> or <kbd>-</kbd>). With <i>Select only highlighted zones</i> on, Rectangle and Polygon skip other zones. <kbd>Ctrl</kbd>+<kbd>D</kbd> or <kbd>Esc</kbd> deselects.</li>'+
 '<li><b>Suggested vs approved</b>: labels you make are approved. Labels from a future auto-suggest step show darker with a black dot; approve them one by one or with <b>Approve all in sprite</b>, or fix them with the tools (an edited label becomes approved). <b>Next \u25B6</b> jumps to the next sprite with suggestions.</li>'+
 '<li><b>Undo / Redo</b> and <b>Save</b> are shared with the tagger. Save writes <code>data/'+esc((GAMES[S.game].czones||'').split('/').pop())+'</code>; the tag file is only rewritten if a tag changed.</li></ul>')}
czWire();
