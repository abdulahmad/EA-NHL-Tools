/* Sprite Tagger: 3D model viewer (Views > Model). 95 PC skater meshes playing every 95 PC SPA.
   Data: data/model_old_95pc.json. Shape is the Nov 2026 template. The 18 fitted sprites share one
   root pitch per animation step (scripts/fit_joints95.py). Goalies still have no mesh.
   Read only: nothing here changes tags, pixels or sub-zones. */
const MV={data:null,spa:0,dir:4,i:0,play:null,yaw:null,drag:null,speed:1,big:true,sprite:true,acc:0,last:0};
const MV_DIRS=['N','NE','E','SE','S','SW','W','NW'];
// Abdul's 95 PC guide palette (abdul_palette_complete.act via zones/pc95.json), medium shade per part: helmet 190, face 134,
// jersey 166, sleeve 157, glove/skate 0, pants 180, socks 182, stick 136 (scripts/model3d_img.py palcol). Class order = tmpl.CL.
const MV_COLS=[[255,255,0],[224,128,128],[185,185,255],[230,0,0],[0,0,0],[255,0,255],[240,240,195],[0,0,0],[192,96,96]];
const MV_NAME=['helmet','face','jersey','sleeve','glove','pants','socks','skate','stick'];
const v3={unit:a=>{const n=Math.hypot(a[0],a[1],a[2]);return n>1e-9?[a[0]/n,a[1]/n,a[2]/n]:a}};
function mvRender(ctx,pts,yaw,sq,scale,cx,cy,W,H){const t=yaw*Math.PI/180,c=Math.cos(t),n=Math.sin(t),ph=Math.asin(Math.min(.99,sq));
  const tw=[n*Math.cos(ph),-c*Math.cos(ph),Math.sin(ph)],L=v3.unit([.25*c+.6*tw[0],.25*n+.6*tw[1],.85+.6*tw[2]]);
  const img=ctx.createImageData(W,H),z=new Float32Array(W*H).fill(1e9),d=img.data;
  for(let i=0;i<d.length;i+=4){d[i]=150;d[i+1]=160;d[i+2]=170;d[i+3]=255}
  for(const q of pts){const w=-q[0]*n+q[1]*c,x=q[0]*c+q[1]*n,y=-q[2]-sq*w,dep=w-sq*q[2];
    const px=Math.floor(x*scale+cx),py=Math.floor(y*scale+cy),sp=scale>1?4:1;if(px<0||py<0||px>=W-1||py>=H-1)continue;
    let col,sh=1;
    if(q.length>=10&&MV.data&&MV.data.palette){const st=q[9]|0,idx=st<=0?q[6]:st>=2?q[8]:q[7];col=MV.data.palette[idx]||[0,0,0]}
    else if(q.length>=9&&MV.data&&MV.data.palette){const up=q[5],idx=up>0.35?q[6]:up<-0.35?q[8]:q[7];col=MV.data.palette[idx]||[0,0,0]}
    else{sh=.45+.55*Math.max(0,q[3]*L[0]+q[4]*L[1]+q[5]*L[2]);col=MV_COLS[q[6]|0]||[255,0,255]}
    for(let a=0;a<sp;a++)for(let b=0;b<sp;b++){const k=(py+a)*W+px+b;if(dep>=z[k])continue;z[k]=dep;d[k*4]=Math.min(255,col[0]*sh);d[k*4+1]=Math.min(255,col[1]*sh);d[k*4+2]=Math.min(255,col[2]*sh)}}
  return img}
