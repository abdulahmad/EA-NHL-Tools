/* Sub-zones review mode (GEO-45 step 1): step through frames (low confidence first), see the detected sub-zones of the
   black colour zone next to the clean frame, approve a frame or a whole animation, and reassign pixels with a brush.
   Detections: data/subzones_<game>.auto.json (scripts/detect_subzones.py). Approved data: data/subzones_<game>.json
   (written by Save; status approved or edited per frame). Schema: data/subzones_schema.json. Frame pixels and tags are never changed. */
const SB={mode:'grid',part:'all',checked:null,sel:new Set(),page:0,cs:1,last:null,open:false,game:null,schema:null,auto:null,appr:null,list:[],i:0,order:'conf',show:'review',sub:null,bsize:1,hist:[],hi:-1,saved:null,paint:null,sc:10,mc:new Map(),err:null};
const SBFMT='nhl-sprite-subzones';
function sbKey(){return S.game.toLowerCase()}
function sbFile(){return 'subzones_'+sbKey()+'.json'}
function sbEmpty(){return {format:SBFMT,version:1,game:S.zones&&S.zones.game,frame_base:S.tags&&S.tags.frame_base,schema:'subzones_schema.json',
  about:'Approved sub-zones (GEO-45). Per frame: status approved (the detection accepted as is) or edited (changed in the review mode) and px = runs [start,len] over the row-major frame bitmap per sub-zone id. Frames not listed here are still auto: see subzones_'+sbKey()+'.auto.json. Frame pixels and tags are never changed.',frames:{}}}
