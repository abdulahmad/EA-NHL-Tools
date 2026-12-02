/* ---------- Animation Map: link animations (SPA) and frame groups (SPF) across 93G, 94G, 94S and 95 PC ----------
   Explicit links are stored as edges in data/anim_map.json. Equivalence classes are computed with union-find over
   the approved edges, so 93G-94G plus 94G-95PC makes 93G and 95 PC "inferred" (with the chain). Removing an edge
   recomputes the classes. SPA links suggest SPF and frame links (by sequence order per direction); SPF links
   suggest SPA links (when all or most of their groups link). Computed suggestions are not stored; auto guesses (scripts/build_anim_guesses.py) are stored as state suggested; dismissing one
   stores a "rejected" edge so it stays dismissed. Abdul's "93S" means 93G here: the 93S set was dropped. */
const AM_GAMES={
  '93G':{anims:'data/anims_93g.json',frames:'frames/93g.anim.frames.json',zones:'zones/genesis94.json',origins:'data/origins_93g.json',label:'93G',
         note:'93G exclusives plus the 93G animation tables (every 93G frame is loaded for the previews). Abdul\'s "93S" means this set: 93S was dropped.'},
  '94G':{anims:'data/anims_94g.json',frames:'frames/94g.frames.json',zones:'zones/genesis94.json',origins:'data/origins_94g.json',label:'94G',note:'NHL 94 Genesis'},
  '94S':{anims:'data/anims_94s.json',frames:'frames/94s.anim.frames.json',zones:'zones/snes94.json',origins:'data/origins_94s.json',label:'94S',note:'NHL 94 SNES (every frame loaded for the previews)'},
  '95PC':{anims:'data/anims_95pc.json',frames:'frames/95pc.frames.json',zones:'zones/pc95.json',origins:'data/origins_95pc.json',exclusives:'data/95pc.exclusives.json',label:'95 PC',note:'NHL 95 PC (frames from 0; loose-frame list respects the exclusives filter)'}};
const AM_ORDER=['94G','93G','94S','95PC'];
const AM_FILE='anim_map.json';
const AM_FMT=1;
const AM_ABOUT='Animation Map for the Sprite Tagger. links: explicit links between two nodes of different games, state approved, rejected (a dismissed suggestion) or suggested (an auto guess with src guess, conf high/medium/low, score and why). Node id = "<game>|<kind>|<id>": kind spa (id = SPA name, e.g. SPAskate or PCSPA@673), spf (id = SPF name, or "#<start>-<end>" for an unnamed frame range) or frame (id = frame number in that game\'s own numbering: 95 PC from 0, consoles from 1). Equivalence classes, inferred links (through a chain) and suggestions are computed from the approved links when the file is read; they are not stored. Game-agnostic: any game key may appear.';
const AM_DIRN=['N','NE','E','SE','S','SW','W','NW'];
const AM_TICK_SPF=8;   // SPF-group preview: ticks per frame
const AM={open:false,loaded:false,loading:null,G:{},hints:null,map:null,level:'spa',src:{game:'94G',id:null},dir:'4',
  playing:true,speed:1,size:0,palMode:'native',clock:0,last:0,cls:null,sug:null,ver:0,hist:[],histI:-1,filter:'',bmp:new Map(),cards:[],raf:0,hint:'',picks:{}};

/* ---------- loading ---------- */
function amDecodeFrames(j){const out={};for(const[k,v]of Object.entries(j.frames)){const b=atob(v.b64),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);out[k]={w:v.w,h:v.h,px:a}}return out}
async function amLoad(){
  if(AM.loaded)return;if(AM.loading)return AM.loading;
  AM.loading=(async()=>{
    for(const g of AM_ORDER){const c=AM_GAMES[g];
      const [an,fr,zn,og,ex]=await Promise.all([getJSON(c.anims),getJSON(c.frames),getJSON(c.zones),getJSON(c.origins).catch(()=>null),c.exclusives?getJSON(c.exclusives).catch(()=>null):Promise.resolve(null)]);
      AM.G[g]=amBuildGame(g,an,fr,zn,og,ex)}
    AM.hints=await getJSON('data/frame_matches.json').catch(()=>null);
    const m=await getJSON('data/'+AM_FILE).catch(()=>null);
    AM.map=m&&m.format==='nhl-anim-map'?m:amEmpty();if(!Array.isArray(AM.map.links))AM.map.links=[];
    S.amSaved=amText();AM.hist=[JSON.stringify(AM.map.links)];AM.histI=0;
    AM.loaded=true;amRecompute()})();
  return AM.loading}
function amEmpty(){const games={};for(const g of AM_ORDER){const c=AM_GAMES[g];games[g]={anims:c.anims,frame_base:g==='95PC'?0:1,note:c.note}}
  return {format:'nhl-anim-map',version:AM_FMT,about:AM_ABOUT,games,links:[]}}
function amText(){if(!AM.map)return null;const x=Object.assign({},AM.map,{format:'nhl-anim-map',version:AM_FMT,about:AM_ABOUT});
  if(!x.games)x.games=amEmpty().games;
  x.links=[...x.links].sort((a,b)=>(a.kind+a.a+a.b)<(b.kind+b.a+b.b)?-1:1);
  return JSON.stringify(x,(k,v)=>v,1)+'\n'}
// per-game model: anims, frames, origins, palette, SPF groups (named + unnamed frame ranges)
function amBuildGame(g,an,fr,zn,og,ex){
  const G={game:g,anims:an.anims||[],byName:{},frames:amDecodeFrames(fr),tr:zn.transparent,pal:new Array(256).fill([90,90,90]),
    origin:(og&&og.origin)||{},hz:an.tick_hz||60,spf:[],groupOf:new Map(),spaGroups:new Map(),spaFrames:new Map(),groupSpas:new Map(),base:an.frame_base,zn:zn};
  for(const e of zn.entries)G.pal[e.index]=e.rgb;G.base=G.pal.slice();
  G.goalieFrames=goalieFrameSet(an);
  for(const a of G.anims){G.byName[a.name]=a;const fs=new Set();for(const d of Object.values(a.dirs||{}))for(const f of d.f)fs.add(f);G.spaFrames.set(a.name,fs)}
  const cov=new Set();
  for(const s of an.spf||[]){const e=s.end==null?s.start:s.end;G.spf.push({id:s.name,name:s.name,start:s.start,end:e,named:true});for(let f=s.start;f<=e;f++)cov.add(f)}
  // unnamed groups: maximal runs of consecutive frames inside one SPA, merged where they overlap
  const runs=[];const used=new Set();
  for(const a of G.anims){const fs=[...G.spaFrames.get(a.name)].sort((x,y)=>x-y);fs.forEach(f=>used.add(f));const u=fs.filter(f=>!cov.has(f));
    for(let i=0;i<u.length;){let j=i;while(j+1<u.length&&u[j+1]===u[j]+1)j++;runs.push([u[i],u[j]]);i=j+1}}
  runs.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);const m=[];for(const[s,e]of runs){if(m.length&&s<=m.at(-1)[1])m.at(-1)[1]=Math.max(m.at(-1)[1],e);else m.push([s,e])}
  for(const[s,e]of m){G.spf.push({id:'#'+s+'-'+e,name:'frames '+s+(e>s?'\u2013'+e:''),start:s,end:e,named:false});for(let f=s;f<=e;f++)cov.add(f)}
  // frames in no SPA and no group (e.g. 94G 838-845): frame ranges too, marked "no SPA"
  const ks=Object.keys(G.frames).map(Number).sort((a,b)=>a-b).filter(f=>!cov.has(f));
  for(let i=0;i<ks.length;){let j=i;while(j+1<ks.length&&ks[j+1]===ks[j]+1)j++;const s=ks[i],e=ks[j];
    G.spf.push({id:'#'+s+'-'+e,name:'frames '+s+(e>s?'\u2013'+e:''),start:s,end:e,named:false,nospa:true});i=j+1}
  G.spf.sort((a,b)=>a.start-b.start||a.end-b.end);
  for(const s of G.spf)for(let f=s.start;f<=s.end;f++)if(!G.groupOf.has(f))G.groupOf.set(f,s.id);
  for(const a of G.anims){const gs=new Set();for(const f of G.spaFrames.get(a.name)){const x=G.groupOf.get(f);if(x)gs.add(x)}G.spaGroups.set(a.name,gs);
    for(const x of gs){if(!G.groupSpas.has(x))G.groupSpas.set(x,new Set());G.groupSpas.get(x).add(a.name)}}
  for(const s of G.spf)s.nospa=s.nospa||![...Array(s.end-s.start+1)].some((_,i)=>used.has(s.start+i));
  G.spfById=Object.fromEntries(G.spf.map(s=>[s.id,s]));
  // Loose frames: not referenced by any SPA (from the game's animation tables). Some still sit inside a named
  // SPF range; they are listed individually here so they can be linked one-by-one. 95 PC keeps the exclusives
  // filter (data/95pc.exclusives.json), the same subset the sheet shows.
  let loose=Object.keys(G.frames).map(Number).filter(f=>!used.has(f)).sort((a,b)=>a-b);
  if(ex&&ex.frames){const xs=new Set((Array.isArray(ex.frames)?ex.frames:Object.keys(ex.frames)).map(Number));loose=loose.filter(f=>xs.has(f))}
  G.loose=loose;G.looseSet=new Set(loose);
  return G}