async function mvOpen(){mvStop();if(!MV.data)MV.data=await getJSON('data/model_old_95pc.json').catch(()=>null);
  if(!MV.data){modal('<h2>Model viewer</h2><p>No model data. Run <code>python scripts/model_old_export.py</code>.</p>');return}
  $('#modalbox').classList.add('skbox');const D=MV.data;
  const opts=D.spas.map((q,i)=>'<option value="'+i+'">'+q.name+(q.id!==q.name?' ['+q.id+']':'')+' ('+(q.spf||'?')+', '+(q.modelled?'model on '+q.modelled+' frames':'no model')+')</option>').join('');
  modal('<h2>Model viewer, 95 PC</h2>'+
   '<div class="skbar"><label data-tip="Every 95 PC SPA, by its SPAtab name (NHL9XStudio names). The mesh exists for 18 sprites only; other frames and goalies show no model">Animation <select id="mvspa">'+opts+'</select></label>'+
   '<span class="skgrp"><button id="mvprev" data-tip="Previous frame (,)">&#9664; Frame</button><button id="mvplay" data-tip="Play / pause with the SPA frame times (space)">Play</button><button id="mvnext" data-tip="Next frame (.)">Frame &#9654;</button>'+
   '<label data-tip="Playback speed. 1x = the SPA times at 60 ticks a second">Speed <select id="mvspeed"><option value="0.25">0.25x</option><option value="0.5">0.5x</option><option value="1" selected>1x</option><option value="2">2x</option></select></label></span></div>'+
   '<div class="skbar"><span class="skgrp" id="mvdirs"><b>Facing</b><button id="mvrl" data-ico-lock data-tip="Turn left (Q)">&#10226; Left</button>'+MV_DIRS.map((d,i)=>'<button data-d="'+i+'" data-tip="Play the '+d+' frames of this SPA, model seen at that facing">'+d+'</button>').join('')+'<button id="mvrr" data-ico-lock data-tip="Turn right (E)">Right &#10227;</button></span>'+
   '<span class="skgrp"><label data-tip="Large and smooth, or at the sprite\'s own pixel size (blown up)"><input type="checkbox" id="mvbig" '+(MV.big?'checked':'')+'> Large</label><label data-tip="Show the game sprite of this frame beside the model"><input type="checkbox" id="mvspr" '+(MV.sprite?'checked':'')+'> Sprite</label></span></div>'+
   '<div class="skmain"><div><canvas id="mvcv" width="460" height="460" data-tip="Drag to turn the model. Match facing puts it back"></canvas><div id="mvcap" class="skcap"></div></div>'+
   '<div class="skside"><canvas id="mvspc" width="300" height="300" data-tip="The game sprite of this frame (needs Game = 95 PC)"></canvas><div class="skcap"><button id="mvreset" data-tip="Turn the model back to the chosen facing">Match facing</button></div>'+
   '<div id="mvlegend" class="sklegend"></div><div id="mvinfo" class="skinfo"></div></div></div>');
  $('#mvspa').value=MV.spa;$('#mvspa').onchange=e=>{MV.spa=+e.target.value;MV.i=0;MV.acc=0;mvDraw()};
  $('#mvprev').onclick=()=>mvStep(-1);$('#mvnext').onclick=()=>mvStep(1);$('#mvplay').onclick=mvToggle;$('#mvspeed').onchange=e=>MV.speed=+e.target.value;
  $$('#mvdirs [data-d]').forEach(b=>b.onclick=()=>{MV.dir=+b.dataset.d;MV.yaw=null;MV.i=0;mvDraw()});
  $('#mvrl').onclick=()=>mvTurn(-1);$('#mvrr').onclick=()=>mvTurn(1);$('#mvreset').onclick=()=>{MV.yaw=null;mvDraw()};
  $('#mvbig').onchange=e=>{MV.big=e.target.checked;mvDraw()};$('#mvspr').onchange=e=>{MV.sprite=e.target.checked;mvDraw()};
  const cv=$('#mvcv');cv.onpointerdown=e=>{MV.drag=[e.clientX,MV.yaw==null?MV.dir*45:MV.yaw];cv.setPointerCapture(e.pointerId)};
  cv.onpointermove=e=>{if(!MV.drag)return;MV.yaw=MV.drag[1]-(e.clientX-MV.drag[0])*.8;mvDraw()};cv.onpointerup=()=>MV.drag=null;
  const leg=MV.data.legend||MV_NAME.map((t,k)=>({name:t,rgb:MV_COLS[k]}));
  $('#mvlegend').innerHTML=leg.map(t=>'<span><i style="background:rgb('+t.rgb+');border:1px solid #888"></i>'+t.name+'</span>').join('');
  const obs=new MutationObserver(()=>{if($('#modal').hidden){mvStop();$('#modalbox').classList.remove('skbox');obs.disconnect()}});obs.observe($('#modal'),{attributes:true});
  mvDraw()}
function mvSeq(){const q=MV.data.spas[MV.spa];const d=q.dirs[MV.dir]||q.dirs[String(MV.dir)]||Object.values(q.dirs)[0];return {q,f:d?d.f:[],t:d?d.t:[]}}
function mvStep(k){const s=mvSeq();if(!s.f.length)return;MV.i=(MV.i+k+s.f.length)%s.f.length;MV.acc=0;mvDraw()}
function mvTurn(k){MV.dir=(MV.dir+k+8)%8;MV.yaw=null;MV.i=0;mvDraw()}
function mvToggle(){if(MV.play){mvStop();return}MV.last=performance.now();MV.acc=0;
  const tick=now=>{if(!MV.play)return;const s=mvSeq();MV.acc+=(now-MV.last)/1000*60*MV.speed;MV.last=now;
    const dur=Math.max(1,Math.abs(s.t[MV.i]||10));if(MV.acc>=dur){MV.acc-=dur;MV.i=(MV.i+1)%Math.max(1,s.f.length);mvDraw()}MV.play=requestAnimationFrame(tick)};
  MV.play=requestAnimationFrame(tick);$('#mvplay').textContent='Pause'}