function sbText(d){return JSON.stringify(d,null,0).replace(/"frames":\{/,'"frames":{\n').replace(/\},"/g,'},\n"')+'\n'}
function sbSubs(){return SB.schema?Object.keys(SB.schema.subs):[]}
function sbClsOf(f){return ((S.tags.frames[f]||{}).class||{}).value||'player'}
function sbSubsFor(cls){return sbSubs().filter(id=>{const fo=SB.schema.subs[id]['for'];return !fo||fo.includes(cls)})}
function sbShownCls(){const c=[...document.querySelectorAll('.cls')].filter(x=>x.checked).map(x=>x.value).filter(v=>v==='player'||v==='goalie');return c.length?c:['player','goalie']}
function sbPartList(){const cl=sbShownCls();return sbSubs().filter(id=>{const fo=SB.schema.subs[id]['for'];return !fo||fo.some(x=>cl.includes(x))})}
function sbHasAuto(f,id){const a=SB.auto.frames[f];const r=a&&a.px&&a.px[id];return !!(r&&r.length)}
function sbHas(f,id){const e=sbEff(f);const r=e&&e.px&&e.px[id];return !!(r&&r.length)}
function sbCol(id){return SB.schema.subs[id].colour}
function sbBlack(){const g=SB.schema.parents.black.index[S.zones.game];return g||[34]}
function sbChecked(){
  const ids=sbPartList();
  if(!SB.checked)SB.checked=new Set(ids);
  for(const id of ids)if(!SB.checked.has(id)&&!SB.checkedTouched)SB.checked.add(id);
  return ids.filter(id=>SB.checked.has(id))}
function sbEff(f){
  const auto=SB.auto&&SB.auto.frames[f],ap=SB.appr&&SB.appr.frames[f];
  if(!ap)return auto||null;
  if(!auto)return ap;
  return {status:ap.status,conf:auto.conf,conf_parts:auto.conf_parts,flags:auto.flags,dir:auto.dir,px:{...(auto.px||{}),...(ap.px||{})}}}
function sbPartApproved(f,id){const a=SB.appr.frames[f];return !!(a&&a.px&&a.px[id])}
function sbPartEdited(f,id){
  const a=SB.appr.frames[f],auto=SB.auto.frames[f];
  if(!a||!a.px||!a.px[id]||!auto||!auto.px)return false;
  return !sbSamePx({[id]:a.px[id]},{[id]:auto.px[id]||[]})}
function sbNeedsReview(f){
  const auto=SB.auto.frames[f];if(!auto||!auto.px)return false;
  return sbChecked().some(id=>auto.px[id]&&!sbPartApproved(f,id))}
function sbStatus(f){
  const ids=sbChecked().filter(id=>sbHasAuto(f,id));
  if(!ids.length){const a=SB.appr.frames[f];return a?a.status:(SB.auto.frames[f]?'auto':'none')}
  if(ids.some(id=>!sbPartApproved(f,id)))return 'auto';
  return ids.some(id=>sbPartEdited(f,id))?'edited':'approved'}
function sbConf(f){
  const a=SB.auto.frames[f];
  const ids=sbChecked().filter(id=>a&&a.px&&a.px[id]);
  if(a&&a.conf_parts&&ids.length){
    const vs=ids.map(id=>a.conf_parts[id]).filter(v=>v!=null&&Number.isFinite(v));
    if(vs.length)return Math.min(...vs)}
  return a?a.conf:0}
function sbMask(f){
  const e=sbEff(f),fr=S.frames[f];const c=SB.mc.get(f);if(c&&c.src===e)return c.m;
  const m=new Uint8Array(fr.w*fr.h),ids=sbSubs();
  if(e)for(const[k,runs]of Object.entries(e.px||{})){const n=ids.indexOf(k)+1;if(n)for(const[a,l]of runs)m.fill(n,a,a+l)}
  SB.mc.set(f,{src:e,m});return m}
function sbRuns(m){const out={},ids=sbSubs();for(let i=0;i<m.length;i++){const v=m[i];if(!v)continue;const k=ids[v-1],r=out[k]=out[k]||[];const L=r[r.length-1];if(L&&L[0]+L[1]===i)L[1]++;else r.push([i,1])}return out}
function sbSamePx(a,b){a=a||{};b=b||{};const k=[...new Set([...Object.keys(a),...Object.keys(b)])];return k.every(x=>JSON.stringify(a[x]||[])===JSON.stringify(b[x]||[]))}
async function sbLoad(){
  const g=sbKey();SB.err=null;
  try{SB.schema=await getJSON('data/subzones_schema.json')}catch(e){SB.err='Missing data/subzones_schema.json';return}
  try{SB.auto=await getJSON('data/subzones_'+g+'.auto.json')}catch(e){SB.auto=null;SB.err='No detections for '+S.game+' yet. Run: python scripts/detect_subzones.py '+g;return}
  let ap=null;try{ap=await getJSON('data/'+sbFile())}catch(e){}
  SB.appr=ap&&ap.format===SBFMT?ap:sbEmpty();SB.saved=sbText(SB.appr);SB.game=S.game;SB.mc.clear();SB.hist=[];SB.hi=-1}
function sbHist(f){SB.hist=SB.hist.slice(0,SB.hi+1);SB.hist.push({f,prev:SB.appr.frames[f]?JSON.parse(JSON.stringify(SB.appr.frames[f])):null});SB.hi=SB.hist.length-1}
function sbApplyHist(dir){
  // each history entry stores the approved entry of one frame before the change; swap it with the current one
  const k=dir<0?SB.hi:SB.hi+1;const h=SB.hist[k];if(!h)return;
  const cur=SB.appr.frames[h.f]?JSON.parse(JSON.stringify(SB.appr.frames[h.f])):null;
  if(h.prev)SB.appr.frames[h.f]=h.prev;else delete SB.appr.frames[h.f];
  h.prev=cur;SB.hi+=dir;SB.mc.delete(h.f);sbRedraw();sbHistBtns()}
function sbUndo(){if(SB.hi>=0)sbApplyHist(-1)}
function sbRedo(){if(SB.hi<SB.hist.length-1)sbApplyHist(1)}
function sbHistBtns(){const u=$('#undo'),r=$('#redo');u.disabled=!(SB.hi>=0);r.disabled=!(SB.hi<SB.hist.length-1)}
function sbSetEntry(f,px,status){
  const a=SB.auto.frames[f];SB.appr.frames[f]={status,conf_auto:a?a.conf:null,px};SB.mc.delete(f)}
function sbApprove(f){
  const auto=SB.auto.frames[f];if(!auto||!auto.px)return false;
  const prev=SB.appr.frames[f],px={...(prev&&prev.px||{})};let n=0;
  for(const id of sbChecked()){
    if(!auto.px[id])continue;
    if(px[id]&&!sbSamePx({[id]:px[id]},{[id]:auto.px[id]}))continue;
    if(px[id])continue;
    px[id]=JSON.parse(JSON.stringify(auto.px[id]));n++}
  if(!n)return false;
  sbSetEntry(f,px,'approved');
  if(Object.keys(px).some(id=>auto.px[id]&&!sbSamePx({[id]:px[id]},{[id]:auto.px[id]})))SB.appr.frames[f].status='edited';
  return true}
function sbAnimsOf(f){const A=S.anims&&S.anims.by&&S.anims.by[f];return A?Object.keys(A):[]}
/* ---- list ---- */
/* ---- drawing ---- */
function sbBand(c){return c<0.5?'LOW':c<0.7?'CHECK':'LIKELY'}
function sbProgress(){
  const fs=Object.keys(SB.auto.frames).filter(f=>S.frames[f]);let a=0,p=0,e=0;for(const f of fs){const s=sbStatus(f);if(s==='auto')a++;else if(s==='approved')p++;else e++}
  $('#sbprog').innerHTML='<b>'+fs.length+'</b> frames: <span data-tip="Still automatic">'+a+' auto</span> · <span data-tip="Accepted as detected">'+p+' approved</span> · <span data-tip="Changed with the brush">'+e+' edited</span>'}
function sbHint(t){$('#sbhint').textContent=t}
/* ---- brush ---- */
/* ---- open / close ---- */
function sbDownload(){dl(sbFile(),sbText(SB.appr))}


/* ---- list, modes, grid (multi-frame approval) ---- */
function sbSetList(keep){
  if(!SB.auto)return;
  let fs=S.order.filter(f=>SB.auto.frames[f]&&S.frames[f]);
  const chk=sbChecked();
  if(chk.length)fs=fs.filter(f=>chk.some(id=>sbHasAuto(f,id)));
  else fs=[];
  if(SB.show==='review')fs=fs.filter(f=>sbNeedsReview(f));else if(SB.show==='done')fs=fs.filter(f=>!sbNeedsReview(f)&&chk.some(id=>sbPartApproved(f,id)));
  if(SB.part&&SB.part!=='all')fs=fs.filter(f=>sbHas(f,SB.part));
  if(SB.order==='conf')fs.sort((a,b)=>sbConf(a)-sbConf(b)||a-b);else if(SB.order==='confhi')fs.sort((a,b)=>sbConf(b)-sbConf(a)||a-b);else fs.sort((a,b)=>a-b);
  SB.list=fs;const k=keep!=null?fs.indexOf(keep):-1;SB.i=k>=0?k:Math.min(SB.i,Math.max(0,fs.length-1));
  const keepSel=new Set(fs.map(String));for(const f of [...SB.sel])if(!keepSel.has(String(f)))SB.sel.delete(f);
  const per=sbPageSize();SB.page=Math.min(SB.page,Math.max(0,Math.ceil(fs.length/per)-1));
  if(keep!=null&&k>=0&&SB.mode==='grid')SB.page=Math.floor(k/per);
  sbRedraw()}
function sbGo(d){if(!SB.list.length)return;SB.i=Math.max(0,Math.min(SB.list.length-1,SB.i+d));sbRedraw()}
function sbPageSize(){return [60,40,20][SB.cs]||40}
function sbCellPx(){return [92,128,190][SB.cs]||128}
function sbGridDraw(){
  const g=$('#sbgrid'),per=sbPageSize(),n=SB.list.length,pages=Math.max(1,Math.ceil(n/per));
  $('#sbppos').textContent=(SB.page+1)+' / '+pages;$('#sbpprev').disabled=SB.page<=0;$('#sbpnext').disabled=SB.page>=pages-1;
  sbProgress();sbLegend();sbHistBtns();
  const nsel=[...SB.sel].filter(f=>sbStatus(f)==='auto').length;
  $('#sbapprsel').textContent='Approve selected ('+nsel+')';$('#sbapprsel').disabled=!nsel;
  const part=SB.part,pn=part==='all'?'all parts':SB.schema.subs[part].name;
  $('#sbinfo').innerHTML='<b class="sbfr">'+(part==='all'?'All parts':esc(SB.schema.subs[part].name))+'</b> <span>'+n+' frame'+(n===1?'':'s')+' · '+SB.sel.size+' selected</span> <span class="sbdim">Click a frame to select it (Shift+click a range). Double-click to edit its pixels. Then <b>Approve selected</b>.</span>';
  g.style.setProperty('--sbcw',(sbCellPx()+24)+'px');
  g.innerHTML='';
  if(!n){g.innerHTML='<div class="sbdim" style="padding:20px;font-size:16px">'+(SB.show==='review'?'<b>Nothing left to review for this part.</b> Pick <i>All frames</i> to look again.':'No frames in this list.')+'</div>';return}
  const frag=document.createDocumentFragment();
  for(let k=SB.page*per;k<Math.min(n,(SB.page+1)*per);k++){
    const f=SB.list[k],st=sbStatus(f),c=sbConf(f);
    const d=document.createElement('div');d.className='sbcell'+(SB.sel.has(f)?' sel':'');d.dataset.f=f;d.dataset.k=k;
    d.dataset.tip='Frame '+f+' ('+sbClsOf(f)+') · '+sbBand(c)+' '+c.toFixed(2)+' · '+st+'. Click: select. Shift+click: select a range. Double-click: edit pixels.';
    const cv=document.createElement('canvas');sbCellDraw(cv,f);d.appendChild(cv);
    d.insertAdjacentHTML('beforeend','<span class="sbck">'+(SB.sel.has(f)?'&#10003;':'')+'</span><div class="sbcl"><span>#'+f+'</span><span class="sbbadge sbc-'+sbBand(c)+'">'+c.toFixed(2)+'</span><span class="sbbadge sb-'+st+'">'+st.toUpperCase()+'</span></div>');
    frag.appendChild(d)}
  g.appendChild(frag)}
function sbSelect(f,ev){
  const k=SB.list.indexOf(f);
  if(ev.shiftKey&&SB.last!=null&&SB.list.includes(SB.last)){const a=SB.list.indexOf(SB.last),lo=Math.min(a,k),hi=Math.max(a,k);for(let i=lo;i<=hi;i++)SB.sel.add(SB.list[i])}
  else{if(SB.sel.has(f))SB.sel.delete(f);else SB.sel.add(f)}
  SB.last=f;sbSelUI()}
function sbSelUI(){
  for(const c of $$('#sbgrid .sbcell')){const on=SB.sel.has(SB.list[+c.dataset.k]);c.classList.toggle('sel',on);const k=c.querySelector('.sbck');if(k)k.innerHTML=on?'&#10003;':''}
  const nsel=[...SB.sel].filter(f=>sbStatus(f)==='auto').length;$('#sbapprsel').textContent='Approve selected ('+nsel+')';$('#sbapprsel').disabled=!nsel;
  const c=$('#sbinfo span');if(c)c.textContent=SB.list.length+' frame'+(SB.list.length===1?'':'s')+' · '+SB.sel.size+' selected'}
function sbApproveSel(){
  let n=0,skip=0;for(const f of SB.list){if(!SB.sel.has(f))continue;sbHist(f);if(sbApprove(f))n++;else{SB.hist.pop();SB.hi--;skip++}}
  SB.sel.clear();sbHint('Approved checked parts on '+n+' frame(s)'+(skip?' ('+skip+' already done or edited were left alone)':'')+'.');
  sbSetList(SB.list[SB.i])}
function sbSelLikely(){for(const f of SB.list)if(sbStatus(f)==='auto'&&sbConf(f)>=0.7)SB.sel.add(f);sbSelUI();sbHint(SB.sel.size+' LIKELY frame(s) selected. Look them over, then Approve selected.')}
function sbPage(d){const pages=Math.max(1,Math.ceil(SB.list.length/sbPageSize()));SB.page=Math.max(0,Math.min(pages-1,SB.page+d));sbGridDraw();$('#sbgrid').scrollTop=0}
/* ---- open / close ---- */
async function sbOpen(){
  if(!S.tags)return;
  if(!$('#zoomview').hidden)closeZoom();
  if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof CZ!=='undefined'&&CZ.open)czClose();
  if(SB.game!==S.game||!SB.auto){await sbLoad();SB.sel.clear();SB.part='all';SB.page=0;SB.checked=new Set(sbPartList());SB.checkedTouched=false}
  SB.open=true;$('#sbview').hidden=false;document.body.classList.add('sb');tip.style.display='none';sbBtn();
  $('#sbview').classList.toggle('sberr',!!SB.err);
  if(SB.err){$('#sbmsg').textContent=SB.err;return}
  $('#sbmsg').textContent='';sbMode('grid');sbHistBtns();
}
function sbClose(){SB.open=false;$('#sbview').hidden=true;document.body.classList.remove('sb');sbBtn();render();updateSide();updHistBtns()}
function sbBtn(){const b=$('#sbbtn');b.textContent=SB.open?'Back to sheet':'Parts';b.classList.toggle('on',SB.open);
  b.dataset.tip=SB.open?'Back to the sheet of frames':'Review the detected parts of the black colour zone (skates, gloves, pads, mask, stick tape, eyes): many frames at once, low-confidence first, click a frame to edit'}
function sbSelPage(){const per=sbPageSize();for(let k=SB.page*per;k<Math.min(SB.list.length,(SB.page+1)*per);k++)SB.sel.add(SB.list[k]);sbSelUI()}
async function sbReload(){SB.auto=null;SB.game=null;if(!SB.open)return;await sbLoad();SB.sel.clear();SB.part='all';$('#sbview').classList.toggle('sberr',!!SB.err);$('#sbmsg').textContent=SB.err||'';if(!SB.err)sbSetList();else sbRedrawEmpty()}

function sbDirty(){sbSyncCz();return !!(SB.appr&&SB.saved!=null&&sbText(SB.appr)!==SB.saved)}
/* ---- modes ---- */
function sbMode(m,f){
  if(m==='edit'){
    if(f==null)f=SB.last!=null&&SB.list.includes(SB.last)?SB.last:([...SB.sel][0]??SB.list[SB.page*sbPageSize()]);
    if(f==null||!SB.list.includes(f)){sbHint('No frame to edit in this list.');return}
    sbczEnter(f);return}
  SB.mode='grid';const v=$('#sbview');v.classList.add('sbgrid');v.classList.remove('sbedit');
  $('#sbmgrid').classList.add('on');$('#sbmedit').classList.remove('on');$('#sbh3').textContent='Pick a part';
  SB.last=SB.list[SB.i]??SB.last;sbSetList(SB.list[SB.i])}
function sbRedraw(){if(SB.open&&SB.mode==='grid')sbGridDraw()}
function sbRedrawEmpty(){$('#sbinfo').textContent='';$('#sbgrid').innerHTML='';$('#sblegend').innerHTML='';$('#sbprog').textContent=''}
/* ---- grid cell: pixel-level tint, no text ---- */
const SB_LOOK_KEY='nhl-sprite-tagger-sb-look';
function sbClampPct(v,fallback){v=+v;if(!Number.isFinite(v))v=fallback;return Math.max(0,Math.min(100,Math.round(v)))}
function sbDimAmt(){const el=$('#sbdimamt')||$('#czdimamt');return sbClampPct(el?el.value:70,70)/100}
function sbHiAmt(){const el=$('#sbhiamt')||$('#czhiamt');return sbClampPct(el?el.value:60,60)/100}
function sbOutlineOn(){const el=$('#sboutline')||$('#czoutline');return !el||el.checked}
function sbDimTo(c,a){const y=(c[0]*.3+c[1]*.59+c[2]*.11)*.28+16;return a>=1?[y,y,y]:a<=0?c.slice():c.map(ch=>ch+(y-ch)*a)}
function sbMix(c,t,a){return a<=0?c.slice():a>=1?t.slice():c.map((q,i)=>Math.round(q+(t[i]-q)*a))}
function sbSyncLookUI(){
  const d=$('#sbdimamt'),h=$('#sbhiamt'),o=$('#sboutline');
  if(d&&$('#sbdimamtv'))$('#sbdimamtv').textContent=sbClampPct(d.value,70)+'%';
  if(h&&$('#sbhiamtv'))$('#sbhiamtv').textContent=sbClampPct(h.value,60)+'%';
  const cd=$('#czdimamt'),ch=$('#czhiamt'),co=$('#czoutline');
  if(cd&&d)cd.value=d.value;if(ch&&h)ch.value=h.value;if(co&&o)co.checked=o.checked;
  if(cd&&$('#czdimamtv'))$('#czdimamtv').textContent=sbClampPct(cd.value,70)+'%';
  if(ch&&$('#czhiamtv'))$('#czhiamtv').textContent=sbClampPct(ch.value,60)+'%'}
function sbLookSave(){
  try{localStorage.setItem(SB_LOOK_KEY,JSON.stringify({dim:sbClampPct(($('#sbdimamt')||{}).value,70),hi:sbClampPct(($('#sbhiamt')||{}).value,60),outline:sbOutlineOn()}))}catch(e){}}
function sbLookLoad(){
  try{const s=JSON.parse(localStorage.getItem(SB_LOOK_KEY)||'null');
    if(s&&typeof s==='object'){
      const d=$('#sbdimamt'),h=$('#sbhiamt'),o=$('#sboutline');
      if(d&&Number.isFinite(+s.dim))d.value=String(sbClampPct(s.dim,70));
      if(h&&Number.isFinite(+s.hi))h.value=String(sbClampPct(s.hi,60));
      if(o&&typeof s.outline==='boolean')o.checked=s.outline}}catch(e){}
  sbSyncLookUI()}
function sbLookChanged(){
  sbSyncLookUI();sbLookSave();
  if(SB.open&&SB.mode==='grid')sbGridDraw();
  if(typeof CZ!=='undefined'&&CZ.sb&&CZ.open){CZ.ver++;czDraw()}}
function sbCellDraw(cv,f){
  const fr=S.frames[f],w=fr.w,h=fr.h,pal=framePal(f)||S.pal,tr=S.tr,m=sbMask(f),ids=sbSubs(),px=sbCellPx();
  const sc=Math.max(1,Math.floor(Math.min(px/w,px/h)));cv.width=w*sc;cv.height=h*sc;const cx=cv.getContext('2d');
  const part=SB.part,pk=part==='all'?0:ids.indexOf(part)+1;
  const dimAmt=sbDimAmt(),hiAmt=sbHiAmt(),outline=sbOutlineOn();
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=y*w+x,v=fr.px[i];if(v===tr)continue;const real=pal[v]||[90,90,90],k=m[i];
    let col;
    if(k){const base=sbCol(ids[k-1]),on=!pk||k===pk;col=on?sbMix(real,base,hiAmt):sbDimTo(real,dimAmt)}
    else col=sbDimTo(real,dimAmt);
    cx.fillStyle='rgb('+col[0]+','+col[1]+','+col[2]+')';cx.fillRect(x*sc,y*sc,sc,sc)}
  if(pk&&outline){
    const t=Math.max(1,Math.round(sc*0.28));
    cx.fillStyle='#fff';
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      if(m[y*w+x]!==pk)continue;
      const edges=[[-1,0,x*sc,y*sc,t,sc],[1,0,(x+1)*sc-t,y*sc,t,sc],[0,-1,x*sc,y*sc,sc,t],[0,1,x*sc,(y+1)*sc-t,sc,t]];
      for(const[dx,dy,rx,ry,rw,rh]of edges){
        const xx=x+dx,yy=y+dy;
        if(xx<0||yy<0||xx>=w||yy>=h||m[yy*w+xx]!==pk)cx.fillRect(rx,ry,rw,rh)}}}
}
function sbczDrawOutline(ctx,f,fr,sx,sy,z){
  if(!sbOutlineOn()||!CZ.sub)return;
  const lab=typeof czMasks==='function'?czMasks(f):null;if(!lab)return;
  const id=CZ.sub,t=Math.max(1,Math.round(z*0.18));
  ctx.fillStyle='#fff';
  for(let y=0;y<fr.h;y++)for(let x=0;x<fr.w;x++){
    const i=y*fr.w+x,j=lab.m[i]-1;if(j<0||!lab.keys[j]||!lab.keys[j].endsWith('/'+id))continue;
    const edges=[[-1,0,sx+x*z,sy+y*z,t,z],[1,0,sx+(x+1)*z-t,sy+y*z,t,z],[0,-1,sx+x*z,sy+y*z,z,t],[0,1,sx+x*z,sy+(y+1)*z-t,z,t]];
    for(const[dx,dy,rx,ry,rw,rh]of edges){
      const xx=x+dx,yy=y+dy,ii=yy*fr.w+xx;
      const out=xx<0||yy<0||xx>=fr.w||yy>=fr.h||lab.m[ii]<1||!lab.keys[lab.m[ii]-1].endsWith('/'+id);
      if(out)ctx.fillRect(rx,ry,rw,rh)}}}

