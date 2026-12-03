/* Sprite Tagger: 3D skeleton viewer (Views > Skeleton).
   Data: data/skeleton3d_poses.json (scripts/skeleton3d.py): fitted 3D joints per SPF pose, and each SPA as steps of {facing: frame}.
   Flags: data/subzones_<game>.auto.json, entry.skel (outliers, swapped, maybe_swapped, temporal_outliers, err).
   Read only: nothing here changes tags, pixels or sub-zones. */
const SK={ad:null,mode:'fit',data:null,auto:null,appr:null,seq:0,step:0,dir:4,play:null,yaw:null,pitch:20,drag:null,speed:6,show:{bones:1,parts:1,flags:1}};
const SK_DIRS=['N','NE','E','SE','S','SW','W','NW'];
// Okabe-Ito colour-blind-safe set: player's right = sky blue, left = orange, centre = yellow/white. No red or green.
const SK_COL={R:'#56B4E9',L:'#E69F00',C:'#F0E442',head:'#FFFFFF',bone:'#C8CDD6',off:'#CC79A7',swap:'#FFFFFF',maybe:'#F0E442'};
const SK_ALIAS={hand_R:'glove_R',hand_L:'glove_L',blocker:'glove_R',catcher:'glove_L'};
function skSide(j){return /_R$/.test(j)?'R':/_L$/.test(j)?'L':(j==='helmet'||j==='mask'||j==='face')?'head':'C'}
function skBase(j){return j.replace(/_[RL]$/,'')}
function skProj(X,d,s){const t=d*Math.PI/4,c=Math.cos(t),n=Math.sin(t);return [X[0]*c+X[1]*n,-X[2]-s*(-X[0]*n+X[1]*c)]}
function skEntry(f){const a=SK.appr&&SK.appr.frames&&SK.appr.frames[f];const e=SK.auto&&SK.auto.frames&&SK.auto.frames[f];return {e,px:(a&&a.px)||(e&&e.px)||{},approved:!!a}}
function skCentroids(f){const fr=S.frames[f];if(!fr)return {};const out={},{px}=skEntry(f);
  for(const[sub,runs]of Object.entries(px)){const j=SK_ALIAS[sub]||sub;let sx=0,sy=0,n=0;
    for(const[st,ln]of runs)for(let i=st;i<st+ln;i++){sx+=i%fr.w;sy+=Math.floor(i/fr.w);n++}
    if(n)out[j]=[sx/n+.5,sy/n+.5]}
  return out}
function skFlags(f){const {e,approved}=skEntry(f);const k=(e&&e.skel)||{};const m={};
  const add=(list,t)=>{for(const p of list||[]){(m[p]=m[p]||new Set()).add(t)}};
  add(k.outliers,'off');add(k.temporal_outliers,'jump');add(k.swapped,'swap');add(k.maybe_swapped,'maybe');
  return {m,approved,err:k.err||{},sugg:(e&&e.suggest)||{}}}
function skFlagOf(fl,j){const out=new Set();for(const[p,ts]of Object.entries(fl.m)){if(p===j||p===skBase(j))ts.forEach(t=>out.add(t))}return out}
async function skLoad(){
  const g=S.game.toLowerCase();
  if(!SK.data)SK.data=await getJSON('data/skeleton3d_poses.json').catch(()=>null);
  if(!SK.ad)SK.ad=await getJSON('data/skeleton_avgdir.json').catch(()=>null);
  SK.auto=await getJSON('data/subzones_'+g+'.auto.json').catch(()=>null);
  SK.appr=await getJSON('data/subzones_'+g+'.json').catch(()=>null);
  SK.seq=0;SK.step=0;SK.yaw=null}
function skG(){return SK.data&&SK.data.games[S.game]}
function skSeqs(){const G=skG();return G?G.seqs:[]}
function skCur(){const q=skSeqs()[SK.seq];if(!q)return null;const st=q.steps[SK.step%q.steps.length];
  const f=st.frames[SK.dir];const X=st.pose&&skG().poses[st.pose];return {q,st,f,X}}
