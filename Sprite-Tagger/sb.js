/* Sub-zones review mode (GEO-45 step 1): step through frames (low confidence first), see the detected sub-zones of the
   black colour zone next to the clean frame, approve a frame or a whole animation, and reassign pixels with a brush.
   Detections: data/subzones_<game>.auto.json (scripts/detect_subzones.py). Approved data: data/subzones_<game>.json
   (written by Save; status approved or edited per frame). Schema: data/subzones_schema.json. Frame pixels and tags are never changed. */
const SB={mode:'grid',part:'all',sel:new Set(),page:0,cs:1,last:null,open:false,game:null,schema:null,auto:null,appr:null,list:[],i:0,order:'conf',show:'review',sub:null,bsize:1,hist:[],hi:-1,saved:null,paint:null,sc:10,mc:new Map(),err:null};
const SBFMT='nhl-sprite-subzones';
function sbKey(){return S.game.toLowerCase()}
function sbFile(){return 'subzones_'+sbKey()+'.json'}
function sbEmpty(){return {format:SBFMT,version:1,game:S.zones&&S.zones.game,frame_base:S.tags&&S.tags.frame_base,schema:'subzones_schema.json',
  about:'Approved sub-zones (GEO-45). Per frame: status approved (the detection accepted as is) or edited (changed in the review mode) and px = runs [start,len] over the row-major frame bitmap per sub-zone id. Frames not listed here are still auto: see subzones_'+sbKey()+'.auto.json. Frame pixels and tags are never changed.',frames:{}}}