function sbLegend(){
  const ids=sbPartList(),chk=sbChecked(),cnt={};for(const f of SB.list)for(const id of ids)if(sbHas(f,id))cnt[id]=(cnt[id]||0)+1;
  const allOn=ids.length>0&&ids.every(id=>SB.checked.has(id));
  const row=(key,sw,name,n,tip,k,box)=>'<div class="sbrow'+(SB.part===key?' on':'')+'" data-tip="'+esc(tip)+'" data-key="'+key+'">'+box+'<label class="sbrlab"><input type="radio" name="sbsub" value="'+key+'"'+(SB.part===key?' checked':'')+'><span class="sbsw" style="background:'+sw+'"></span><span class="sbnm">'+esc(name)+'</span><span class="sbn">'+n+' fr</span><kbd>'+k+'</kbd></label></div>';
  const allBox='<input type="checkbox" class="sballchk"'+(allOn?' checked':'')+(ids.length?'':' disabled')+' data-tip="Check or uncheck every part. Only checked parts are reviewed, bulk-approved, and used for the confidence score.">';
  $('#sblegend').innerHTML=row('all','linear-gradient(90deg,#56b4e9 33%,#ffb000 33% 66%,#ff6ec7 66%)','All parts',SB.list.length,'Show every part of the frame in its own colour. The checkbox checks or unchecks every part in the list.',0,allBox)+
    ids.map((id,k)=>{const s=SB.schema.subs[id],on=SB.checked.has(id);
      return row(id,'rgb('+sbCol(id)+')',s.name,(cnt[id]||0),'Checkbox: include this part in review, bulk-approve, and the confidence sort. Click the name to highlight it in the grid.'+(s.note?' '+s.note:''),k+1,
        '<input type="checkbox" class="sbchk" data-id="'+id+'"'+(on?' checked':'')+'>')}).join('');
  $$('#sblegend input[name=sbsub]').forEach(i=>i.onchange=()=>{SB.part=i.value;SB.page=0;SB.sel.clear();sbSetList()});
  $$('#sblegend .sbchk').forEach(i=>i.addEventListener('click',e=>e.stopPropagation()));
  $$('#sblegend .sbchk').forEach(i=>i.onchange=e=>{e.stopPropagation();SB.checkedTouched=true;if(i.checked)SB.checked.add(i.dataset.id);else SB.checked.delete(i.dataset.id);SB.page=0;SB.sel.clear();sbSetList()});
  const all=$('#sblegend .sballchk');
  if(all){all.addEventListener('click',e=>e.stopPropagation());all.onchange=e=>{e.stopPropagation();SB.checkedTouched=true;if(all.checked)ids.forEach(id=>SB.checked.add(id));else ids.forEach(id=>SB.checked.delete(id));SB.page=0;SB.sel.clear();sbSetList()}}
  const sel=$('#sbpart');
  if(sel){const cur=SB.part;sel.innerHTML='<option value="all">All parts</option>'+ids.map(id=>'<option value="'+id+'">'+esc(SB.schema.subs[id].name)+'</option>').join('');sel.value=(cur==='all'||ids.includes(cur))?cur:'all'}}