async function skOpen(){
  stopSkPlay();await skLoad();
  if(!skG()){modal('<h2>Skeleton viewer</h2><p>No skeleton data for '+S.game+'. Run <code>python scripts/skeleton3d.py</code>.</p>');return}
  $('#modalbox').classList.add('skbox');
  const opts=skSeqs().map((q,i)=>'<option value="'+i+'">'+q.spa+(q.spa_id&&q.spa_id!==q.spa?' ['+q.spa_id+']':'')+' ('+q.spf+', '+q.steps.length+' steps)</option>').join('');
  modal('<h2>Skeleton viewer, '+S.game+'</h2>'+
   '<div class="skbar"><label>Animation <select id="skseq">'+opts+'</select></label>'+
   '<span class="skgrp"><button id="skprev" data-tip="Previous step (,)">&#9664; Step</button><button id="skplay" data-tip="Play / pause (space)">Play</button><button id="sknext" data-tip="Next step (.)">Step &#9654;</button>'+
   '<label>Speed <input id="skspeed" type="range" min="1" max="15" value="'+SK.speed+'"></label></span></div>'+
   '<div class="skbar"><span class="skgrp" id="skdirs"><b>Facing</b><button id="skrl" data-ico-lock data-tip="Turn left (Q)">&#10226; Left</button>'+SK_DIRS.map((d,i)=>'<button data-d="'+i+'">'+d+'</button>').join('')+'<button id="skrr" data-ico-lock data-tip="Turn right (E)">Right &#10227;</button></span>'+
   '<span class="skgrp"><label>Skeleton <select id="skmode"><option value="fit">3D fit</option><option value="avg">Average (diamonds)</option><option value="dir">Per direction (triangles)</option><option value="both">Both</option></select></label><label><input type="checkbox" id="skb" checked> Bones</label><label><input type="checkbox" id="skp" checked> Detected parts</label><label><input type="checkbox" id="skf" checked> Flags</label></span></div>'+
   '<div class="skmain"><div><canvas id="skcv" width="460" height="460"></canvas><div id="skcap" class="skcap"></div></div>'+
   '<div class="skside"><canvas id="sk3d" width="300" height="300" data-tip="Drag to rotate the 3D pose"></canvas><div class="skcap">3D pose: drag to rotate. <button id="sk3dreset">Match facing</button></div>'+
   '<div id="sklegend" class="sklegend"></div><div id="skinfo" class="skinfo"></div></div></div>');
  $('#skseq').onchange=e=>{SK.seq=+e.target.value;SK.step=0;skDraw()};
  $('#skprev').onclick=()=>skStep(-1);$('#sknext').onclick=()=>skStep(1);$('#skplay').onclick=skToggle;
  $('#skspeed').oninput=e=>{SK.speed=+e.target.value;if(SK.play){stopSkPlay();skToggle()}};
  $$('#skdirs [data-d]').forEach(b=>b.onclick=()=>{SK.dir=+b.dataset.d;SK.yaw=null;skDraw()});
  $('#skrl').onclick=()=>skTurn(-1);$('#skrr').onclick=()=>skTurn(1);
  $('#skmode').value=SK.mode;$('#skmode').onchange=e=>{SK.mode=e.target.value;skDraw()};
  $('#skb').onchange=e=>{SK.show.bones=e.target.checked;skDraw()};$('#skp').onchange=e=>{SK.show.parts=e.target.checked;skDraw()};$('#skf').onchange=e=>{SK.show.flags=e.target.checked;skDraw()};
  $('#sk3dreset').onclick=()=>{SK.yaw=null;SK.pitch=20;skDraw()};
  const c3=$('#sk3d');c3.onpointerdown=e=>{SK.drag=[e.clientX,e.clientY,SK.yaw==null?SK.dir*45:SK.yaw,SK.pitch];c3.setPointerCapture(e.pointerId)};
  c3.onpointermove=e=>{if(!SK.drag)return;SK.yaw=SK.drag[2]-(e.clientX-SK.drag[0])*.8;SK.pitch=Math.max(-80,Math.min(89,SK.drag[3]+(e.clientY-SK.drag[1])*.6));skDraw3d()};
  c3.onpointerup=()=>SK.drag=null;
  $('#sklegend').innerHTML=skLegend();
  const obs=new MutationObserver(()=>{if($('#modal').hidden){stopSkPlay();$('#modalbox').classList.remove('skbox');obs.disconnect()}});obs.observe($('#modal'),{attributes:true});
  skDraw()}