function sbText(d){return JSON.stringify(d,null,0).replace(/"frames":\{/,'"frames":{\n').replace(/\},"/g,'},\n"')+'\n'}
function sbDirty(){return !!(SB.appr&&SB.saved!=null&&sbText(SB.appr)!==SB.saved)}
function sbSubs(){return SB.schema?Object.keys(SB.schema.subs):[]}
function sbClsOf(f){return ((S.tags.frames[f]||{}).class||{}).value||'player'}
function sbSubsFor(cls){return sbSubs().filter(id=>{const fo=SB.schema.subs[id]['for'];return !fo||fo.includes(cls)})}
function sbShownCls(){const c=[...document.querySelectorAll('.cls')].filter(x=>x.checked).map(x=>x.value).filter(v=>v==='player'||v==='goalie');return c.length?c:['player','goalie']}
function sbPartList(){const cl=sbShownCls();return sbSubs().filter(id=>{const fo=SB.schema.subs[id]['for'];return !fo||fo.some(x=>cl.includes(x))})}
function sbHas(f,id){const e=sbEff(f);const r=e&&e.px&&e.px[id];return !!(r&&r.length)}
function sbCol(id){return SB.schema.subs[id].colour}
function sbBlack(){const g=SB.schema.parents.black.index[S.zones.game];return g||[34]}
function sbEff(f){return (SB.appr.frames[f])||(SB.auto.frames[f])||null}
function sbStatus(f){const a=SB.appr.frames[f];return a?a.status:(SB.auto.frames[f]?'auto':'none')}
function sbConf(f){const e=sbEff(f),a=SB.auto.frames[f];return a?a.conf:(e?e.conf:0)}
function sbMask(f){
  const e=sbEff(f),fr=S.frames[f];const c=SB.mc.get(f);if(c&&c.src===e)return c.m;
  const m=new Uint8Array(fr.w*fr.h),ids=sbSubs();
  if(e)for(const[k,runs]of Object.entries(e.px||{})){const n=ids.indexOf(k)+1;if(n)for(const[a,l]of runs)m.fill(n,a,a+l)}
  SB.mc.set(f,{src:e,m});return m}
function sbRuns(m){const out={},ids=sbSubs();for(let i=0;i<m.length;i++){const v=m[i];if(!v)continue;const k=ids[v-1],r=out[k]=out[k]||[];const L=r[r.length-1];if(L&&L[0]+L[1]===i)L[1]++;else r.push([i,1])}return out}
function sbSamePx(a,b){return JSON.stringify(a||{})===JSON.stringify(b||{})}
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
  const e=sbEff(f);if(!e)return false;const cur=SB.appr.frames[f];
  if(cur&&cur.status!=='auto')return false;
  const a=SB.auto.frames[f];sbSetEntry(f,JSON.parse(JSON.stringify(e.px||{})),'approved');return true}
function sbApproveFrame(){const f=SB.list[SB.i];if(f==null)return;sbHist(f);if(!sbApprove(f)){SB.hist.pop();SB.hi--;return}sbRedraw();sbAdvance()}
function sbAnimsOf(f){const A=S.anims&&S.anims.by&&S.anims.by[f];return A?Object.keys(A):[]}
function sbApproveAnim(){
  const f=SB.list[SB.i];if(f==null)return;const name=$('#sbanim').value;if(!name)return;
  const an=S.anims.anims.find(a=>a.name===name);if(!an)return;
  const fs=new Set();for(const seq of Object.values(an.dirs||{}))for(const x of seq.f||[])fs.add(String(x));
  let n=0;const changes=[];for(const x of fs){if(!SB.auto.frames[x])continue;if(!S.frames[x])continue;const cur=SB.appr.frames[x];if(cur)continue;changes.push(x)}
  // one undo step per frame, so Undo walks back through the animation
  for(const x of changes){sbHist(x);sbApprove(x);n++}
  sbHint('Approved '+n+' frame(s) of '+name+' (frames already approved or edited were left alone).');sbRedraw()}
function sbReset(){const f=SB.list[SB.i];if(f==null||!SB.appr.frames[f])return;sbHist(f);delete SB.appr.frames[f];SB.mc.delete(f);sbRedraw()}
function sbAdvance(){if(SB.show==='review'){sbSetList(SB.list[SB.i]);}else if(SB.i<SB.list.length-1)SB.i++;sbRedraw()}
/* ---- list ---- */
/* ---- drawing ---- */
function sbBand(c){return c<0.5?'LOW':c<0.7?'CHECK':'LIKELY'}
function sbCanvas(){return {a:$('#sbclean'),b:$('#sbover')}}
function sbRedrawEdit(){
  if(!SB.open)return;
  const f=SB.list[SB.i];const info=$('#sbinfo'),flags=$('#sbflags');
  $('#sbpos').textContent=SB.list.length?(SB.i+1)+' of '+SB.list.length:'0 of 0';
  sbProgress();sbLegend();sbHistBtns();
  const A=sbCanvas();
  if(f==null){for(const c of[A.a,A.b]){c.width=c.height=1}info.innerHTML=SB.show==='review'?'<b>Nothing left to review in this list.</b> Every shown frame is approved or edited. Pick <i>All frames</i> to look at them again.':'No frames in this list.';flags.innerHTML='';return}
  const fr=S.frames[f],w=fr.w,h=fr.h,pal=framePal(f)||S.pal,tr=S.tr,black=new Set(sbBlack()),m=sbMask(f),ids=sbSubs();
  const wrapW=Math.max(300,($('#sbstage').clientWidth-40)/2),wrapH=Math.max(260,$('#sbstage').clientHeight-24);
  SB.sc=Math.max(3,Math.min(24,Math.floor(Math.min(wrapW/w,wrapH/h))));const sc=SB.sc;
  for(const c of[A.a,A.b]){c.width=w*sc;c.height=h*sc}
  const ca=A.a.getContext('2d'),cb=A.b.getContext('2d');
  ca.fillStyle='#181c24';ca.fillRect(0,0,w*sc,h*sc);cb.fillStyle='#181c24';cb.fillRect(0,0,w*sc,h*sc);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const v=fr.px[y*w+x];if(v===tr)continue;const p=pal[v]||[90,90,90];
    ca.fillStyle='rgb('+p[0]+','+p[1]+','+p[2]+')';ca.fillRect(x*sc,y*sc,sc,sc);
    const k=m[y*w+x];
    if(black.has(v)){
      if(k){const id=ids[k-1],c=sbCol(id);
        cb.fillStyle='rgb('+c+')';cb.fillRect(x*sc,y*sc,sc,sc);
      }else{cb.fillStyle='#fff';cb.fillRect(x*sc,y*sc,sc,sc);cb.strokeStyle='#000';cb.lineWidth=1;cb.strokeRect(x*sc+.5,y*sc+.5,sc-1,sc-1)}
    }else{const g=Math.round(0.299*p[0]+0.587*p[1]+0.114*p[2]),gg=Math.round(40+g*0.38);cb.fillStyle='rgb('+gg+','+gg+','+gg+')';cb.fillRect(x*sc,y*sc,sc,sc)}
  }
  // left sub-zones: diagonal hatch (drawn per pixel, simple and readable)
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){const k=m[y*w+x];if(!k)continue;const id=ids[k-1];if(SB.schema.subs[id].side!=='L')continue;
    cb.fillStyle='rgba(0,0,0,.6)';const t=Math.max(2,Math.round(sc/4));cb.save();cb.beginPath();cb.rect(x*sc,y*sc,sc,sc);cb.clip();
    for(let d=-sc;d<2*sc;d+=t*2){cb.beginPath();cb.moveTo(x*sc+d,y*sc);cb.lineTo(x*sc+d+t,y*sc);cb.lineTo(x*sc+d+t-sc,y*sc+sc);cb.lineTo(x*sc+d-sc,y*sc+sc);cb.fill()}cb.restore()}
  // big labels at the centre of every connected piece of a sub-zone
  const seen=new Uint8Array(w*h);cb.textAlign='center';cb.textBaseline='middle';cb.font='bold '+Math.max(15,Math.round(sc*1.5))+'px '+getComputedStyle(document.body).fontFamily;
  for(let s=0;s<w*h;s++){const k=m[s];if(!k||seen[s])continue;const st=[s],cells=[];seen[s]=1;
    while(st.length){const i=st.pop();cells.push(i);const x=i%w,y=(i/w)|0;for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){const xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=w||yy>=h)continue;const j=yy*w+xx;if(m[j]===k&&!seen[j]){seen[j]=1;st.push(j)}}}
    let cx=0,cy=0;for(const i of cells){cx+=i%w;cy+=(i/w)|0}cx=(cx/cells.length+.5)*sc;cy=(cy/cells.length+.5)*sc;
    const t=SB.schema.subs[ids[k-1]].short;cb.lineWidth=5;cb.strokeStyle='#000';cb.strokeText(t,cx,cy);cb.fillStyle='#fff';cb.fillText(t,cx,cy)}
  const st=sbStatus(f),c=sbConf(f),e=SB.auto.frames[f],tg=S.tags.frames[f]||{};
  const dir=e&&e.dir,cls=(tg.class||{}).value;
  info.innerHTML='<b class="sbfr">Frame '+f+'</b> '+esc(cls||'')+(dir?' · facing '+dir+' ('+ARROW[dir]+')':' · no direction')+' · '+esc(((tg.orientation||{}).value||'').replace('_',' '))+
    ' <span class="sbbadge sb-'+st+'" data-tip="'+(st==='auto'?'Automatic detection, not looked at yet':st==='approved'?'You approved the detection as it is':'You changed pixels in the review mode')+'">'+st.toUpperCase()+'</span>'+
    ' <span class="sbbadge sbc-'+sbBand(c)+'" data-tip="Detection confidence, 0 to 1. LOW is under 0.5 (look first), CHECK 0.5 to 0.7, LIKELY 0.7 or more. On the matched frames of other games, LIKELY agreed 100% of the time">'+sbBand(c)+' '+c.toFixed(2)+'</span>';
  flags.innerHTML=(e&&e.flags&&e.flags.length?'<div class="sblab">Why it is flagged</div><ul>'+e.flags.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<div class="sbdim">No flags.</div>');
  const an=sbAnimsOf(f);$('#sbanim').innerHTML=an.map(n=>'<option>'+esc(n)+'</option>').join('');$('#sbapprall').disabled=!an.length;
  $('#sbappr').disabled=st!=='auto';$('#sbreset').disabled=st==='auto';
}
function sbProgress(){
  const fs=Object.keys(SB.auto.frames).filter(f=>S.frames[f]);let a=0,p=0,e=0;for(const f of fs){const s=sbStatus(f);if(s==='auto')a++;else if(s==='approved')p++;else e++}
  $('#sbprog').innerHTML='<b>'+fs.length+'</b> frames: <span data-tip="Still automatic">'+a+' auto</span> · <span data-tip="Accepted as detected">'+p+' approved</span> · <span data-tip="Changed with the brush">'+e+' edited</span>'}