/* ---------- node ids ---------- */
function amKey(g,kind,id){return g+'|'+kind+'|'+id}
function amParse(k){const i=k.indexOf('|'),j=k.indexOf('|',i+1);return {game:k.slice(0,i),kind:k.slice(i+1,j),id:k.slice(j+1)}}
function amPair(a,b){return a<b?a+'\u0001'+b:b+'\u0001'+a}
function amLabel(k,short){const p=amParse(k);const G=AM.G[p.game];const gl=(AM_GAMES[p.game]||{}).label||p.game;
  let n=p.id;if(p.kind==='spa'&&G&&G.byName[p.id]&&G.byName[p.id].alias)n=G.byName[p.id].alias;if(p.kind==='spf'&&G&&G.spfById[p.id])n=G.spfById[p.id].name;if(p.kind==='frame')n='frame #'+p.id;
  return short?n:gl+' '+n}
function amExists(k){const p=amParse(k),G=AM.G[p.game];if(!G)return false;
  return p.kind==='spa'?!!G.byName[p.id]:p.kind==='spf'?!!G.spfById[p.id]:p.kind==='frame'?!!G.frames[p.id]:false}

/* ---------- union-find classes over approved links ---------- */
function amClasses(links){
  const par=new Map();const find=x=>{if(!par.has(x))par.set(x,x);let r=x;while(par.get(r)!==r)r=par.get(r);while(par.get(x)!==r){const n=par.get(x);par.set(x,r);x=n}return r};
  const adj=new Map();const direct=new Set();const rej=new Set();
  for(const L of links){const k=amPair(L.a,L.b);
    if(L.state==='rejected'){rej.add(k);continue}
    if(L.state!=='approved')continue;
    direct.add(k);par.has(L.a)||par.set(L.a,L.a);par.has(L.b)||par.set(L.b,L.b);
    const ra=find(L.a),rb=find(L.b);if(ra!==rb)par.set(ra,rb);
    (adj.get(L.a)||adj.set(L.a,[]).get(L.a)).push(L.b);(adj.get(L.b)||adj.set(L.b,[]).get(L.b)).push(L.a)}
  const root=new Map(),members=new Map();
  for(const x of par.keys()){const r=find(x);root.set(x,r);if(!members.has(r))members.set(r,[]);members.get(r).push(x)}
  for(const m of members.values())m.sort((a,b)=>AM_ORDER.indexOf(amParse(a).game)-AM_ORDER.indexOf(amParse(b).game)||(a<b?-1:1));
  return {root,members,adj,direct,rej}}
function amChain(a,b){const C=AM.cls;if(!C||C.root.get(a)==null||C.root.get(a)!==C.root.get(b))return null;
  const prev=new Map([[a,null]]);const q=[a];while(q.length){const x=q.shift();if(x===b)break;for(const y of C.adj.get(x)||[])if(!prev.has(y)){prev.set(y,x);q.push(y)}}
  const p=[];for(let x=b;x!=null;x=prev.get(x))p.unshift(x);return p}
function amStatus(a,b){const C=AM.cls,k=amPair(a,b);
  if(C.direct.has(k))return {st:'linked'};
  if(C.root.get(a)!=null&&C.root.get(a)===C.root.get(b))return {st:'inferred',chain:amChain(a,b)};
  const s=AM.sug.byPair.get(k);if(s)return {st:'suggested',sug:s};
  if(C.rej.has(k))return {st:'rejected'};
  return {st:'none'}}

/* ---------- suggestions (SPA <-> SPF <-> frame) ---------- */
function amUniq(a){const o=[],s=new Set();for(const x of a)if(!s.has(x)){s.add(x);o.push(x)}return o}
function amAlign(ua,ub){const out=[];if(!ua.length||!ub.length)return out;
  if(ua.length===ub.length){for(let i=0;i<ua.length;i++)out.push([ua[i],ub[i],i]);return out}
  const [L,Sh,flip]=ua.length>ub.length?[ua,ub,false]:[ub,ua,true];
  for(let i=0;i<Sh.length;i++){const j=Sh.length===1?0:Math.round(i*(L.length-1)/(Sh.length-1));out.push(flip?[L[j],Sh[i],i]:[Sh[i],L[j],i])}
  return out}