function skLegend(){const sw=(c,t)=>'<span><i style="background:'+c+';border-radius:50%"></i>'+t+'</span>';
  const fl=(st,b,t)=>'<span class="w"><i class="ring" style="border-color:'+st+'"></i><b>'+b+'</b>&nbsp;'+t+'</span>';
  return sw(SK_COL.R,"player's right")+sw(SK_COL.L,"player's left")+sw(SK_COL.C,'centre')+sw(SK_COL.head,'head')+
   '<span class="w">&#9670; average skeleton (white dashed) &nbsp; &#9650; per-direction (yellow)</span><span class="w"><i class="sq"></i>square = detected part; circle = body joint (on its part)</span>'+
   '<span class="w"><i class="sq" style="background:#F0E442;width:12px;height:12px"></i>filled yellow square K / H / T = visible stick knob, heel, tip (on a stick pixel)</span>'+
   '<span class="w"><i class="sq" style="background:transparent;border:2px solid #F0E442;width:12px;height:12px"></i>hollow K / H / T = occluded / inferred (under the body, on the stick line)</span>'+
   fl(SK_COL.off+'" data-x="','off','far from the 3D pose')+fl(SK_COL.swap,'swap','left/right swapped to fit')+
   fl(SK_COL.maybe+';border-style:dashed','swap?','may be swapped (not changed)')+fl(SK_COL.off+';border-style:dotted','jump','moves too far between steps')}