function sbHint(t){$('#sbhint').textContent=t}
/* ---- brush ---- */
function sbCell(ev){const c=$('#sbover'),r=c.getBoundingClientRect();return [Math.floor((ev.clientX-r.left-c.clientLeft)*c.width/c.clientWidth/SB.sc),Math.floor((ev.clientY-r.top-c.clientTop)*c.height/c.clientHeight/SB.sc)]}
function sbDab(f,x,y){
  const fr=S.frames[f],m=sbMask(f),bl=new Set(sbBlack()),ids=sbSubs(),val=SB.sub==='none'?0:ids.indexOf(SB.sub)+1;let ch=0;
  const r=SB.bsize-1;for(let dy=-r;dy<=r;dy++)for(let dx=-r;dx<=r;dx++){const xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=fr.w||yy>=fr.h)continue;const i=yy*fr.w+xx;
    if(!bl.has(fr.px[i])||m[i]===val)continue;m[i]=val;ch++}
  return ch}
function sbPaintStart(ev){
  if(ev.button!==0)return;const f=SB.list[SB.i];if(f==null)return;
  if(SB.sub==null){sbHint('Pick a sub-zone on the right first (or press 1-6), then paint black pixels.');return}
  const cur=SB.appr.frames[f];
  sbHist(f);
  // work on a copy of the effective mask; the entry is rewritten (as edited) when the stroke changes something
  const e=sbEff(f),m=sbMask(f);SB.paint={f,m:Uint8Array.from(m),changed:false};SB.mc.set(f,{src:e,m:SB.paint.m});
  const[x,y]=sbCell(ev);if(sbDab(f,x,y))SB.paint.changed=true;sbDrawOnly()}