function amSuggest(){
  const C=AM.cls,by=new Map();
  const add=(a,b,kind,w,why,from)=>{if(a===b)return;const pa=amParse(a),pb=amParse(b);if(pa.game===pb.game)return;
    const k=amPair(a,b);if(C.direct.has(k)||C.rej.has(k))return;if(C.root.get(a)!=null&&C.root.get(a)===C.root.get(b))return;
    let s=by.get(k);if(!s){s={a,b,kind,n:0,why:[],from,conflict:false};by.set(k,s)}s.n+=w;if(s.why.length<4&&!s.why.includes(why))s.why.push(why)};
  // 0. stored guesses (state 'suggested', scripts/build_anim_guesses.py): names, census, pixel matches
  const CW={high:3,medium:2,low:1};
  for(const L of AM.map.links)if(L.state==='suggested'){add(L.a,L.b,L.kind,CW[L.conf]||1,L.why||'auto guess','guess');const s=by.get(amPair(L.a,L.b));if(s){s.conf=L.conf;s.stored=true}}
  const classPairs=kind=>{const out=[];for(const m of C.members.values()){if(amParse(m[0]).kind!==kind)continue;
    for(let i=0;i<m.length;i++)for(let j=i+1;j<m.length;j++)if(amParse(m[i]).game!==amParse(m[j]).game)out.push([m[i],m[j]])}return out};
  // 1. linked SPAs (direct or inferred) -> frames + SPF groups, by unique-frame order per shared direction
  for(const[x,y]of classPairs('spa')){const px=amParse(x),py=amParse(y),Gx=AM.G[px.game],Gy=AM.G[py.game];if(!Gx||!Gy)continue;
    const ax=Gx.byName[px.id],ay=Gy.byName[py.id];if(!ax||!ay)continue;
    const gp=new Map();
    for(const d of Object.keys(ax.dirs||{})){const sy=(ay.dirs||{})[d];if(!sy)continue;
      for(const[fa,fb,i]of amAlign(amUniq(ax.dirs[d].f),amUniq(sy.f))){
        add(amKey(px.game,'frame',fa),amKey(py.game,'frame',fb),'frame',1,amLabel(x)+' \u2194 '+amLabel(y)+' '+AM_DIRN[d]+' step '+(i+1),'spa');
        const ga=Gx.groupOf.get(fa),gb=Gy.groupOf.get(fb);if(ga&&gb){const k=ga+'\u0001'+gb;gp.set(k,(gp.get(k)||0)+1)}}}
    for(const[k,n]of gp){const[ga,gb]=k.split('\u0001');add(amKey(px.game,'spf',ga),amKey(py.game,'spf',gb),'spf',n,amLabel(x)+' \u2194 '+amLabel(y)+' ('+n+' aligned frame'+(n>1?'s':'')+')','spa')}}
  // 1b. linked frames -> their SPF groups
  for(const[x,y]of classPairs('frame')){const px=amParse(x),py=amParse(y),ga=AM.G[px.game].groupOf.get(+px.id),gb=AM.G[py.game].groupOf.get(+py.id);
    if(ga&&gb)add(amKey(px.game,'spf',ga),amKey(py.game,'spf',gb),'spf',1,'linked frames '+amLabel(x)+' \u2194 '+amLabel(y),'frame')}
  // 2. linked SPF groups -> SPAs that use them (all or most of their groups link)
  const linkedTo=new Map();   // spf key -> Set of spf keys in other games in its class
  for(const[x,y]of classPairs('spf')){(linkedTo.get(x)||linkedTo.set(x,new Set()).get(x)).add(y);(linkedTo.get(y)||linkedTo.set(y,new Set()).get(y)).add(x)}
  for(const ga of AM_ORDER){const Ga=AM.G[ga];if(!Ga)continue;
    for(const a of Ga.anims){const GA=[...Ga.spaGroups.get(a.name)];if(!GA.length)continue;
      const cand=new Map();   // "game|spa" -> true
      for(const x of GA)for(const y of linkedTo.get(amKey(ga,'spf',x))||[]){const py=amParse(y);for(const b of AM.G[py.game].groupSpas.get(py.id)||[])cand.set(amKey(py.game,'spa',b),1)}
      for(const bk of cand.keys()){const pb=amParse(bk);if(AM_ORDER.indexOf(pb.game)<=AM_ORDER.indexOf(ga))continue;
        const Gb=AM.G[pb.game],GB=[...Gb.spaGroups.get(pb.id)];if(!GB.length)continue;
        const inB=new Set(GB.map(y=>amKey(pb.game,'spf',y)));
        const la=GA.filter(x=>[...(linkedTo.get(amKey(ga,'spf',x))||[])].some(y=>inB.has(y))).length;
        const inA=new Set(GA.map(x=>amKey(ga,'spf',x)));
        const lb=GB.filter(y=>[...(linkedTo.get(amKey(pb.game,'spf',y))||[])].some(x=>inA.has(x))).length;
        const ra=la/GA.length,rb=lb/GB.length;
        if(la&&lb&&ra>=0.5&&rb>=0.5)add(amKey(ga,'spa',a.name),bk,'spa',Math.round(100*Math.min(ra,rb))/100,
          (ra===1&&rb===1?'all':'most')+' of their SPF groups link ('+la+'/'+GA.length+' and '+lb+'/'+GB.length+')','spf')}}}
  // conflicts: (1) approving would put two members of one game in a class (a linked node of that game already
  // sits in the other side's class); (2) one node is suggested to two or more different nodes of one game.
  // For SPF groups, targets whose frame ranges do not overlap are a split (one group = several unnamed ranges), not a conflict.
  const tgt=new Map();const put=(a,b)=>{const k=a+'\u0001'+amParse(b).game;(tgt.get(k)||tgt.set(k,new Set()).get(k)).add(b)};
  for(const s of by.values()){put(s.a,s.b);put(s.b,s.a)}
  const rng=k=>{const p=amParse(k),s=AM.G[p.game]&&AM.G[p.game].spfById[p.id];return s?[s.start,s.end]:null};
  const clash=(x,y)=>{if(amParse(x).kind!=='spf')return true;const r=rng(x),q=rng(y);return !r||!q||r[0]<=q[1]&&q[0]<=r[1]};
  const inCls=(n,g)=>{const r=C.root.get(n);return r==null?[]:C.members.get(r).filter(k=>k!==n&&amParse(k).game===g)};
  for(const s of by.values()){const why=new Set();
    for(const[x,y]of[[s.a,s.b],[s.b,s.a]]){const g=amParse(y).game;
      for(const k of inCls(x,g))if(k!==y&&C.root.get(k)!==C.root.get(y))why.add(k);
      for(const k of tgt.get(x+'\u0001'+g)||[])if(k!==y&&clash(k,y))why.add(k)}
    if(why.size){s.conflict=true;s.cwhy=[...why].slice(0,4).map(k=>amLabel(k)).join(', ')}}
  const list=[...by.values()].sort((p,q)=>q.n-p.n||(p.a<q.a?-1:1));
  return {byPair:by,list}}
// classes with two or more members from the same game
function amClassConflicts(){const out=new Map();for(const[r,m]of AM.cls.members){const c={};for(const k of m){const g=amParse(k).game;c[g]=(c[g]||0)+1}
  const bad=Object.entries(c).filter(([,n])=>n>1).map(([g])=>g);if(bad.length)out.set(r,bad)}return out}
function amRecompute(){AM.cls=amClasses(AM.map.links);AM.sug=amSuggest();AM.ver++}

/* ---------- edits (each one undo step) ---------- */
function amEdit(fn,msg){fn();AM.hist=AM.hist.slice(0,AM.histI+1);AM.hist.push(JSON.stringify(AM.map.links));AM.histI=AM.hist.length-1;amRecompute();if(msg)amHint(msg);amRender()}
function amLink(a,b,src,why){if(amParse(a).kind!==amParse(b).kind||amParse(a).game===amParse(b).game)return amHint('Links join two nodes of the same kind in different games.');
  amEdit(()=>{const k=amPair(a,b);AM.map.links=AM.map.links.filter(L=>amPair(L.a,L.b)!==k);
    const L={a:a<b?a:b,b:a<b?b:a,kind:amParse(a).kind,state:'approved',src:src||'human',at:new Date().toISOString()};if(why)L.why=why;AM.map.links.push(L)},
    'Linked '+amLabel(a)+' \u2194 '+amLabel(b)+'.')}
function amUnlink(a,b){const k=amPair(a,b);if(!AM.cls.direct.has(k)){const ch=amChain(a,b);return amHint(ch?'This link is inferred through '+ch.map(x=>amLabel(x)).join(' \u2192 ')+'. Unlink one of those explicit links instead.':'Not linked.')}
  amEdit(()=>{AM.map.links=AM.map.links.filter(L=>amPair(L.a,L.b)!==k)},'Unlinked '+amLabel(a)+' \u2194 '+amLabel(b)+'; classes recomputed.')}
function amReject(a,b){amEdit(()=>{const k=amPair(a,b);AM.map.links=AM.map.links.filter(L=>amPair(L.a,L.b)!==k);
  AM.map.links.push({a:a<b?a:b,b:a<b?b:a,kind:amParse(a).kind,state:'rejected',src:'human',at:new Date().toISOString()})},'Dismissed the suggestion '+amLabel(a)+' \u2194 '+amLabel(b)+'.')}
function amApproveSug(s){amLink(s.a,s.b,'suggestion',s.why.join('; '))}
// approve many suggestions in one undo step; conflicting ones are skipped (approve them one by one)
function amApproveAll(level,only){const all=(only||AM.sug.list).filter(s=>!level||s.kind===level);const ok=all.filter(s=>!s.conflict);
  if(!ok.length)return amHint('No suggestions to approve'+(all.length?' ('+all.length+' in conflict: approve or dismiss those one by one)':'')+'.');
  const by={high:0,medium:0,low:0,computed:0};for(const s of ok)by[s.conf||'computed']++;
  const msg='Approve '+ok.length+' suggestion(s)'+(level?' at '+level.toUpperCase()+' level':only?' listed at this level':' (all levels)')+'?\n\nhigh '+by.high+' \u2022 medium '+by.medium+' \u2022 low '+by.low+' \u2022 from links '+by.computed+
    (all.length>ok.length?'\n'+(all.length-ok.length)+' in conflict are skipped.':'')+'\n\nUndo (Ctrl+Z) reverts the whole batch. Rejected stays rejected.';
  if(!confirm(msg))return;const now=new Date().toISOString();
  amEdit(()=>{const ks=new Set(ok.map(s=>amPair(s.a,s.b)));AM.map.links=AM.map.links.filter(L=>!ks.has(amPair(L.a,L.b)));
    for(const s of ok){const L={a:s.a<s.b?s.a:s.b,b:s.a<s.b?s.b:s.a,kind:s.kind,state:'approved',src:'suggestion',at:now,why:s.why.join('; ')};if(s.conf)L.conf=s.conf;AM.map.links.push(L)}},
    'Approved '+ok.length+' suggestion(s) in one step (Ctrl+Z undoes it).')}