function skStep(k){const q=skSeqs()[SK.seq];if(!q)return;SK.step=(SK.step+k+q.steps.length)%q.steps.length;skDraw()}
function skTurn(k){SK.dir=(SK.dir+k+8)%8;SK.yaw=null;skDraw()}
function skToggle(){if(SK.play){stopSkPlay();return}SK.play=setInterval(()=>skStep(1),1000/SK.speed);$('#skplay').textContent='Pause'}
function stopSkPlay(){if(SK.play){clearInterval(SK.play);SK.play=null}const b=$('#skplay');if(b)b.textContent='Play'}
function skDraw(){const cur=skCur();if(!cur||!$('#skcv'))return;
  $$('#skdirs [data-d]').forEach(b=>b.classList.toggle('on',+b.dataset.d===SK.dir));
  const cv=$('#skcv'),ctx=cv.getContext('2d');ctx.fillStyle='#14181f';ctx.fillRect(0,0,cv.width,cv.height);ctx.imageSmoothingEnabled=false;
  const {q,f,X}=cur,s=SK.data.squash,fr=f!=null&&S.frames[f];let info='';
  ctx.font='bold 18px system-ui,sans-serif';
  if(!fr){ctx.fillStyle='#ddd';ctx.fillText(f==null?'No frame for this facing in this step':'Frame #'+f+' is not in '+S.game,20,40);skCap(q,f,null);skDraw3d();$('#skinfo').innerHTML='';return}
  const o=S.origins[+f]||[fr.w/2,fr.h];const sc=Math.max(2,Math.min(8,Math.floor(Math.min((cv.width-40)/fr.w,(cv.height-40)/fr.h))));
  const ox=Math.round((cv.width-fr.w*sc)/2),oy=Math.round((cv.height-fr.h*sc)/2);
  const tmp=document.createElement('canvas');drawFrame(tmp,f,1);ctx.drawImage(tmp,ox,oy,fr.w*sc,fr.h*sc);
  const P=([x,y])=>[ox+x*sc,oy+y*sc];
  const det=skCentroids(f),fl=skFlags(f);
  const skel=(SK.auto&&SK.auto.frames&&SK.auto.frames[f]&&SK.auto.frames[f].skel)||{};
  const pred={};
  if(skel.pred){for(const[j,v]of Object.entries(skel.pred))pred[j]=v.slice()}
  else if(X){for(const[j,v]of Object.entries(X)){const[u,w]=skProj(v,SK.dir,s);const p=[u+o[0],w+o[1]];if(det[j]||/^stick_/.test(j))pred[j]=det[j]||p}}
  const STICK={stick_knob:'K',stick_heel:'H',stick_tip:'T'};
  const AD=SK.mode!=='fit'&&SK.ad&&SK.ad.games[S.game]&&SK.ad.games[S.game][f];
  if(SK.mode!=='fit')for(const j of Object.keys(pred))delete pred[j];
  if(AD){const shape=(x,y,k,c)=>{ctx.beginPath();if(k==='a'){ctx.moveTo(x,y-9);ctx.lineTo(x+9,y);ctx.lineTo(x,y+9);ctx.lineTo(x-9,y)}else{ctx.moveTo(x,y-9);ctx.lineTo(x+9,y+8);ctx.lineTo(x-9,y+8)}ctx.closePath();ctx.fillStyle='#000';ctx.fill();ctx.lineWidth=3;ctx.strokeStyle=c;ctx.stroke()};
    for(const k of ['a','d']){if(k==='a'&&SK.mode==='dir'||k==='d'&&SK.mode==='avg')continue;
      const Q={};for(const[j,r]of Object.entries(AD))if(r[k])Q[j]=P(r[k]);
      if(SK.show.bones){ctx.lineWidth=k==='a'?3:2;ctx.strokeStyle=k==='a'?'#FFFFFF':'#F0E442';ctx.setLineDash(k==='a'?[7,5]:[]);for(const[a,b]of SK.data.bones)if(Q[a]&&Q[b]){ctx.beginPath();ctx.moveTo(Q[a][0],Q[a][1]);ctx.lineTo(Q[b][0],Q[b][1]);ctx.stroke()}ctx.setLineDash([])}
      for(const[j,q]of Object.entries(Q))shape(q[0],q[1],k,SK_COL[skSide(j)])}}
  if(SK.show.bones&&X){ctx.lineWidth=3;ctx.strokeStyle=SK_COL.bone;ctx.globalAlpha=.9;
    for(const[a,b]of SK.data.bones)if(pred[a]&&pred[b]){const[x1,y1]=P(pred[a]),[x2,y2]=P(pred[b]);ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}ctx.globalAlpha=1}
  if(SK.show.parts)for(const[j,p]of Object.entries(det)){const[x,y]=P(p),c=SK_COL[skSide(j)];ctx.fillStyle=c;ctx.strokeStyle='#000';ctx.lineWidth=2;ctx.fillRect(x-5,y-5,10,10);ctx.strokeRect(x-5,y-5,10,10);
    if(pred[j]){const[px2,py2]=P(pred[j]);ctx.strokeStyle=c;ctx.lineWidth=1.5;ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(px2,py2);ctx.stroke();ctx.setLineDash([])}}
  ctx.font='bold 13px system-ui,sans-serif';
  const occ=new Set((skel.stick&&skel.stick.occluded)||[]);
  for(const[j,p]of Object.entries(pred)){const[x,y]=P(p);
    if(STICK[j]){const hidden=occ.has(j.replace('stick_',''));
      ctx.strokeStyle='#000';ctx.lineWidth=2;ctx.fillStyle='#F0E442';
      if(hidden){ctx.strokeRect(x-8,y-8,16,16);ctx.strokeStyle='#F0E442';ctx.lineWidth=3;ctx.strokeRect(x-6,y-6,12,12)}
      else{ctx.fillRect(x-8,y-8,16,16);ctx.strokeRect(x-8,y-8,16,16)}
      ctx.fillStyle=hidden?'#F0E442':'#000';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(STICK[j],x,y);ctx.textAlign='start';ctx.textBaseline='alphabetic';continue}
    const c=SK_COL[skSide(j)];ctx.beginPath();ctx.arc(x,y,7,0,7);ctx.fillStyle='#000';ctx.fill();ctx.lineWidth=3;ctx.strokeStyle=c;ctx.stroke()}
  const marks=[];
  if(SK.show.flags){for(const j of new Set([...Object.keys(det),...Object.keys(pred)])){const ts=skFlagOf(fl,j);if(!ts.size)continue;const p=det[j]||pred[j];const[x,y]=P(p);
      for(const t of ts){ctx.lineWidth=4;ctx.strokeStyle=t==='off'||t==='jump'?SK_COL.off:t==='swap'?SK_COL.swap:SK_COL.maybe;ctx.setLineDash(t==='maybe'?[6,4]:t==='jump'?[2,4]:[]);
        ctx.beginPath();ctx.arc(x,y,t==='swap'?17:14,0,7);ctx.stroke();ctx.setLineDash([])}
      const lab=[...ts].map(t=>t==='maybe'?'swap?':t).join(' ');marks.push([x,y,lab+' '+j])}
    ctx.font='bold 16px system-ui,sans-serif';ctx.lineWidth=4;ctx.lineJoin='round';
    const used=[];marks.sort((a,b)=>a[1]-b[1]);
    for(const[x,y,t]of marks){const w=ctx.measureText(t).width;let tx=x+20;if(tx+w>cv.width-4)tx=x-20-w;let ty=y-8;
      for(let k=0;k<20&&used.some(r=>tx<r[0]+r[2]&&tx+w>r[0]&&ty-15<r[1]+4&&ty+4>r[1]-15);k++)ty+=19;
      used.push([tx,ty,w]);ctx.strokeStyle='#000';ctx.strokeText(t,tx,ty);ctx.fillStyle='#fff';ctx.fillText(t,tx,ty)}}
  skCap(q,f,fl);
  const rows=[];if(AD){const cc={};for(const r of Object.values(AD))cc[r.c]=(cc[r.c]||0)+1;const nm={ok:'matches both',hand_drawn_dir:'hand-drawn (fits its facing)',hand_drawn_both:'hand-drawn variation',detection_error:'maybe detection error',detection_error_weak:'maybe detection error (weak)',unresolved:'no per-direction skeleton'};rows.push('<li>average vs per-direction: '+Object.entries(cc).map(([k,v])=>v+' '+(nm[k]||k)).join(', ')+'</li>')}const e2=fl.err;
  for(const[p,ts]of Object.entries(fl.m))rows.push('<li><b>'+[...ts].map(t=>t==='maybe'?'may be swapped':t==='off'?'off the 3D pose':t==='jump'?'jumps in time':'swapped to fit').join(', ')+'</b>: '+p+(e2[p]!=null?' ('+(+e2[p]).toFixed(1)+' px)':'')+'</li>');
  for(const[p,sg]of Object.entries(fl.sugg))rows.push('<li>suggestion: '+p+' &mdash; '+sg.why+'</li>');
  $('#skinfo').innerHTML=(fl.approved?'<p><b>Approved frame</b>: shown with your sub-zones; never changed by the skeleton.</p>':'')+(rows.length?'<ul>'+rows.join('')+'</ul>':'<p>No skeleton flags on this frame.</p>');
  skDraw3d()}