function sbPaintMove(ev){if(!SB.paint)return;const[x,y]=sbCell(ev);if(sbDab(SB.paint.f,x,y)){SB.paint.changed=true;sbDrawOnly()}}
function sbPaintEnd(){
  const p=SB.paint;if(!p)return;SB.paint=null;
  if(!p.changed){SB.hist.pop();SB.hi--;SB.mc.delete(p.f);sbRedraw();return}
  sbSetEntry(p.f,sbRuns(p.m),'edited');sbRedraw()}
function sbDrawOnly(){sbRedraw()}
/* ---- open / close ---- */
function sbClose(){SB.open=false;$('#sbview').hidden=true;document.body.classList.remove('sb');sbBtn();render();updateSide();updHistBtns()}
function sbDownload(){dl(sbFile(),sbText(SB.appr))}


/* ---- list, modes, grid (multi-frame approval) ---- */
function sbSetList(keep){
  if(!SB.auto)return;
  let fs=S.order.filter(f=>SB.auto.frames[f]&&S.frames[f]);
  if(SB.show==='review')fs=fs.filter(f=>sbStatus(f)==='auto');else if(SB.show==='done')fs=fs.filter(f=>sbStatus(f)!=='auto');
  if(SB.part&&SB.part!=='all')fs=fs.filter(f=>sbHas(f,SB.part));
  if(SB.order==='conf')fs.sort((a,b)=>sbConf(a)-sbConf(b)||a-b);else fs.sort((a,b)=>a-b);
  SB.list=fs;const k=keep!=null?fs.indexOf(keep):-1;SB.i=k>=0?k:Math.min(SB.i,Math.max(0,fs.length-1));
  const keepSel=new Set(fs.map(String));for(const f of [...SB.sel])if(!keepSel.has(String(f)))SB.sel.delete(f);
  const per=sbPageSize();SB.page=Math.min(SB.page,Math.max(0,Math.ceil(fs.length/per)-1));
  if(keep!=null&&k>=0&&SB.mode==='grid')SB.page=Math.floor(k/per);
  sbRedraw()}
function sbGo(d){if(!SB.list.length)return;SB.i=Math.max(0,Math.min(SB.list.length-1,SB.i+d));sbRedraw()}
function sbPageSize(){return [60,40,20][SB.cs]||40}
function sbCellPx(){return [92,128,190][SB.cs]||128}
function sbMode(m,f){
  if(m==='edit'){
    if(f==null)f=SB.last!=null&&SB.list.includes(SB.last)?SB.last:([...SB.sel][0]??SB.list[SB.page*sbPageSize()]);
    const k=SB.list.indexOf(f);if(k<0){sbHint('No frame to edit in this list.');return}SB.i=k;
    if(SB.part!=='all'&&SB.sub==null)SB.sub=SB.part;
  }
  SB.mode=m;const v=$('#sbview');v.classList.toggle('sbgrid',m==='grid');v.classList.toggle('sbedit',m==='edit');
  $('#sbmgrid').classList.toggle('on',m==='grid');$('#sbmedit').classList.toggle('on',m==='edit');
  $('#sbh3').textContent=m==='grid'?'Pick a part':'Brush: pick a sub-zone';
  if(m==='grid'){SB.last=SB.list[SB.i]??SB.last;sbSetList(SB.list[SB.i])}else sbRedraw()}