function amUndo(){if(AM.histI<=0)return;AM.histI--;AM.map.links=JSON.parse(AM.hist[AM.histI]);amRecompute();amRender()}
function amRedo(){if(AM.histI>=AM.hist.length-1)return;AM.histI++;AM.map.links=JSON.parse(AM.hist[AM.histI]);amRecompute();amRender()}
function amDirty(){return !!AM.map&&amText()!==S.amSaved}

/* ---------- source / target items ---------- */
function amKind(level){return level==='loose'?'frame':level}
function amIsLoose(k){const p=amParse(k),G=AM.G[p.game];return p.kind==='frame'&&!!(G&&G.looseSet.has(+p.id))}
function amItems(g,level){const G=AM.G[g];if(!G)return [];
  if(level==='spa')return G.anims.map(a=>({key:amKey(g,'spa',a.name),name:a.alias||a.name,n:Object.keys(a.dirs||{}).length}));
  if(level==='spf')return G.spf.map(s=>({key:amKey(g,'spf',s.id),name:s.name,n:s.end-s.start+1,nospa:s.nospa,named:s.named}));
  return G.loose.map(f=>({key:amKey(g,'frame',f),name:'frame #'+f,n:1,loose:true}))}
// census frame-match score of target item vs source item (0..1), used to rank candidates only
function amHintScore(srcKey,tgtKey){const ps=amParse(srcKey),pt=amParse(tgtKey),H=AM.hints&&AM.hints.games[ps.game]&&AM.hints.games[ps.game][pt.game];if(!H)return 0;
  const sf=amNodeFrames(srcKey),tf=amNodeFrames(tgtKey);if(!sf.length||!tf.length)return 0;const T=new Set(tf);let n=0;
  for(const f of sf){const m=H[f];if(m&&T.has(m[0]))n++}return n/sf.length}
function amNodeFrames(k){const p=amParse(k),G=AM.G[p.game];if(!G)return [];
  if(p.kind==='spa')return [...(G.spaFrames.get(p.id)||[])];
  if(p.kind==='spf'){const s=G.spfById[p.id];if(!s)return [];const o=[];for(let f=s.start;f<=s.end;f++)if(G.frames[f])o.push(f);return o}
  return [+p.id]}
function amBase(n){return String(n).replace(/^(SPA|SPF|PCSPA)/i,'').toLowerCase()}
function amCandidates(srcKey,g){const lv=amParse(srcKey).kind;const ps=amParse(srcKey);const items=amItems(g,lv);
  const linked=[],sugg=[],cand=[];
  for(const it of items){const st=amStatus(srcKey,it.key);
    if(st.st==='linked'||st.st==='inferred')linked.push({...it,...st});
    else if(st.st==='suggested')sugg.push({...it,...st});
    else if(st.st!=='rejected'){const sc=amHintScore(srcKey,it.key)+(amBase(it.name)===amBase(ps.id)?0.6:0);if(sc>0)cand.push({...it,st:'candidate',score:sc})}}
  sugg.sort((a,b)=>b.sug.n-a.sug.n);cand.sort((a,b)=>b.score-a.score);
  return {linked,sugg,cand:cand.slice(0,4),all:items}}

/* ---------- preview drawing (same origin-anchored box and tick timing as the sidebar player) ---------- */
function amFrameBmp(g,f){const k=g+'|'+f;let c=AM.bmp.get(k);if(c)return c;const G=AM.G[g],fr=G&&G.frames[f];if(!fr)return null;
  c=document.createElement('canvas');c.width=fr.w;c.height=fr.h;const ctx=c.getContext('2d'),im=ctx.createImageData(fr.w,fr.h),d=im.data;
  const pal=(G.palGoalie&&isGoalieFrame(g,f,G.tags,G.goalieFrames))?G.palGoalie:G.pal;
  for(let i=0;i<fr.px.length;i++){const v=fr.px[i];if(v===G.tr){d[i*4+3]=0;continue}const col=pal[v]||[90,90,90];d[i*4]=col[0];d[i*4+1]=col[1];d[i*4+2]=col[2];d[i*4+3]=255}
  ctx.putImageData(im,0,0);AM.bmp.set(k,c);return c}
function amOrigin(G,f){const o=G.origin[f];const fr=G.frames[f];return o?o:[fr?fr.w>>1:0,fr?fr.h:0]}
// a node's playable sequence: {f:[...],t:[...],hz,dir}
function amSeq(k){const p=amParse(k),G=AM.G[p.game];if(!G)return null;
  if(p.kind==='spa'){const a=G.byName[p.id];if(!a)return null;const ds=Object.keys(a.dirs||{});if(!ds.length)return null;
    const d=ds.includes(AM.dir)?AM.dir:ds[0];const s=a.dirs[d];return {f:s.f,t:s.t.map(x=>Math.max(1,Math.abs(x||4))),hz:G.hz,dir:d,same:d===AM.dir}}
  const fs=amNodeFrames(k);return {f:fs,t:fs.map(()=>AM_TICK_SPF),hz:G.hz,dir:null,same:true}}
function amBox(g,seq){const G=AM.G[g];let L=0,R=1,T=0,B=1;for(const f of seq.f){const fr=G.frames[f];if(!fr)continue;const[ox,oy]=amOrigin(G,f);
  L=Math.max(L,ox);R=Math.max(R,fr.w-ox);T=Math.max(T,oy);B=Math.max(B,fr.h-oy)}return {ox:L,oy:T,w:Math.max(1,L+R),h:Math.max(1,T+B)}}
function amStepAt(seq,clockMs){const tot=seq.t.reduce((a,b)=>a+b,0)||1;let tk=Math.floor(clockMs*seq.hz/1000)%tot;for(let i=0;i<seq.t.length;i++){if(tk<seq.t[i])return i;tk-=seq.t[i]}return 0}
// Previews: every card uses one shared integer scale and one box centred on the sprite origin (0,0), the
// game's frame anchor (Genesis/SNES piece origin, 95 PC SPIT xOffset/yOffset; data/origins_*.json). The box
// is the largest extent around 0,0 over every frame of every visible preview, so all cards match and nothing
// jitters. Nearest-neighbour only. AM.size: 0 = auto (largest scale that fits the narrowest card), else 1..6.
// palette for every column: same choice as the header Colours control (team jerseys included),
// native or ported per system (buildPal in app.js). Unmapped zones keep that system's zone-view colour.
function amApplyPal(){if(!AM.G)return;
  const team=$('#team')?$('#team').value:'',side=$('#side')?$('#side').value:'home';
  for(const g of Object.keys(AM.G)){const G=AM.G[g];G.pal=buildPal(g, AM.palMode, team, side, G.base, (G.zn&&G.zn.entries)||[]);G.palGoalie=buildPal(g, AM.palMode, team, side, G.base, (G.zn&&G.zn.entries)||[], true)}
  AM.bmp=new Map();for(const c of AM.cards)amDrawCard(c,true)}
function amSyncPal(){if(!$('#ampal')||!$('#palmode'))return;
  AM.palMode=$('#palmode').value;$('#ampal').value=AM.palMode;if(AM.loaded)amApplyPal()}
function amExtent(g,seq){const G=AM.G[g];let L=1,R=1,T=1,B=1;for(const f of seq.f){const fr=G.frames[f];if(!fr)continue;const[ox,oy]=amOrigin(G,f);
  L=Math.max(L,ox);R=Math.max(R,fr.w-ox);T=Math.max(T,oy);B=Math.max(B,fr.h-oy)}return {hw:Math.max(L,R),hh:Math.max(T,B)}}