function sbHelp(){modal('<h2>Parts review (sub-zones)</h2><ul>'+
  '<li><b>Multi-frame approval</b> (opens first): tick the parts on the right you want to review (only ticked parts are listed, bulk-approved, and used for the confidence score). Click a part name or use the Part filter to highlight it. That part can be tinted and outlined. <b>Dim others</b> and <b>Tint</b> are independent sliders (0–100%): Dim fades pixels that are not the selected part, Tint blends the part toward its colour. Both at 0% shows the frame exactly as it is. <b>Outline</b> is its own toggle. The Look values are kept while you move between frames, pages, and the detail editor. Sort by low or high confidence, or by frame number. Players / Goalies in the header still choose the class. Click frames to select them (<kbd>Shift</kbd>+click a range, <kbd>Ctrl</kbd>+<kbd>A</kbd> the page, <b>All LIKELY</b> for confidence 0.7 or more), then <kbd>Enter</kbd> or <b>Approve selected</b>.</li>'+
  '<li><b>Something wrong?</b> Double-click the frame (or select it and press <kbd>E</kbd>) to open the <b>Colour Zones editor</b> in sub-zone mode: the same canvas and tools as before (Rectangle, Polygon, Magic, Pencil, Eraser, Hand, Replace / Add / Subtract, zoom, Dim others). Pick a part in the left list, then select or paint: pixels take that part at once, pixel by pixel in its colour. <b>Hover</b> any pixel for the part\'s name. The clean frame is shown beside it. <b>Approve</b> per part or <b>Approve all in sprite</b>; an edited frame is saved as <i>edited</i>. <kbd>E</kbd> or <b>Back to grid</b> returns.</li>'+
  '<li>Colours: every part has its own, and left and right of a part are a light and a dark tone of one hue (never red next to green). Goalies have catching glove, blocker, mask and pads instead of gloves. White = black pixels with no part.</li>'+
  '<li>Every part is one contiguous region per frame (eyes: at most two); anything else the detector found is left unassigned and flagged. Frames come lowest confidence first (LOW &lt; 0.5, CHECK 0.5 to 0.7, LIKELY 0.7 or more).</li>'+
  '<li><kbd>Esc</kbd> goes back (editor to grid, grid to the sheet). <kbd>Ctrl</kbd>+<kbd>S</kbd> saves <code>data/subzones_&lt;game&gt;.json</code> (detections stay in <code>.auto.json</code>).</li></ul>'+
  '<p><button onclick="$(\'#modal\').hidden=true">Close</button></p>')}