function sbRedraw(){if(!SB.open)return;if(SB.mode==='grid')sbGridDraw();else{sbRedrawEdit();sbBrushChip()}}
function sbGridDraw(){
  const g=$('#sbgrid'),per=sbPageSize(),n=SB.list.length,pages=Math.max(1,Math.ceil(n/per));
  $('#sbppos').textContent='page '+(SB.page+1)+' / '+pages;$('#sbpprev').disabled=SB.page<=0;$('#sbpnext').disabled=SB.page>=pages-1;
  $('#sbpos').textContent=n?(SB.i+1)+' of '+n:'0 of 0';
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
function sbCellDraw(cv,f){
  const fr=S.frames[f],w=fr.w,h=fr.h,pal=framePal(f)||S.pal,tr=S.tr,black=new Set(sbBlack()),m=sbMask(f),ids=sbSubs(),px=sbCellPx();
  const sc=Math.max(1,Math.floor(Math.min(px/w,px/h)));cv.width=w*sc;cv.height=h*sc;const cx=cv.getContext('2d');
  const part=SB.part,pk=part==='all'?0:ids.indexOf(part)+1;
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=y*w+x,v=fr.px[i];if(v===tr)continue;const p=pal[v]||[90,90,90];
    if(black.has(v)){const k=m[i];
      if(k){const col=sbCol(ids[k-1]),on=!pk||k===pk;cx.fillStyle=on?'rgb('+col+')':'rgb('+col.map(q=>Math.round(q*0.35+30))+')';cx.fillRect(x*sc,y*sc,sc,sc);
        if(on&&sc>=3&&SB.schema.subs[ids[k-1]].side==='L'){cx.fillStyle='rgba(0,0,0,.55)';cx.fillRect(x*sc,y*sc,sc,Math.max(1,Math.round(sc/3)))}}
      else{cx.fillStyle='#fff';cx.fillRect(x*sc,y*sc,sc,sc)}
    }else{const g=Math.round(0.299*p[0]+0.587*p[1]+0.114*p[2]),gg=Math.round(40+g*0.38);cx.fillStyle='rgb('+gg+','+gg+','+gg+')';cx.fillRect(x*sc,y*sc,sc,sc)}}
  // small R / L / part letters on the chosen part (or all parts)
  const seen=new Uint8Array(w*h);cx.textAlign='center';cx.textBaseline='middle';cx.font='bold '+Math.max(10,Math.min(15,sc*2))+'px sans-serif';
  for(let s=0;s<w*h;s++){const k=m[s];if(!k||seen[s]||(pk&&k!==pk))continue;const st=[s],cells=[];seen[s]=1;
    while(st.length){const i=st.pop();cells.push(i);const x=i%w,y=(i/w)|0;for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){const xx=x+dx,yy=y+dy;if(xx<0||yy<0||xx>=w||yy>=h)continue;const j=yy*w+xx;if(m[j]===k&&!seen[j]){seen[j]=1;st.push(j)}}}
    let ax=0,ay=0;for(const i of cells){ax+=i%w;ay+=(i/w)|0}ax=(ax/cells.length+.5)*sc;ay=(ay/cells.length+.5)*sc;
    const t=SB.schema.subs[ids[k-1]].short;cx.lineWidth=4;cx.strokeStyle='#000';cx.strokeText(t,ax,ay);cx.fillStyle='#fff';cx.fillText(t,ax,ay)}}