function skCap(q,f,fl){const n=q.steps.length;$('#skcap').innerHTML='<b>'+q.spa+'</b> step '+(SK.step%n+1)+' / '+n+' &middot; facing <b>'+SK_DIRS[SK.dir]+'</b>'+(f!=null?' &middot; frame <b>#'+f+'</b>':'')+(fl&&Object.keys(fl.m).length?' &middot; <span class="skwarn">'+Object.keys(fl.m).length+' flagged</span>':'')}
function skDraw3d(){const cv=$('#sk3d');if(!cv)return;const ctx=cv.getContext('2d');ctx.fillStyle='#14181f';ctx.fillRect(0,0,cv.width,cv.height);
  const cur=skCur();if(!cur||!cur.X)return;const X=cur.X;
  const yaw=(SK.yaw==null?SK.dir*45:SK.yaw)*Math.PI/180,pt=SK.pitch*Math.PI/180;
  // camera turned like the sprite facing: same screen x as the sprite; pitch tilts the view down onto the ice.
  const pr=v=>{const c=Math.cos(yaw),n=Math.sin(yaw);const x=v[0]*c+v[1]*n,dep=-v[0]*n+v[1]*c;return [x,-v[2]*Math.cos(pt)-dep*Math.sin(pt),dep*Math.cos(pt)-v[2]*Math.sin(pt)]};
  const vals=Object.values(X);let zmax=Math.max(...vals.map(v=>v[2]),30);const sc=(cv.height-60)/Math.max(40,zmax+10);
  const cx=cv.width/2,cy=cv.height-40;const S2=v=>{const p=pr(v);return [cx+p[0]*sc,cy+p[1]*sc,p[2]]};
  ctx.strokeStyle='#39404c';ctx.lineWidth=1;for(let i=-2;i<=2;i++){let a=S2([i*10,-20,0]),b=S2([i*10,20,0]);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();a=S2([-20,i*10,0]);b=S2([20,i*10,0]);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke()}
  const a0=S2([0,0,0]),a1=S2([0,16,0]);ctx.strokeStyle='#F0E442';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(a0[0],a0[1]);ctx.lineTo(a1[0],a1[1]);ctx.stroke();ctx.fillStyle='#F0E442';ctx.font='bold 13px system-ui,sans-serif';ctx.fillText('forward',a1[0]+4,a1[1]);
  const P={};for(const[j,v]of Object.entries(X))P[j]=S2(v);
  ctx.lineWidth=3;ctx.strokeStyle=SK_COL.bone;for(const[a,b]of SK.data.bones)if(P[a]&&P[b]){ctx.beginPath();ctx.moveTo(P[a][0],P[a][1]);ctx.lineTo(P[b][0],P[b][1]);ctx.stroke()}
  const fl=cur.f!=null?skFlags(cur.f):{m:{}};
  for(const[j,p]of Object.entries(P).sort((a,b)=>b[1][2]-a[1][2])){ctx.beginPath();ctx.arc(p[0],p[1],6,0,7);ctx.fillStyle=SK_COL[skSide(j)];ctx.fill();ctx.lineWidth=1.5;ctx.strokeStyle='#000';ctx.stroke();
    const ts=skFlagOf(fl,j);if(ts.size){ctx.lineWidth=3;ctx.strokeStyle=ts.has('off')||ts.has('jump')?SK_COL.off:ts.has('swap')?SK_COL.swap:SK_COL.maybe;ctx.setLineDash(ts.has('maybe')&&!ts.has('off')?[5,3]:[]);ctx.beginPath();ctx.arc(p[0],p[1],11,0,7);ctx.stroke();ctx.setLineDash([])}}
  ctx.fillStyle='#ddd';ctx.font='bold 14px system-ui,sans-serif';ctx.fillText('view yaw '+Math.round(((SK.yaw==null?SK.dir*45:SK.yaw)%360+360)%360)+'\u00b0, tilt '+Math.round(SK.pitch)+'\u00b0',10,20)}
function skKey(e){if(!$('#skcv')||$('#modal').hidden)return false;
  if(e.key===' '){e.preventDefault();skToggle();return true}if(e.key===','||e.key==='ArrowLeft'){skStep(-1);return true}if(e.key==='.'||e.key==='ArrowRight'){skStep(1);return true}
  if(e.key==='q'||e.key==='Q'){skTurn(-1);return true}if(e.key==='e'||e.key==='E'){skTurn(1);return true}return false}
document.addEventListener('keydown',e=>{if(skKey(e))e.stopImmediatePropagation()},true);
$('#skbtn').onclick=skOpen;