function sbKeyDown(e){
  if(!$('#modal').hidden){if(leaveModalKey(e))return;if(e.key==='Escape')$('#modal').hidden=true;return}
  const k=e.key;
  if((k==='a'||k==='A')&&(e.ctrlKey||e.metaKey)){e.preventDefault();sbSelPage();return}
  if(k==='Enter'){e.preventDefault();sbApproveSel()}
  else if(k==='e'||k==='E'){e.preventDefault();sbMode('edit')}
  else if(k==='PageUp'){e.preventDefault();sbPage(-1)}else if(k==='PageDown'){e.preventDefault();sbPage(1)}
  else if(/^[0-9]$/.test(k)){const ids=sbPartList();SB.part=k==='0'?'all':(ids[+k-1]||SB.part);SB.page=0;SB.sel.clear();sbSetList()}
  else if(k==='Escape'){if(SB.sel.size){SB.sel.clear();sbSelUI()}else requestView('sheet')}}
function sbInit(){
  $('#sbbtn').onclick=()=>SB.open?requestView('sheet'):requestView('sb');
  $('#sbmgrid').onclick=()=>sbMode('grid');$('#sbmedit').onclick=()=>sbMode('edit');
  $('#sborder').onchange=e=>{SB.order=e.target.value;sbSetList(SB.list[SB.i])};
  $('#sbshow').onchange=e=>{SB.show=e.target.value;sbSetList(SB.list[SB.i])};
  $('#sbselall').onclick=sbSelPage;$('#sbsellike').onclick=sbSelLikely;$('#sbselnone').onclick=()=>{SB.sel.clear();sbSelUI()};
  $('#sbapprsel').onclick=sbApproveSel;$('#sbpprev').onclick=()=>sbPage(-1);$('#sbpnext').onclick=()=>sbPage(1);
  $('#sbcell').onchange=e=>{SB.cs=+e.target.value;SB.page=0;sbGridDraw()};
  $('#sbpart').onchange=e=>{SB.part=e.target.value;SB.page=0;SB.sel.clear();sbSetList()};
  const lookBind=id=>{const el=$(id);if(el){el.oninput=el.onchange=sbLookChanged}};
  lookBind('#sbdimamt');lookBind('#sbhiamt');lookBind('#sboutline');
  sbLookLoad();
  $('#sbback').onclick=()=>sbczLeave(true);
  const g=$('#sbgrid');
  g.addEventListener('click',e=>{const c=e.target.closest('.sbcell');if(c)sbSelect(SB.list[+c.dataset.k],e)});
  g.addEventListener('dblclick',e=>{const c=e.target.closest('.sbcell');if(c)sbMode('edit',SB.list[+c.dataset.k])});
  g.addEventListener('mousemove',e=>{const c=e.target.closest('.sbcell');if(c&&c.dataset.tip)showTip(c.dataset.tip,e);else tip.style.display='none'});
  g.addEventListener('mouseleave',()=>tip.style.display='none');
  addEventListener('resize',()=>SB.open&&sbRedraw());
  $('#sbhelp').onclick=sbHelp;
}
/* ---- the detail editor: the Colour Zones editor (cz.js) running on a synthetic colour-zone document built from the sub-zones ---- */
// parts live in colour zones (black for most, 33 / 164 / mask and glove shades for goalies): each part is a "shared sub-name" (group)
// spanning the zones its pixels may have, so the old tools and labels work unchanged. Frame pixels and Abdul's real zone labels are not touched:
// S.cz is swapped for the synthetic document while the editor is open and swapped back when it closes.
function sbSubZones(id){return ((SB.schema.subs[id].zones||{})[S.game])||sbBlack()}
function sbParentZones(){const s=new Set();for(const id of sbSubs())for(const z of sbSubZones(id))s.add(z);return [...s].sort((a,b)=>a-b)}
function sbRunsOf(list){list.sort((a,b)=>a-b);const r=[];for(const i of list){const L=r[r.length-1];if(L&&L[0]+L[1]===i)L[1]++;else r.push([i,1])}return r}
function sbczBuild(){
  const cz={format:'nhl-sprite-colour-zones',version:2,game:S.game,frame_base:S.tags&&S.tags.frame_base,zones:{},groups:{},nextGroup:1,labels:{},sbsynth:true};
  for(const id of sbSubs())cz.groups[id]={id,name:SB.schema.subs[id].name,zones:sbSubZones(id)};
  for(const z of sbParentZones())cz.zones[z]={name:'',subs:[],next:1};
  for(const f of Object.keys(SB.auto.frames)){if(!S.frames[f])continue;
    const e=sbEff(f),apPx=(SB.appr.frames[f]&&SB.appr.frames[f].px)||{},px=S.frames[f].px,L={},tmp={};
    for(const[id,runs]of Object.entries((e&&e.px)||{}))for(const[a,l]of runs)for(let i=a;i<a+l;i++){const k=px[i]+'/'+id;(tmp[k]||(tmp[k]=[])).push(i)}
    for(const[k,list]of Object.entries(tmp)){const id=k.slice(k.indexOf('/')+1),ok=!!apPx[id];L[k]={runs:sbRunsOf(list),state:ok?'approved':'suggested',src:ok?'human':'auto'}}
    if(Object.keys(L).length)cz.labels[f]=L;else if(Object.keys(apPx).length)cz.labels[f]={__empty:{runs:[],state:'approved',src:'human'}}}
  return cz}