function sbLegend(){
  if(SB.mode==='grid'){
    const ids=sbPartList(),cnt={};for(const f of SB.list)for(const id of ids)if(sbHas(f,id))cnt[id]=(cnt[id]||0)+1;
    const row=(key,sw,short,name,n,tip,k)=>'<label class="sbrow'+(SB.part===key?' on':'')+'" data-tip="'+esc(tip)+'"><input type="radio" name="sbsub" value="'+key+'"'+(SB.part===key?' checked':'')+'><span class="sbsw" style="background:'+sw+'"></span><span class="sbsh">'+short+'</span><span class="sbnm">'+esc(name)+'</span><span class="sbn">'+n+' fr</span><kbd>'+k+'</kbd></label>';
    $('#sblegend').innerHTML=row('all','linear-gradient(90deg,#56b4e9 50%,#e69f00 50%)','*','All parts',SB.list.length,'Show every part of the black zone in each frame',0)+
      ids.map((id,k)=>{const s=SB.schema.subs[id];return row(id,'rgb('+sbCol(id)+')'+(s.side==='L'?' repeating-linear-gradient(135deg,rgba(0,0,0,.6) 0 3px,transparent 3px 6px)':''),s.short,s.name,(cnt[id]||0),'Show only frames that have '+s.name+', with that part highlighted. Select several and approve them together'+(s.note?'. '+s.note:''),k+1)}).join('');
    $$('#sblegend input').forEach(i=>i.onchange=()=>{SB.part=i.value;SB.page=0;SB.sel.clear();sbSetList()});
    return}
  const f=SB.list[SB.i],m=f!=null?sbMask(f):null,all=sbSubs(),ids=f!=null?sbSubsFor(sbClsOf(f)):all,cnt=new Array(all.length+1).fill(0);if(m)for(const v of m)cnt[v]++;
  let un=0;if(f!=null){const fr=S.frames[f],bl=new Set(sbBlack());for(let i=0;i<m.length;i++)if(bl.has(fr.px[i])&&!m[i])un++}
  const row=(key,sw,short,name,n,tip,k)=>'<label class="sbrow'+(SB.sub===key?' on':'')+'" data-tip="'+esc(tip)+'"><input type="radio" name="sbsub" value="'+key+'"'+(SB.sub===key?' checked':'')+'><span class="sbsw" style="background:'+sw+'"></span><span class="sbsh">'+short+'</span><span class="sbnm">'+esc(name)+(SB.sub===key?'  ◀ brush':'')+'</span><span class="sbn">'+n+' px</span><kbd>'+k+'</kbd></label>';
  $('#sblegend').innerHTML=ids.map((id,k)=>{const s=SB.schema.subs[id];return row(id,'rgb('+sbCol(id)+')'+(s.side==='L'?' repeating-linear-gradient(135deg,rgba(0,0,0,.6) 0 3px,transparent 3px 6px)':''),s.short,s.name,cnt[all.indexOf(id)+1],'Brush paints black pixels as '+s.name+(s.side==='L'?' (hatched)':''),k+1)}).join('')+
    row('none','#fff','—','unassigned black',un,'Brush clears the sub-zone of black pixels (they stay black in the colour zone)',0);
  $$('#sblegend input').forEach(i=>i.onchange=()=>{SB.sub=i.value;sbLegend();sbBrushChip()})}
function sbBrushChip(){
  if(SB.mode!=='edit'||!$('#sbinfo'))return;let el=$('#sbbrushinfo');if(!el){el=document.createElement('span');el.id='sbbrushinfo';$('#sbinfo').appendChild(el)}
  const s=SB.sub&&SB.sub!=='none'?SB.schema.subs[SB.sub]:null;
  el.dataset.tip='The brush paints black pixels with this sub-zone. Pick another on the right, or press its number. Right-click a pixel to pick its sub-zone.';
  el.innerHTML=SB.sub==null?'BRUSH: none picked - choose a sub-zone on the right':'BRUSH <i style="background:'+(s?'rgb('+s.colour+')':'#fff')+'"></i>'+(s?esc(s.name):'unassigned (eraser)')+' · '+SB.bsize+' px';
  $('#sbover').classList.toggle('brush',SB.sub!=null)}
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
  SB.sel.clear();sbHint('Approved '+n+' frame(s)'+(skip?' ('+skip+' already approved or edited were left alone)':'')+'. Undo steps back one frame at a time.');
  sbSetList(SB.list[SB.i])}
function sbSelLikely(){for(const f of SB.list)if(sbStatus(f)==='auto'&&sbConf(f)>=0.7)SB.sel.add(f);sbSelUI();sbHint(SB.sel.size+' LIKELY frame(s) selected. Look them over, then Approve selected.')}
function sbPage(d){const pages=Math.max(1,Math.ceil(SB.list.length/sbPageSize()));SB.page=Math.max(0,Math.min(pages-1,SB.page+d));sbGridDraw();$('#sbgrid').scrollTop=0}
/* ---- open / close ---- */
async function sbOpen(){
  if(!S.tags)return;
  if(!$('#zoomview').hidden)closeZoom();
  if(typeof AM!=='undefined'&&AM.open)amClose();if(typeof CZ!=='undefined'&&CZ.open)czClose();
  if(SB.game!==S.game||!SB.auto){await sbLoad();SB.sel.clear();SB.part='all';SB.page=0}
  SB.open=true;$('#sbview').hidden=false;document.body.classList.add('sb');tip.style.display='none';sbBtn();
  $('#sbview').classList.toggle('sberr',!!SB.err);
  if(SB.err){$('#sbmsg').textContent=SB.err;return}
  $('#sbmsg').textContent='';sbMode('grid');sbHistBtns();
}
function sbClose(){SB.open=false;$('#sbview').hidden=true;document.body.classList.remove('sb');sbBtn();render();updateSide();updHistBtns()}
function sbBtn(){const b=$('#sbbtn');b.textContent=SB.open?'Back to sheet':'Parts';b.classList.toggle('on',SB.open);
  b.dataset.tip=SB.open?'Back to the sheet of frames':'Review the detected parts of the black colour zone (skates, gloves, pads, mask, stick tape, eyes): many frames at once, low-confidence first, click a frame to edit'}