function amProgHTML(){return '<div class="amprog"><div class="amprog-lab"></div><div class="amprog-bar" hidden><div class="amprog-fill"></div><div class="amprog-notches"></div></div></div>'}
function amBindProg(c){if(!c||!c.cv)return;const root=c.cv.closest('.amcv')||c.cv.closest('#amprevwrap');
  c.prog=root?root.querySelector('.amprog'):null;
  if(c.prog){c.progLab=c.prog.querySelector('.amprog-lab');c.progBar=c.prog.querySelector('.amprog-bar');c.progFill=c.prog.querySelector('.amprog-fill');c.progNotch=c.prog.querySelector('.amprog-notches')}
  amUpdateProg(c,true)}
function amUpdateProg(c,force){if(!c||!c.prog||!c.seq)return;
  const n=c.seq.f.length,ts=c.seq.t,tot=ts.reduce((a,b)=>a+b,0)||1,i=Math.max(0,c.i|0);
  const lab=n<=1?'1 step':(i+1)+' / '+n+' steps';
  if(c.progLab&&(force||c.progLab.textContent!==lab))c.progLab.textContent=lab;
  if(n<=1){if(c.progBar)c.progBar.hidden=true;return}
  if(c.progBar)c.progBar.hidden=false;
  if(force||c._notchN!==n||c._notchT!==tot){c._notchN=n;c._notchT=tot;let acc=0,h='';
    for(let k=0;k<n-1;k++){acc+=ts[k];h+='<span class="amprog-notch" style="left:'+(100*acc/tot)+'%"></span>'}
    if(c.progNotch)c.progNotch.innerHTML=h}
  const tk=(AM.clock*c.seq.hz/1000)%tot;
  if(c.progFill){c.progFill.style.width=(100*tk/tot)+'%';c.progFill.dataset.frac=String(tk/tot)}}
function amMountPreview(cv,k,maxW,maxH){const seq=amSeq(k);const g=amParse(k).game;if(!seq||!seq.f.length){cv.width=40;cv.height=20;return null}
  const card={cv,k,g,seq,ext:amExtent(g,seq),maxW,maxH,i:-1};AM.cards.push(card);amLayout();amBindProg(card);return card}
function amLayout(){AM.cards=AM.cards.filter(c=>c.cv.isConnected);if(!AM.cards.length)return;
  let hw=1,hh=1,mw=1e9,mh=1e9;for(const c of AM.cards){hw=Math.max(hw,c.ext.hw);hh=Math.max(hh,c.ext.hh);mw=Math.min(mw,c.maxW);mh=Math.min(mh,c.maxH)}
  const w=2*hw,h=2*hh;const auto=Math.max(1,Math.floor(Math.min(mw/w,mh/h)));const s=AM.size>0?AM.size:auto;AM.scaleNow=s;
  const box={ox:hw,oy:hh,w,h};
  for(const c of AM.cards){c.box=box;c.scale=s;if(c.cv.width!==w)c.cv.width=w;if(c.cv.height!==h)c.cv.height=h;c.cv.style.width=w*s+'px';c.cv.style.height=h*s+'px';c.cv.dataset.scale=s;amDrawCard(c,true)}
  const z=$('#amsizeinfo');if(z)z.textContent=AM.size>0?'':'('+s+'x)'}
function amDrawCard(c,force){if(!c.box)return;const i=amStepAt(c.seq,AM.clock);if(!force&&i===c.i){amUpdateProg(c);return}c.i=i;const ctx=c.cv.getContext('2d');ctx.imageSmoothingEnabled=false;
  ctx.fillStyle='#3a3a3a';ctx.fillRect(0,0,c.box.w,c.box.h);
  ctx.fillStyle='rgba(255,255,255,0.13)';ctx.fillRect(c.box.ox,0,1,c.box.h);ctx.fillRect(0,c.box.oy,c.box.w,1);   // faint crosshair at 0,0
  const f=c.seq.f[i],G=AM.G[c.g],b=amFrameBmp(c.g,f);
  if(b){const[ox,oy]=amOrigin(G,f);ctx.drawImage(b,c.box.ox-ox,c.box.oy-oy)}
  c.cv.dataset.frame=f;c.cv.dataset.step=i;amUpdateProg(c,force)}
function amTick(ts){AM.raf=0;if(!AM.open)return;if(AM.playing){if(AM.last)AM.clock+=(ts-AM.last)*AM.speed;AM.last=ts}else AM.last=0;
  for(const c of AM.cards)if(c.cv.isConnected)amDrawCard(c);AM.raf=requestAnimationFrame(amTick)}
function amRestart(){AM.clock=0;AM.last=0;for(const c of AM.cards)amDrawCard(c,true)}
function amStep(){AM.playing=false;amSyncPlay();const src=AM.cards.find(c=>c.src);const seq=src?src.seq:null;
  if(!seq){AM.clock+=100;return}const i=amStepAt(seq,AM.clock);let e=0;for(let j=0;j<=i;j++)e+=seq.t[j];
  const tot=seq.t.reduce((a,b)=>a+b,0)||1;const cur=Math.floor(AM.clock*seq.hz/1000);const p=cur%tot;AM.clock=(cur-p+e)*1000/seq.hz+0.5;
  for(const c of AM.cards)amDrawCard(c,true)}
function amSyncPlay(){const b=$('#amplay');if(b){b.textContent=AM.playing?'Pause':'Play'}}

/* ---------- open / close ---------- */
function amDefault(it){return (it.find(x=>/^(SPA|SPF)skate$/i.test(x.name))||it.find(x=>/skate/i.test(x.name))||it[0]||{}).key||null}
// Map the header Game menu (including filtered labels like "95 PC exclusives") to an Animation Map game key.
function amSheetGame(g){
  g=(g==null?(typeof S!=='undefined'&&S.game):g)||'94G';
  const raw=String(g);
  if(AM_GAMES[raw])return raw;
  const n=raw.toUpperCase().replace(/[^A-Z0-9]/g,'');
  if(AM_GAMES[n])return n;
  if(/95\s*PC/i.test(raw)||n.indexOf('95PC')!==-1)return '95PC';
  if(/94\s*S/i.test(raw)||n.indexOf('94S')!==-1)return '94S';
  if(/93\s*G/i.test(raw)||n.indexOf('93G')!==-1)return '93G';
  if(/94\s*G/i.test(raw)||n.indexOf('94G')!==-1)return '94G';
  return '94G'}
function amFollowSheetGame(){
  const g=amSheetGame();
  const keep=AM.src.game===g&&AM.src.id&&typeof amExists==='function'&&amExists(AM.src.id)&&amParse(AM.src.id).game===g;
  if(keep)return;
  AM.src.game=g;
  AM.src.id=amDefault(amItems(g,AM.level))}
async function amOpen(){
  if(CZ.open)czClose();if(!$('#zoomview').hidden)closeZoom();
  AM.open=true;document.body.classList.add('am');$('#amview').hidden=false;amBtn();tip.style.display='none';
  $('#amcols').innerHTML='<div class="amdim">Loading the four games\u2019 animation tables and frames\u2026</div>';
  try{await amLoad()}catch(e){$('#amcols').innerHTML='<div class="amwarn">Could not load the Animation Map files ('+esc(e.message)+'). Run serve.py.</div>';return}
  if(!AM.open)return;
  amFollowSheetGame();
  amSyncPal();amRender();if(!AM.raf)AM.raf=requestAnimationFrame(amTick)}
function amClose(){AM.open=false;document.body.classList.remove('am');$('#amview').hidden=true;amBtn();if(AM.raf)cancelAnimationFrame(AM.raf);AM.raf=0;render();updateSide()}
function amBtn(){const b=$('#ambtn');if(!b)return;b.textContent=AM.open?'Back to sheet':'Animation Map';b.classList.toggle('on',AM.open);
  b.dataset.tip=AM.open?'Back to the sheet of frames (Esc)':'Animation Map: link SPA animations, SPF frame groups and loose frames across 93G, 94G, 94S and 95 PC (links are transitive)'}