function sbczAfterWrite(f,key){
  const L=S.cz.labels[f];
  if(!L){S.cz.labels[f]={__empty:{runs:[],state:'approved',src:'human'}};return}
  if(key&&L[key]&&key!=='__empty'){L[key]={...L[key],state:'approved',src:'human'};return}
  const c={};let any=false;for(const[k,e]of Object.entries(L)){if(k==='__empty')continue;any=true;c[k]={...e,state:e.state||'approved',src:e.src||'human'}}
  S.cz.labels[f]=any?c:{__empty:{runs:[],state:'approved',src:'human'}}}
// derive the approved data from the synthetic labels (a frame with any approved label is approved; edited when its parts differ from the detection)
function sbSyncCz(){
  if(typeof CZ==='undefined'||!CZ.sb||!S.cz||!S.cz.sbsynth)return;
  const next={};
  for(const f of Object.keys(SB.auto.frames)){
    const L=S.cz.labels[f]||{};if(!Object.values(L).some(e=>e.state==='approved'))continue;
    const by={};for(const[k,e]of Object.entries(L)){if(k==='__empty'||e.state!=='approved')continue;const id=k.slice(k.indexOf('/')+1);const a=by[id]||(by[id]=[]);for(const[s,l]of e.runs)for(let i=s;i<s+l;i++)a.push(i)}
    const px={};for(const id of sbSubs())if(by[id]&&by[id].length)px[id]=sbRunsOf(by[id]);
    const a=SB.auto.frames[f],full=a&&a.px&&Object.keys(a.px).every(id=>px[id])&&sbSamePx(px,a.px);
    next[f]={status:full?'approved':(Object.keys(px).some(id=>a&&a.px&&a.px[id]&&!sbSamePx({[id]:px[id]},{[id]:a.px[id]}))?'edited':'approved'),conf_auto:a?a.conf:null,px}}
  SB.appr.frames=next;SB.mc.clear()}