function sbHelp(){modal('<h2>Parts review (sub-zones)</h2><ul>'+
  '<li><b>Multi-frame approval</b> (opens first): pick a part on the right (right skate, left glove, catching glove, blocker, mask, pads, stick tape, eye...). You see that part, highlighted, in many frames at once. Click frames to select them (<kbd>Shift</kbd>+click a range, <kbd>Ctrl</kbd>+<kbd>A</kbd> the page, <b>All LIKELY</b> for confidence 0.7 or more), then <kbd>Enter</kbd> or <b>Approve selected</b>.</li>'+
  '<li><b>Something wrong?</b> Double-click the frame (or select it and press <kbd>E</kbd>) to open the <b>Detail editor</b>: the clean frame beside the sub-zones, large. Pick a sub-zone on the right (or press its number); the <b>BRUSH</b> chip and a square ring at the cursor show what you paint and how wide. Click or drag on black pixels to reassign them; right-click a pixel to pick its sub-zone. Only black pixels change, never the frame. The frame becomes <b>edited</b>. <kbd>E</kbd> or <b>Multi-frame approval</b> goes back to the grid.</li>'+
  '<li>Hue is the part (sky blue = skate, orange = glove, yellow = stick tape, violet = black eye, pink = mask, bluish green = pad). <b>R</b> / <b>L</b> is the <b>player\'s own</b> right and left; left is also hatched. Goalies have catching glove (CG), blocker (BL), mask (M) and pads (RP, LP) instead of gloves. White = black pixels with no sub-zone.</li>'+
  '<li>Frames come <b>lowest confidence first</b>. Confidence: LOW &lt; 0.5, CHECK 0.5 to 0.7, LIKELY 0.7 or more.</li>'+
  '<li>In the editor: <kbd>A</kbd> approve the frame, <kbd>Shift</kbd>+<kbd>A</kbd> approve all in the animation, <kbd>&larr;</kbd> <kbd>&rarr;</kbd> step frames. <kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Y</kbd> undo and redo, <kbd>Esc</kbd> goes back (editor to grid, grid to the sheet), <kbd>Ctrl</kbd>+<kbd>S</kbd> saves <code>data/subzones_&lt;game&gt;.json</code> (detections stay in <code>.auto.json</code>).</li></ul>'+
  '<p><button onclick="$(\'#modal\').hidden=true">Close</button></p>')}
function sbKeyDown(e){
  if(!$('#modal').hidden){if(leaveModalKey(e))return;if(e.key==='Escape')$('#modal').hidden=true;return}
  const k=e.key;
  if(SB.mode==='grid'){
    if((k==='a'||k==='A')&&(e.ctrlKey||e.metaKey)){e.preventDefault();sbSelPage();return}
    if(k==='Enter'){e.preventDefault();sbApproveSel()}
    else if(k==='e'||k==='E'){e.preventDefault();sbMode('edit')}
    else if(k==='PageUp'){e.preventDefault();sbPage(-1)}else if(k==='PageDown'){e.preventDefault();sbPage(1)}
    else if(/^[0-9]$/.test(k)){const ids=sbPartList();SB.part=k==='0'?'all':(ids[+k-1]||SB.part);SB.page=0;SB.sel.clear();sbSetList()}
    else if(k==='Escape'){if(SB.sel.size){SB.sel.clear();sbSelUI()}else requestView('sheet')}
    return}
  if(k==='ArrowLeft'){e.preventDefault();sbGo(-1)}else if(k==='ArrowRight'){e.preventDefault();sbGo(1)}
  else if(k==='a'||k==='A'){e.preventDefault();e.shiftKey?sbApproveAnim():sbApproveFrame()}
  else if(k==='e'||k==='E'){e.preventDefault();sbMode('grid')}
  else if(/^[0-9]$/.test(k)){const f=SB.list[SB.i],ids=f!=null?sbSubsFor(sbClsOf(f)):sbSubs();SB.sub=k==='0'?'none':(ids[+k-1]||SB.sub);sbLegend();sbBrushChip()}
  else if(k==='Escape')sbMode('grid')}