function amHint(t){AM.hint=t;amInfo();clearTimeout(AM.hintT);AM.hintT=setTimeout(()=>{AM.hint='';amInfo()},6000)}
function amInfo(){const el=$('#aminfo');if(!el||!AM.map)return;const nA=AM.map.links.filter(L=>L.state==='approved').length;
  const cc=amClassConflicts().size,ns=AM.sug.list.length,nc=AM.sug.list.filter(s=>s.conflict).length;
  el.innerHTML='<span class="amleft">'+(AM.hint?'<b class="amhint">'+esc(AM.hint)+'</b>':'Click a source animation, then Link a target. Links are transitive.')+'</span>'+
    '<span class="amright">'+nA+' link(s) \u2022 '+AM.cls.members.size+' class(es)'+(cc?' \u2022 <b class="amconf">'+cc+' class conflict(s)</b>':'')+' \u2022 '+ns+' suggestion(s)'+(nc?' ('+nc+' in conflict)':'')+' \u2022 '+(amDirty()?'<b class="amdirty">unsaved</b>':'saved')+'</span>'}

/* ---------- rendering ---------- */
const AM_ST={linked:['linked','Explicit link (approved)'],inferred:['inferred','Linked through a chain of explicit links'],suggested:['suggested','Suggested from linked SPAs / SPF groups; approve or dismiss'],candidate:['candidate','Not linked. Ranked by census frame matches and name'],conflict:['conflict','Points at two or more different nodes of one game (overlapping frame ranges for SPF groups), or approving would put two members of one game in a class']};
function amChip(st,extra){const[t,tip]=AM_ST[st]||[st,''];return '<span class="amchip am-'+st+'" data-tip="'+esc(tip+(extra?'\n'+extra:''))+'">'+t+'</span>'}
function amRender(){
  if(!AM.open||!AM.loaded)return;AM.cards=[];
  // toolbar state
  $$('#amlevel button').forEach(b=>b.classList.toggle('on',b.dataset.lv===AM.level));
  const gs=$('#amgame');if(gs.dataset.ok!=='1'){gs.innerHTML=AM_ORDER.map(g=>'<option value="'+g+'">'+AM_GAMES[g].label+'</option>').join('');gs.dataset.ok='1'}gs.value=AM.src.game;
  $$('#amdirs button').forEach(b=>b.classList.toggle('on',b.dataset.d===AM.dir));amSyncPlay();
  amRenderSide();amRenderCols();amRenderLinks();amInfo()}
function amRenderSide(){
  const g=AM.src.game,lv=AM.level,f=AM.filter.toLowerCase();const items=amItems(g,lv).filter(it=>!f||it.name.toLowerCase().includes(f)||it.key.toLowerCase().includes(f));
  const C=AM.cls;const cc=amClassConflicts();
  const row=it=>{const r=C.root.get(it.key);const m=r!=null?C.members.get(r).filter(x=>x!==it.key):[];const direct=m.filter(x=>C.direct.has(amPair(it.key,x))).length;
    const sg=AM.sug.list.filter(s=>s.a===it.key||s.b===it.key).length;
    const chips=(direct?amChip('linked',direct+' explicit'):'')+(m.length>direct?amChip('inferred',(m.length-direct)+' through a chain'):'')+(sg?amChip('suggested',sg+' suggestion(s)'):'')+(r!=null&&cc.has(r)?amChip('conflict','two members from '+cc.get(r).join(', ')):'');
    return '<div class="amrow'+(it.key===AM.src.id?' on':'')+'" data-key="'+esc(it.key)+'" data-tip="'+esc(amLabel(it.key)+(it.nospa?'\nNot used by any SPA':'')+(lv==='spa'?'\n'+it.n+' direction(s)':'\n'+it.n+' frame(s)'))+'">'+
      '<span class="amname">'+esc(it.name)+'</span>'+(it.nospa?'<span class="amchip am-none">no SPA</span>':'')+chips+'</div>'};
  const src=AM.src.id&&amExists(AM.src.id)?AM.src.id:null;
  $('#amsrc').innerHTML='<div class="amsrchead"><b>'+esc(AM_GAMES[g].label)+'</b> \u2022 '+({spa:'SPA animations',spf:'SPF frame groups',loose:'loose frames'}[lv]||lv)+' ('+items.length+')</div>'+
    '<div id="amprevwrap">'+(src?'<canvas id="amsrccv"></canvas>'+amProgHTML()+'<div class="amprevname">'+esc(amLabel(src))+'</div><div id="amsrcinfo" class="amdim"></div>':'<div class="amdim">Pick a source on the list below.</div>')+'</div>'+
    '<div id="amlist">'+items.map(row).join('')+'</div>';
  if(src){const c=amMountPreview($('#amsrccv'),src,230,230);if(c){c.src=true;const sq=c.seq;
    $('#amsrcinfo').textContent=(sq.dir!=null?'Direction '+AM_DIRN[sq.dir]+(sq.same?'':' (no '+AM_DIRN[AM.dir]+' in this animation)')+' \u2022 ':'')+sq.f.length+' steps \u2022 frames '+amUniq(sq.f).slice(0,10).join(', ')+(amUniq(sq.f).length>10?'\u2026':'')}}
  $$('#amlist .amrow').forEach(r=>r.onclick=()=>{AM.src.id=r.dataset.key;amRender()});
  const on=$('#amlist .amrow.on');if(on)on.scrollIntoView({block:'nearest'})}
function amCard(srcKey,it){
  const st=it.st,s=it.sug;let extra='';
  if(st==='inferred'&&it.chain)extra='via '+it.chain.map(k=>amLabel(k)).join(' \u2192 ');
  if(st==='suggested')extra=(s.why||[]).join('\n')+(s.conflict?'\nConflict with: '+(s.cwhy||''):'');
  if(st==='candidate')extra='census score '+(Math.round(it.score*100)/100);
  const btns=st==='linked'?'<button class="amunlink" data-ico="unlink" data-ico-lock data-tip="Remove this explicit link (classes are recomputed)">Unlink</button>':
    st==='suggested'?'<button class="amappr" data-ico="check" data-ico-lock data-tip="Approve: make this suggestion an explicit link">Approve</button><button class="amrej" data-ico="x" data-ico-lock data-tip="Dismiss this suggestion (remembered in the file)">Dismiss</button>':
    st==='inferred'?'<button class="amlink" data-ico="link" data-ico-lock data-tip="Also store this pair as an explicit link (it is already linked through the chain)">Link</button>':
    '<button class="amlink" data-ico="link" data-ico-lock data-tip="Link this target to the source (approved)">Link</button>';
  return '<div class="amcard am-c-'+st+(s&&s.conflict?' am-c-conflict':'')+(it.picked?' am-c-picked':'')+'" data-key="'+esc(it.key)+'" data-picked="'+(it.picked?'1':'0')+'"><div class="amcv"><canvas></canvas>'+amProgHTML()+'</div>'+
    '<div class="amcname" data-tip="'+esc(amLabel(it.key)+(extra?'\n'+extra:''))+'">'+esc(it.name)+'</div>'+
    '<div class="amchips">'+amChip(st,extra)+(st==='suggested'&&s&&s.conf?'<span class="amconfc am-conf-'+s.conf+'" data-tip="Auto guess confidence">'+s.conf+'</span>':'')+(s&&s.conflict?amChip('conflict',s.cwhy||''):'')+(st==='inferred'&&it.chain?'<span class="amchain">via '+esc(it.chain.slice(1,-1).map(k=>amLabel(k)).join(' \u2192 '))+'</span>':'')+'</div>'+
    '<div class="ambtns">'+btns+'</div></div>'}
function amOptions(g,all){const G=AM.G[g];const lab=it=>{const p=amParse(it.key);if(p.kind==='spf'){const s=G.spfById[p.id];return it.name+(s&&s.named?' ('+s.start+(s.end>s.start?'\u2013'+s.end:'')+')':'')}return it.name+(it.name!==p.id?' ('+p.id+')':'')};
  const opt=it=>'<option value="'+esc(it.key)+'">'+esc(lab(it))+'</option>';
  if(AM.level!=='spf')return all.map(opt).join('');
  const nm=all.filter(it=>it.named),rg=all.filter(it=>!it.named);
  return (nm.length?'<optgroup label="Named SPF groups">'+nm.map(opt).join('')+'</optgroup>':'')+(rg.length?'<optgroup label="Frame ranges (no SPF name in the game data)">'+rg.map(opt).join('')+'</optgroup>':'')}