function sbczEnter(f){
  if(!SB.auto)return;
  SB.realCz=S.cz;S.cz=sbczBuild();SB.czver=-1;SB.mc.clear();
  czReset();CZ.sb=true;CZ.hl=sbParentZones();CZ.act=CZ.hl[0];CZ.sub=null;CZ.tool='rect';CZ.mode='replace';CZ.solo=true;CZ.actF=f;CZ.ver++;CZ.lab.clear();CZ.cache.clear();
  SB.open=false;$('#sbview').hidden=true;document.body.classList.remove('sb');document.body.classList.add('sbcz');
  // history: one snapshot of the synthetic document so undo / redo stay inside the editor
  const was=S.dirty;S.hist=S.hist.slice(0,S.histI+1);S.hist.push(snapTags());S.histI=S.hist.length-1;if(!was)S.saveI=S.histI;S.dirty=S.histI!==S.saveI?1:0;
  $('#czonlysel').checked=false;
  sbSyncLookUI();
  sbBtn();$('#czbtn').disabled=false;czOpen();czTools()}
function sbczLeave(toGrid){
  if(!CZ.sb)return;
  sbSyncCz();const f=CZ.actF;
  S.cz=SB.realCz||null;SB.realCz=null;CZ.sb=false;CZ.open=false;CZ.poly=null;CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel=new Map();czReset();
  $('#czview').hidden=true;document.body.classList.remove('cz','sbcz');$('#czbtn').disabled=!(GAMES[S.game]&&GAMES[S.game].czones);czBtn();
  const was=S.dirty;S.hist=S.hist.slice(0,S.histI+1);S.hist.push(snapTags());S.histI=S.hist.length-1;if(!was&&!sbDirty())S.saveI=S.histI;
  SB.mc.clear();
  if(toGrid){SB.last=f!=null?f:SB.last;sbOpen().then(()=>{if(f!=null&&SB.list.includes(f)){SB.i=SB.list.indexOf(f);sbSetList(f)}})}
  else{render();updateSide()}}
function sbczTip(h,e){
  if(!h||!h.ins||h.v===S.tr){tip.style.display='none';return}
  const lab=czGetLab(h.f,h.i),ids=sbSubs();
  let txt;
  if(lab&&lab!=='__empty'){const o=czSubOf(lab),s=o&&SB.schema.subs[o.id];const st=S.cz.labels[h.f][lab].state==='suggested'?'auto, not yet approved':'approved';txt=(s?s.name:lab)+'\n'+st+(s&&s.note?'\n'+s.note:'')}
  else if(CZ.hl.includes(h.v))txt='Unassigned (palette '+h.v+')\nNo part yet: pick a part on the left and select or paint';
  else txt='Palette '+h.v+' (not editable here)';
  showTip(txt,e)}