function sbSelPage(){const per=sbPageSize();for(let k=SB.page*per;k<Math.min(SB.list.length,(SB.page+1)*per);k++)SB.sel.add(SB.list[k]);sbSelUI()}
function sbInit(){
  $('#sbbtn').onclick=()=>SB.open?requestView('sheet'):requestView('sb');
  $('#sbmgrid').onclick=()=>sbMode('grid');$('#sbmedit').onclick=()=>sbMode('edit');
  $('#sbprev').onclick=()=>sbGo(-1);$('#sbnext').onclick=()=>sbGo(1);
  $('#sbappr').onclick=sbApproveFrame;$('#sbapprall').onclick=sbApproveAnim;$('#sbreset').onclick=sbReset;
  $('#sborder').onchange=e=>{SB.order=e.target.value;sbSetList(SB.list[SB.i])};
  $('#sbshow').onchange=e=>{SB.show=e.target.value;sbSetList(SB.list[SB.i])};
  $('#sbbsize').onchange=e=>{SB.bsize=+e.target.value;sbBrushChip()};
  $('#sbselall').onclick=sbSelPage;$('#sbsellike').onclick=sbSelLikely;$('#sbselnone').onclick=()=>{SB.sel.clear();sbSelUI()};
  $('#sbapprsel').onclick=sbApproveSel;$('#sbpprev').onclick=()=>sbPage(-1);$('#sbpnext').onclick=()=>sbPage(1);
  $('#sbcell').onchange=e=>{SB.cs=+e.target.value;SB.page=0;sbGridDraw()};
  const g=$('#sbgrid');
  g.addEventListener('click',e=>{const c=e.target.closest('.sbcell');if(c)sbSelect(SB.list[+c.dataset.k],e)});
  g.addEventListener('dblclick',e=>{const c=e.target.closest('.sbcell');if(c)sbMode('edit',SB.list[+c.dataset.k])});
  const o=$('#sbover');o.addEventListener('mousedown',sbPaintStart);addEventListener('mousemove',sbPaintMove);addEventListener('mouseup',sbPaintEnd);
  o.addEventListener('contextmenu',e=>{e.preventDefault();const f=SB.list[SB.i];if(f==null)return;const[x,y]=sbCell(e),fr=S.frames[f];if(x<0||y<0||x>=fr.w||y>=fr.h)return;const k=sbMask(f)[y*fr.w+x];if(k){SB.sub=sbSubs()[k-1];sbLegend();sbBrushChip()}});
  const ring=document.createElement('div');ring.id='sbring';ring.style.cssText='position:fixed;pointer-events:none;border:2px solid #fff;outline:2px solid #000;display:none;z-index:50';document.body.appendChild(ring);
  o.addEventListener('mousemove',e=>{if(SB.sub==null){ring.style.display='none';return}const r=o.getBoundingClientRect(),[x,y]=sbCell(e),s=SB.sc*SB.bsize,off=SB.sc*(SB.bsize-1);
    ring.style.display='block';ring.style.width=s+'px';ring.style.height=s+'px';ring.style.left=(r.left+o.clientLeft+(x*SB.sc-off)*o.clientWidth/o.width-2)+'px';ring.style.top=(r.top+o.clientTop+(y*SB.sc-off)*o.clientHeight/o.height-2)+'px'});
  o.addEventListener('mouseleave',()=>ring.style.display='none');
  addEventListener('resize',()=>SB.open&&sbRedraw());
  $('#sbhelp').onclick=sbHelp;
}
async function sbReload(){SB.auto=null;SB.game=null;if(!SB.open)return;await sbLoad();SB.sel.clear();SB.part='all';$('#sbview').classList.toggle('sberr',!!SB.err);$('#sbmsg').textContent=SB.err||'';if(!SB.err)sbSetList();else sbRedrawEmpty()}
function sbRedrawEmpty(){for(const c of[$('#sbclean'),$('#sbover')])c.width=c.height=1;$('#sbinfo').textContent='';$('#sbgrid').innerHTML='';$('#sbflags').innerHTML='';$('#sblegend').innerHTML='';$('#sbprog').textContent=''}

sbInit();