function mvStop(){if(MV.play){cancelAnimationFrame(MV.play);MV.play=null}const b=$('#mvplay');if(b)b.textContent='Play'}
function mvDraw(){const cv=$('#mvcv');if(!cv)return;const D=MV.data,ctx=cv.getContext('2d');$$('#mvdirs [data-d]').forEach(b=>b.classList.toggle('on',+b.dataset.d===MV.dir));
  const {q,f,t}=mvSeq();const fr=f[MV.i];const yaw=MV.yaw==null?MV.dir*45:MV.yaw;
  ctx.fillStyle='#14181f';ctx.fillRect(0,0,cv.width,cv.height);ctx.font='bold 18px system-ui,sans-serif';ctx.fillStyle='#ddd';
  let info='';
  const pts=fr!=null&&D.models[String(fr)];
  if(!pts){ctx.fillText('No model for this frame',20,40);info='<p>'+q.name+' frame #'+fr+': the mesh covers 18 sprites only (glide, standing controls, falls). Other frames, goalies, refs and the rest show no model.</p>'}
  else{const big=MV.big,scale=big?8:1,W=big?cv.width:52,H=big?cv.height:52;
    const img=mvRender(ctx,pts,yaw,D.squash,scale,W/2,H-(big?130:6),W,H);
    if(big)ctx.putImageData(img,0,0);else{const o=document.createElement('canvas');o.width=W;o.height=H;o.getContext('2d').putImageData(img,0,0);ctx.imageSmoothingEnabled=false;ctx.drawImage(o,(cv.width-W*8)/2,(cv.height-H*8)/2,W*8,H*8)}
    ctx.fillStyle='#ddd';ctx.font='bold 14px system-ui,sans-serif';ctx.fillText('95 PC, view '+Math.round((yaw%360+360)%360)+'\u00b0',10,20);
    info='<p>Pose fitted to this sprite (facing '+MV_DIRS[D.fit_facing[String(fr)]]+'); turn it to see it from other sides.</p>'}
  $('#mvcap').innerHTML='<b>'+q.name+'</b>'+(q.id!==q.name?' ['+q.id+']':'')+' frame '+(MV.i+1)+' / '+f.length+(fr!=null?' &middot; #'+fr:'')+' &middot; '+(t[MV.i]!=null?Math.abs(t[MV.i])+' ticks':'')+' &middot; facing <b>'+MV_DIRS[MV.dir]+'</b>';
  $('#mvinfo').innerHTML=info;
  const sc=$('#mvspc'),sx=sc.getContext('2d');sx.fillStyle='#14181f';sx.fillRect(0,0,sc.width,sc.height);
  if(MV.sprite&&fr!=null){if(S.game!=='95PC'||!S.frames[fr]){sx.fillStyle='#ddd';sx.font='bold 15px system-ui,sans-serif';sx.fillText('Set Game to 95 PC to see the sprite',10,30)}
    else{const F=S.frames[fr],k=Math.max(2,Math.min(8,Math.floor(Math.min((sc.width-20)/F.w,(sc.height-20)/F.h))));const tmp=document.createElement('canvas');drawFrame(tmp,fr,1);sx.imageSmoothingEnabled=false;sx.drawImage(tmp,(sc.width-F.w*k)/2,(sc.height-F.h*k)/2,F.w*k,F.h*k)}}}
function mvKey(e){if(!$('#mvcv')||$('#modal').hidden)return false;
  if(e.key===' '){e.preventDefault();mvToggle();return true}if(e.key===','||e.key==='ArrowLeft'){mvStep(-1);return true}if(e.key==='.'||e.key==='ArrowRight'){mvStep(1);return true}
  if(e.key==='q'||e.key==='Q'){mvTurn(-1);return true}if(e.key==='e'||e.key==='E'){mvTurn(1);return true}return false}
document.addEventListener('keydown',e=>{if(mvKey(e))e.stopImmediatePropagation()},true);
$('#mvbtn').onclick=mvOpen;