function amPickedItem(src,g){
  const key=AM.picks&&AM.picks[g];if(!key)return null;
  const ps=amParse(src),p=amParse(key);
  if(p.game!==g||p.kind!==ps.kind||!amExists(key))return null;
  const it=amItems(g,AM.level).find(x=>x.key===key);if(!it)return null;
  const st=amStatus(src,key);
  if(!st.st||st.st==='none')st.st='candidate';
  const score=amHintScore(src,key)+(amBase(it.name)===amBase(ps.id)?0.6:0);
  return {...it,...st,score,picked:true}}
function amRenderCols(){
  const src=AM.src.id&&amExists(AM.src.id)?AM.src.id:null;const el=$('#amcols');
  if(!src){el.innerHTML='<div class="amdim">Pick a source animation on the left.</div>';return}
  const kind=amParse(src).kind;
  if(AM.picks)for(const g of Object.keys(AM.picks)){const k=AM.picks[g],p=amParse(k);if(p.kind!==kind||!amExists(k))delete AM.picks[g]}
  const games=AM_ORDER.filter(g=>g!==AM.src.game);
  el.innerHTML=games.map(g=>{const c=amCandidates(src,g);const picked=amPickedItem(src,g);const pk=picked&&picked.key;
    const drop=arr=>pk?arr.filter(it=>it.key!==pk):arr;
    const sec=(t,arr)=>arr.length?'<div class="amsec">'+t+'</div>'+arr.map(it=>amCard(src,it)).join(''):'';
    return '<section class="amcol" data-game="'+g+'"><h3>'+esc(AM_GAMES[g].label)+' <span class="amdim">'+c.linked.length+' linked'+(c.sugg.length?' \u2022 '+c.sugg.length+' suggested':'')+'</span></h3>'+
      '<div class="amother"><select class="ampick" data-tip="Show and play any '+esc(AM_GAMES[g].label)+' '+({spa:'animation',spf:'frame group',loose:'loose frame'}[AM.level]||'item')+', then Link it"><option value="">Other '+esc(AM_GAMES[g].label)+'\u2026</option>'+
      amOptions(g,c.all)+'</select><button class="amlinkpick" data-ico="link" data-ico-lock data-tip="Link the picked one to the source">Link</button></div>'+
      sec('Picked',picked?[picked]:[])+sec('Linked',drop(c.linked))+sec('Suggested',drop(c.sugg))+sec('Candidates',drop(c.cand))+
      (c.linked.length+c.sugg.length+c.cand.length+(picked?1:0)?'':'<div class="amdim">No candidates yet. Pick one above.</div>')+'</section>'}).join('');
  $$('#amcols .amcard').forEach(card=>{const k=card.dataset.key;amMountPreview(card.querySelector('canvas'),k,200,200);
    const q=s=>card.querySelector(s);
    if(q('.amlink'))q('.amlink').onclick=()=>amLink(src,k);
    if(q('.amunlink'))q('.amunlink').onclick=()=>amUnlink(src,k);
    if(q('.amappr'))q('.amappr').onclick=()=>{const s=AM.sug.byPair.get(amPair(src,k));if(s)amApproveSug(s)};
    if(q('.amrej'))q('.amrej').onclick=()=>amReject(src,k)});
  $$('#amcols .amcol').forEach(col=>{const g=col.dataset.game,b=col.querySelector('.amlinkpick'),s=col.querySelector('.ampick');
    if(AM.picks[g]&&[...s.options].some(o=>o.value===AM.picks[g]))s.value=AM.picks[g];
    s.onchange=()=>{if(s.value)AM.picks[g]=s.value;else delete AM.picks[g];amRender()};
    b.onclick=()=>{if(s.value)amLink(src,s.value);else amHint('Pick a target in the list first.')}})}
function amRenderLinks(){
  const C=AM.cls,lv=AM.level,kind=amKind(lv),cc=amClassConflicts();
  const cls=[...C.members.entries()].filter(([,m])=>amParse(m[0]).kind===kind);
  const clsHTML=cls.map(([r,m])=>{const inf=[];for(let i=0;i<m.length;i++)for(let j=i+1;j<m.length;j++){if(!C.direct.has(amPair(m[i],m[j]))&&amParse(m[i]).game!==amParse(m[j]).game){const ch=amChain(m[i],m[j]);inf.push('<li>'+amChip('inferred')+' '+esc(amLabel(m[i]))+' \u2194 '+esc(amLabel(m[j]))+' <span class="amchain">via '+esc(ch.slice(1,-1).map(k=>amLabel(k)).join(' \u2192 '))+'</span></li>')}}
    return '<div class="amclass'+(cc.has(r)?' am-c-conflict':'')+'"><div class="ammembers">'+m.map(k=>'<button class="ammem" data-key="'+esc(k)+'" data-ico-lock data-tip="Show '+esc(amLabel(k))+' as the source">'+esc(amLabel(k))+'</button>').join('')+(cc.has(r)?amChip('conflict','two or more members from '+cc.get(r).join(', ')):'')+'</div>'+(inf.length?'<ul>'+inf.join('')+'</ul>':'')+'</div>'}).join('');
  const sug=AM.sug.list.filter(s=>lv==='loose'?(s.kind==='frame'&&amIsLoose(s.a)&&amIsLoose(s.b)):(s.kind===kind||(lv==='spf'&&s.kind==='frame')));
  const show=sug.slice(0,60);
  const sugHTML=show.map(s=>'<li data-pair="'+esc(amPair(s.a,s.b))+'">'+amChip('suggested',s.why.join('\n'))+(s.conflict?amChip('conflict',s.cwhy||''):'')+(s.conf?' <span class="amconfc am-conf-'+s.conf+'" data-tip="Auto guess confidence">'+s.conf+'</span>':'')+' <span class="amkind">'+s.kind.toUpperCase()+'</span> '+esc(amLabel(s.a))+' \u2194 '+esc(amLabel(s.b))+' <span class="amdim">'+esc(s.why[0]||'')+'</span> '+
    '<button class="amsappr" data-ico="check" data-ico-lock data-tip="Approve this suggestion">Approve</button><button class="amsrej" data-ico="x" data-ico-lock data-tip="Dismiss this suggestion">Dismiss</button></li>').join('');
  $('#amlinks').innerHTML='<h3>Linked classes ('+({spa:'SPA',spf:'SPF',loose:'loose frames'}[lv]||lv)+') <span class="amdim">'+cls.length+'</span></h3>'+(clsHTML||'<div class="amdim">No links at this level yet.</div>')+
    '<h3>Suggestions <span class="amdim">'+sug.length+(sug.length>show.length?' (first '+show.length+')':'')+'</span> '+
      '<button id="amapprall" data-ico="check" data-ico-lock data-tip="Approve every suggestion at every level (SPA, SPF and frame) that is not in conflict. Asks first with the count; Ctrl+Z undoes the batch">Approve all ('+AM.sug.list.filter(s=>!s.conflict).length+')</button>'+
      '<button id="amapprlv" data-ico="check" data-ico-lock data-tip="Approve the suggestions listed here (this level) that are not in conflict">Approve this level ('+sug.filter(s=>!s.conflict).length+')</button></h3>'+(sugHTML?'<ul class="amsugs">'+sugHTML+'</ul>':'<div class="amdim">None. Link two animations, SPF groups or loose frames and the related links are suggested here.</div>');
  $$('#amlinks .ammem').forEach(b=>b.onclick=()=>{const p=amParse(b.dataset.key);AM.src={game:p.game,id:b.dataset.key};AM.level=p.kind==='frame'?'loose':p.kind;amRender()});
  $('#amapprall').onclick=()=>amApproveAll(null);$('#amapprlv').onclick=()=>amApproveAll(null,sug);
  $$('#amlinks .amsugs li').forEach(li=>{const s=AM.sug.byPair.get(li.dataset.pair);li.querySelector('.amsappr').onclick=()=>amApproveSug(s);li.querySelector('.amsrej').onclick=()=>amReject(s.a,s.b)})}