function sbczClean(){
  const cv=$('#sbclean2');if(!cv||CZ.actF==null)return;const f=CZ.actF,fr=S.frames[f],pal=framePal(f)||S.pal;
  const sc=Math.max(1,Math.min(12,Math.floor(Math.min(150/fr.w,150/fr.h))));cv.width=fr.w*sc;cv.height=fr.h*sc;const cx=cv.getContext('2d');
  cx.fillStyle='#181c24';cx.fillRect(0,0,cv.width,cv.height);
  for(let y=0;y<fr.h;y++)for(let x=0;x<fr.w;x++){const v=fr.px[y*fr.w+x];if(v===S.tr)continue;const p=pal[v]||[90,90,90];cx.fillStyle='rgb('+p[0]+','+p[1]+','+p[2]+')';cx.fillRect(x*sc,y*sc,sc,sc)}}
function sbczPanel(){
  const P=$('#czside'),f=CZ.actF;let h='';
  const cls=f!=null?sbClsOf(f):'player',L=f!=null?(S.cz.labels[f]||{}):{},a=f!=null?SB.auto.frames[f]:null;
  const keys=Object.keys(L).filter(k=>k!=='__empty');
  const cnt={};for(const k of keys){const id=k.slice(k.indexOf('/')+1);for(const[s,l]of L[k].runs)cnt[id]=(cnt[id]||0)+l}
  const stF=keys.length&&keys.every(k=>L[k].state==='approved')?'approved':(L.__empty||keys.some(k=>L[k].state==='approved')?'edited':'auto');
  const act=CZ.sub;
  h+='<h3>Sprite #'+(f??'')+' parts</h3>'+(keys.length?'<table class="czlab">'+keys.map(k=>{const e=L[k],id=k.slice(k.indexOf('/')+1),s=SB.schema.subs[id],n=e.runs.reduce((x,y)=>x+y[1],0),sug=e.state==='suggested',on=act===id;
    return '<tr data-key="'+k+'" data-id="'+id+'" class="'+(on?'on':'')+'" data-tip="'+esc((s?s.name:id)+'\nClick to make this the active part, then select or paint.')+'"><td><span class="czsw" style="background:rgb('+(s?s.colour:'255,255,255')+')"></span></td><td>'+esc(s?s.name:id)+(on?'  \u25C0 active':'')+'</td><td class="czn">'+n+'</td><td><span class="czst'+(sug?'':' ok')+'">'+(sug?'auto':'approved')+'</span></td><td>'+(sug?'<button class="czappr">Approve</button>':'')+'</td></tr>'}).join('')+'</table>':'<div class="czdim">No parts in this sprite.</div>')+
    '<button id="czapprall"'+(keys.some(k=>L[k].state==='suggested')?'':' disabled')+'>Approve all in sprite</button>';
  const nsug=CZ.frames.filter(g=>Object.values(S.cz.labels[g]||{}).some(e=>e.state==='suggested')).length;
  h+='<div class="czsugbar"><span>'+nsug+' sprite(s) still automatic</span> <button id="cznextsug"'+(nsug?'':' disabled')+'>Next</button></div>';
  h+='<h3>Clean frame</h3><div id="sbclwrap"><canvas id="sbclean2"></canvas></div>';
  if(f!=null){const c=a?a.conf:0;
    h+='<div class="sbinfoline"><b>#'+f+'</b> '+esc(cls)+(a&&a.dir?' · facing '+a.dir+' ('+ARROW[a.dir]+')':'')+' <span class="sbbadge sb-'+stF+'">'+stF.toUpperCase()+'</span> <span class="sbbadge sbc-'+sbBand(c)+'">'+sbBand(c)+' '+c.toFixed(2)+'</span></div>';
    if(a&&a.flags&&a.flags.length)h+='<ul class="sbflagl">'+a.flags.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>'}
  h+='<h3>Parts: pick one, then select or paint</h3><div id="sbparts">'+sbSubsFor(cls).map(id=>{const s=SB.schema.subs[id],on=CZ.sub===id;
    return '<div class="sbpart'+(on?' on':'')+'" data-key="'+id+'" data-tip="'+esc(s.name+(s.note?'\n'+s.note:'')+'\nClick to make it the active part. Pixels you select or paint become this part.')+'"><span class="sbsw" style="background:rgb('+s.colour+')"></span><span class="sbnm">'+esc(s.name)+(on?'  \u25C0 active':'')+'</span><span class="sbn">'+(cnt[id]||0)+' px</span></div>'}).join('')+'</div>'+
    '<div class="czdim">Parts are one contiguous region each (eyes: two). White pixels are black pixels with no part. Use <b>Remove labels</b> to clear selected pixels.</div>';
  P.innerHTML=h;sbczClean();
  $$('#sbparts .sbpart').forEach(r=>r.onclick=()=>czPickSub(r.dataset.key,true));
  $$('#czside .czlab tr').forEach(r=>{
    r.onclick=e=>{if(e.target.closest('button'))return;czPickSub(r.dataset.id,false)};
    const b=r.querySelector('.czappr');if(b)b.onclick=ev=>{ev.stopPropagation();const Lx=S.cz.labels[CZ.actF];Lx[r.dataset.key]={...Lx[r.dataset.key],state:'approved'};S.cz.labels[CZ.actF]={...Lx};czEdited()}});
  const aa=$('#czapprall');if(aa)aa.onclick=()=>{const Lx=S.cz.labels[CZ.actF];const c={};for(const[k,e]of Object.entries(Lx))c[k]={...e,state:'approved'};S.cz.labels[CZ.actF]=c;czEdited()};
  const ns=$('#cznextsug');if(ns)ns.onclick=()=>{const k0=CZ.actF!=null?CZ.kof.get(CZ.actF):-1,n=CZ.frames.length;
    for(let d=1;d<=n;d++){const g=CZ.frames[(k0+d)%n];if(Object.values(S.cz.labels[g]||{}).some(e=>e.state==='suggested')){CZ.actF=g;czReveal(g);czFramesUI();czPanel();return}}};
  czInfo()}


sbInit();