/* ---------- wiring ---------- */
function amWire(){
  $('#ambtn').onclick=()=>AM.open?requestView('sheet'):requestView('am');
  $$('#amlevel button').forEach(b=>b.onclick=()=>{if(AM.level===b.dataset.lv)return;AM.level=b.dataset.lv;
    if(AM.src.id){const p=amParse(AM.src.id);const G=AM.G[p.game];let k=null;
      if(G&&AM.level==='spf'&&p.kind==='spa'){const gs=[...(G.spaGroups.get(p.id)||[])];if(gs.length)k=amKey(p.game,'spf',gs[0])}
      if(G&&AM.level==='spa'&&p.kind==='spf'){const ss=[...(G.groupSpas.get(p.id)||[])];if(ss.length)k=amKey(p.game,'spa',ss[0])}
      if(G&&AM.level==='spf'&&p.kind==='frame'){const id=G.groupOf.get(+p.id);if(id)k=amKey(p.game,'spf',id)}
      if(G&&AM.level==='loose'&&p.kind==='frame'&&G.looseSet.has(+p.id))k=AM.src.id;
      if(G&&AM.level==='loose'&&p.kind==='spf'){const s=G.spfById[p.id];if(s){const f=G.loose.find(x=>x>=s.start&&x<=s.end);if(f!=null)k=amKey(p.game,'frame',f)}}
      AM.src.id=k||(amItems(AM.src.game,AM.level)[0]||{}).key||null}
    amRender()});
  $('#amgame').onchange=()=>{AM.src.game=$('#amgame').value;const it=amItems(AM.src.game,AM.level);AM.src.id=amDefault(it);amRender()};
  $('#amfilter').oninput=()=>{AM.filter=$('#amfilter').value;amRenderSide()};$('#amfilter').onkeydown=e=>{if(e.key==='Escape'){e.stopPropagation();e.target.blur()}};
  const dirs=$('#amdirs');const lay=['NW','N','NE','W','','E','SW','S','SE'];
  dirs.innerHTML=lay.map(n=>n?'<button data-d="'+AM_DIRN.indexOf(n)+'" data-tip="Preview direction '+n+' (all previews follow it)"><span class="dlab">'+n+'</span></button>':'<span class="compass-mid"></span>').join('');
  $$('#amdirs button').forEach(b=>b.onclick=()=>{AM.dir=b.dataset.d;amRestart();amRender()});
  $('#amplay').onclick=()=>{AM.playing=!AM.playing;AM.last=0;amSyncPlay()};
  $('#amrestart').onclick=()=>amRestart();
  $('#amstep').onclick=()=>amStep();
  $('#amspeed').onchange=()=>{AM.speed=+$('#amspeed').value||1};$('#ampal').onchange=()=>{AM.palMode=$('#ampal').value;if($('#palmode')){$('#palmode').value=AM.palMode;S.palPicked=1;setPal()}amApplyPal()};$('#amsize').onchange=()=>{AM.size=+$('#amsize').value||0;amLayout()};
  $('#amdl').onclick=()=>{if(AM.map)dl(AM_FILE,amText())};
}
function amKeyDown(e){
  if(!$('#modal').hidden){if(leaveModalKey(e))return;if(e.key==='Escape')$('#modal').hidden=true;return}
  const typ=e.target&&(e.target.tagName==='INPUT'&&e.target.type==='text'||e.target.tagName==='TEXTAREA');if(typ){if(e.key==='Escape')e.target.blur();return}
  if(e.ctrlKey||e.metaKey)return;
  if(e.key==='Escape'){requestView('sheet');return}
  if(e.key===' '){e.preventDefault();AM.playing=!AM.playing;AM.last=0;amSyncPlay();return}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();const rows=$$('#amlist .amrow');const i=rows.findIndex(r=>r.dataset.key===AM.src.id);
    const j=Math.max(0,Math.min(rows.length-1,i+(e.key==='ArrowDown'?1:-1)));if(rows[j]){AM.src.id=rows[j].dataset.key;amRender()}return}
}
function amHelp(){modal('<h2>Animation Map</h2><ul>'+
 '<li><b>What it is</b>: links between the animations of 93G, 94G, 94S and 95 PC, in every direction (94G \u2194 93G / 94S / 95 PC, 95 PC \u2194 93G / 94G / 94S, and so on). The 93G set is the 93G exclusives plus the 93G animation tables. 93S was dropped, so a \u201c93S\u201d link in a note means 93G.</li>'+
 '<li><b>Pick a source</b>: the left-hand list, the <b>Source</b> dropdown and the SPA / SPF / Loose frames buttons default to the game in the header <b>Game</b> menu (filtered options such as “95 PC exclusives” map to that base game). The other three games are the comparison columns, 94G included, and every pair can be linked. Source can still be changed in the map without switching the Game menu. The preview plays the source; the three other games show as columns: <b>Linked</b>, <b>Suggested</b> and <b>Candidates</b> (ranked by census frame matches and by name), each with a preview. Picking an item in a column\'s <b>Other …</b> menu immediately shows and plays it as a <b>Picked</b> preview card with a Link button, at SPA, SPF and Loose levels. All previews use the same direction (compass) and the same clock, so they play in sync. Each preview shows its <b>step count</b>; animations with more than one step also show a timing-aware loop bar with notches at each step, following Pause, Step, Restart and Speed. <b>Restart</b> starts them together, <b>Step</b> pauses and steps the source one step.</li>'+
 '<li><b>SPA, SPF or Loose frames</b>: map whole animations (SPA), frame groups (SPF), or <b>Loose frames</b> (frames not referenced by any SPA in the game data; listed individually even when they sit inside a named SPF range). 95 PC loose frames respect the exclusives filter (the same subset the sheet shows). Named SPF groups come from the game data; frames with no SPF name are shown as frame ranges (<code>frames 406\u2013409</code>, id <code>#406-409</code>).</li>'+
 '<li><b>Link</b> / <b>Unlink</b>: a link is stored as an explicit, approved edge. Links are <b>transitive</b>: the classes are computed with union-find, so 93G\u201394G plus 94G\u201395 PC shows 93G and 95 PC as <i>inferred</i>, with the chain. Unlinking an edge recomputes the classes. An inferred pair cannot be unlinked directly: unlink one link of its chain.</li>'+
 '<li><b>SPA and SPF influence each other</b>: linking two SPAs suggests links between their frames and SPF groups (frames paired in sequence order for each direction both have). Linking SPF groups suggests links for the SPAs that use them when all, or most (at least half both ways), of their groups link. Suggestions show as <i>suggested</i> until you <b>Approve</b> or <b>Dismiss</b> them; a dismissed one is remembered.</li>'+
 '<li><b>Conflicts</b> are flagged: a node suggested or linked to two different nodes of the same game, or a class holding two members of one game.</li>'+
 '<li><b>Keys</b>: <kbd>\u2191</kbd> / <kbd>\u2193</kbd> step the source list, <kbd>Space</kbd> plays or pauses, <kbd>Esc</kbd> goes back to the sheet (and asks to save if there is unsaved work), <kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Y</kbd> undo and redo link edits, <kbd>Ctrl</kbd>+<kbd>S</kbd> or <kbd>Cmd</kbd>+<kbd>S</kbd> saves.</li>'+
 '<li><b>Save</b> (header button, <kbd>Ctrl</kbd>+<kbd>S</kbd>) writes <code>data/anim_map.json</code> (only when a link changed). <b>Download map</b> saves a copy. Tag and zones files are not touched.</li>'+
 '<li><b>Palette</b> stays in sync with the header <b>Colours</b> control, team jerseys included. Each column uses that palette native or ported through <code>palettes/zone_map.json</code> / the PC to Genesis map. Unmapped zones keep that system\'s zone-view colour. A 95 PC team palette has no map onto 94G / 93G / 94S (one Genesis zone stands for several PC zones); those columns stay on zone-view colours \u2014 the tooltip says so.</li>'+
 '<li>Colours: linked = blue, inferred = violet dashed, suggested = amber dashed, conflict = orange with \u26a0. No red or green.</li></ul>')}
amWire();
