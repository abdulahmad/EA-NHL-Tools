"""Headless check of the Colour Zones view + sample 23 (samples/23_94g_colour_zones.png, 1000 px wide).
Needs serve.py running on 127.0.0.1:8765 and playwright. Save requests are intercepted, so nothing on disk changes."""
import os,glob,json,hashlib
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'samples')
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
PIX="""(f)=>{const fr=S.frames[f];let h=0;for(const v of fr.px)h=(h*31+v)>>>0;return h}"""
# screen position (canvas px) of pixel i in frame f
POS="""([f,i])=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const x=i%fr.w,y=(i/fr.w)|0;
  return [CZ.ox+(sx+x+.5)*CZ.z, CZ.oy+(sy+y+.5)*CZ.z]}"""
FIND="""([f,v])=>{const fr=S.frames[f],w=fr.w,h=fr.h,px=fr.px;for(let i=0;i<px.length;i++){if(px[i]!==v)continue;const x=i%w,y=(i/w)|0;if(x>0&&x<w-1&&y>0&&y<h-1&&px[i-1]===v&&px[i+1]===v&&px[i-w]===v&&px[i+w]===v)return i}return px.findIndex(x=>x===v)}"""
with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.add_init_script("try{localStorage.removeItem('nhl-sprite-tagger-cz-dim')}catch(e){}")
    puts=[]
    def route(r):
        puts.append((r.request.url.split('/save/data/')[1],r.request.post_data));r.fulfill(status=200,body='{}',content_type='application/json')
    pg.route('**/save/data/**',route)
    pg.goto(U+'?game=95PC');pg.wait_for_selector('.cell',timeout=30000)
    layers=pg.eval_on_selector_all('#layer option','o=>o.map(x=>x.value)')
    ok('shoulder_patch' not in layers and 'gloves' not in layers,'95 PC: region layers hidden from Layer list '+str(layers))
    ok(pg.is_disabled('#czbtn'),'95 PC: Colour Zones button disabled (Genesis only)')
    ok(pg.evaluate("()=>Object.values(S.tags.frames).filter(e=>e.regions).length")==802,'95 PC: saved shoulder-patch region data still in memory (802 frames), untouched')
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    tags0=pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags");ok(tags0,'94G: tag text baseline equals loaded file serialisation')
    first=pg.evaluate("()=>S.order.slice(0,12)")
    h0=[pg.evaluate(PIX,f) for f in first]
    # select 12 frames in the sheet, then open Colour Zones on the selection
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first)
    pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    ok(pg.evaluate("()=>CZ.open&&CZ.frames.length")==12,'view opens with the 12 selected frames')
    pg.evaluate("()=>{$('#czcols').value=4;$('#czcols').dispatchEvent(new Event('change'))}");pg.wait_for_timeout(100)
    # zoom: select + buttons; mouse wheel zooms around the cursor; trackpad two-finger
    # (dx,dy or small pixel deltas) and horizontal wheel still pan; pinch / Ctrl+wheel zoom
    pg.select_option('#czzsel','48');ok(pg.evaluate('()=>CZ.z')==48,'zoom 48x via the zoom list')
    pg.click('#czzout');ok(pg.evaluate('()=>CZ.z')==40,'zoom - button steps down (40x)')
    z0,ox0,oy0=pg.evaluate('()=>[CZ.z,CZ.ox,CZ.oy]')
    box=pg.query_selector('#czcv').bounding_box()
    pg.mouse.move(box['x']+300,box['y']+200)
    pg.mouse.wheel(40,80);pg.wait_for_timeout(50)
    pan=pg.evaluate('()=>[CZ.z,CZ.ox,CZ.oy]')
    ok(pan[0]==z0 and pan[1]==ox0-40 and pan[2]==oy0-80,'plain wheel / two-finger scroll pans (dx,dy) and does not zoom (z %s ox %s oy %s)'%(pan[0],pan[1]-ox0,pan[2]-oy0))
    pg.mouse.wheel(-25,0);pg.wait_for_timeout(30)
    ok(pg.evaluate('()=>CZ.ox')==ox0-15,'horizontal wheel / trackpad deltaX pans the view')
    # small vertical-only pixel deltas (trackpad) still pan, and do not zoom
    ox1,oy1,z1=pg.evaluate('()=>[CZ.ox,CZ.oy,CZ.z]')
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      cv.dispatchEvent(new WheelEvent('wheel',{deltaY:20,deltaX:0,deltaMode:0,ctrlKey:false,clientX:r.left+300,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    tiny=pg.evaluate('()=>[CZ.z,CZ.ox,CZ.oy]')
    ok(tiny[0]==z1 and tiny[1]==ox1 and tiny[2]==oy1-20,'small vertical pixel deltas still pan (z %s oy %+d)'%(tiny[0],tiny[2]-oy1))
    # Mouse wheel (vertical notches, no deltaX): zoom around the cursor, not pan
    before=pg.evaluate("()=>{const mx=300,my=200;const wx=(mx-CZ.ox)/CZ.z,wy=(my-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy}}")
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      cv.dispatchEvent(new WheelEvent('wheel',{deltaY:120,deltaX:0,deltaMode:0,ctrlKey:false,clientX:r.left+300,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    after=pg.evaluate("()=>{const mx=300,my=200;const wx=(mx-CZ.ox)/CZ.z,wy=(my-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy}}")
    ok(after['z']==32,'mouse wheel zooms out one list step around the cursor (40x -> %dx)'%after['z'])
    ok(abs(after['wx']-before['wx'])<0.6 and abs(after['wy']-before['wy'])<0.6,'mouse wheel zooms around the cursor (world %s,%s stayed near %s,%s)'%(after['wx'],after['wy'],before['wx'],before['wy']))
    pg.evaluate("()=>czZoomTo(40,300,200)")
    # Ctrl+wheel (and trackpad pinch, which browsers send as a ctrlKey wheel): one large notch steps the allowed list
    pg.keyboard.down('Control');pg.mouse.wheel(0,300);pg.keyboard.up('Control');pg.wait_for_timeout(50)
    ok(pg.evaluate('()=>CZ.z')==32,'Ctrl+wheel zooms out around the cursor (32x)')
    # small pinch-like ctrlKey deltas accumulate and pass through integer zoom, not a whole list step
    pg.evaluate("()=>czZoomTo(8,200,200)")
    before=pg.evaluate("()=>{const wx=(200-CZ.ox)/CZ.z,wy=(200-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy,ox:CZ.ox,oy:CZ.oy}}")
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      for(let i=0;i<3;i++)cv.dispatchEvent(new WheelEvent('wheel',{deltaY:-15,deltaX:0,deltaMode:0,ctrlKey:true,clientX:r.left+200,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    mid=pg.evaluate('()=>CZ.z')
    ok(mid in (8,9),'small pinch deltas do not jump a whole zoom-list step from 8x (now %dx)'%mid)
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      for(let i=0;i<8;i++)cv.dispatchEvent(new WheelEvent('wheel',{deltaY:-15,deltaX:0,deltaMode:0,ctrlKey:true,clientX:r.left+200,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    after=pg.evaluate("()=>{const wx=(200-CZ.ox)/CZ.z,wy=(200-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy}}")
    ok(9<=after['z']<=14 and after['z']==int(after['z']),'small pinch deltas zoom smoothly through integer steps (8x -> %dx)'%after['z'])
    ok(abs(after['wx']-before['wx'])<0.6 and abs(after['wy']-before['wy'])<0.6,'pinch / Ctrl+wheel zooms around the cursor (world %s,%s stayed near %s,%s)'%(after['wx'],after['wy'],before['wx'],before['wy']))
    pg.click('#czfit');z=pg.evaluate('()=>CZ.z');ok(1<=z<=48,'Fit sets %dx'%z)
    pg.click('#helpbtn');ht=pg.inner_text('#modalbox').lower();ok('pinch' in ht and 'mouse' in ht and 'wheel' in ht and 'two-finger' in ht,'Help describes mouse-wheel zoom, pinch-to-zoom and two-finger pan');ok('apply immediately' in ht and 'current sprite' in ht and 'heavy' in ht and 'lighter' in ht and 'dim' in ht and 'shared sub-names' in ht and 'shift' in ht and 'no sub-name' in ht and ('cmd' in ht or 'browser' in ht),'Help describes auto-apply, current-sprite px counts, heavy/lighter hover, the Dim slider, shared sub-names, C/S hover keys and Ctrl/Cmd+S');pg.keyboard.press('Escape')
    sm=pg.evaluate("()=>{const c=$('#czcv').getContext('2d');return c.imageSmoothingEnabled}");ok(sm is False,'nearest-neighbour drawing (imageSmoothingEnabled=false)')
    # pan with Hand tool (Space-drag and middle-drag use the same pan path)
    pg.keyboard.press('h');ox=pg.evaluate('()=>CZ.ox');cv=pg.query_selector('#czcv').bounding_box()
    pg.mouse.move(cv['x']+300,cv['y']+300);pg.mouse.down();pg.mouse.move(cv['x']+260,cv['y']+280,steps=4);pg.mouse.up()
    ok(pg.evaluate('()=>CZ.ox')==ox-40,'Hand tool pans the view')
    pg.click('#czfit')
    # highlight zone 43, then ctrl-click 34 for multi-select
    pg.click('#czzones .czrow[data-i="43"]');ok(pg.evaluate('()=>CZ.hl')==[43],'click highlights zone 43')
    pg.click('#czzones .czrow[data-i="34"]',modifiers=['Control']);ok(pg.evaluate('()=>CZ.hl')==[43,34],'Ctrl+click adds zone 34 (multi-select)')
    pg.click('#czzones .czrow[data-i="43"]',modifiers=['Control']);pg.click('#czzones .czrow[data-i="43"]',modifiers=['Control'])
    f=first[0];i43=pg.evaluate(FIND,[f,43]);i34=pg.evaluate(FIND,[f,34])
    # any other zone in this sprite (not 34/43) so Dim can be checked on a real pixel
    other=pg.evaluate("(f)=>{const px=S.frames[f].px,w=S.frames[f].w,h=S.frames[f].h;for(let i=0;i<px.length;i++){const v=px[i];if(v===S.tr||v===34||v===43)continue;const x=i%w,y=(i/w)|0;if(x>0&&x<w-1&&y>0&&y<h-1&&px[i-1]===v&&px[i+1]===v&&px[i-w]===v&&px[i+w]===v)return [v,i]}for(let i=0;i<px.length;i++){const v=px[i];if(v!==S.tr&&v!==34&&v!==43)return [v,i]}return [null,-1]}",f)
    z38,i38=other
    ok(i38>=0,'found a non-highlighted zone %s pixel to test dimming'%z38)
    pg.mouse.move(500,4);pg.wait_for_timeout(100)
    def px(i,ff=None):
        x,y=pg.evaluate(POS,[ff or f,i]);return pg.evaluate("([x,y])=>{const c=$('#czcv');const d=c.getContext('2d').getImageData(Math.floor(x*devicePixelRatio),Math.floor(y*devicePixelRatio),1,1).data;return [d[0],d[1],d[2]]}",[x,y]),(x,y)
    c34,_=px(i34);c43,_=px(i43);c38,_=px(i38)
    ok(c34==[255,212,0],'zone 34 pixels drawn yellow (first highlight) %s'%c34)
    ok(c43==[0,229,255],'zone 43 pixels drawn cyan (second highlight) %s'%c43)
    ok(max(c38)<90 and c38[0]==c38[1]==c38[2],'other zones dimmed to dark grey at Dim 100%% %s'%c38)
    dimui=pg.evaluate("()=>({min:+$('#czdimamt').min,max:+$('#czdimamt').max,val:+$('#czdimamt').value,lab:$('#czdimamtv').textContent})")
    ok(dimui=={'min':0,'max':100,'val':100,'lab':'100%'},'Dim slider is 0-100 and starts at 100%% %s'%dimui)
    pg.evaluate("()=>{$('#czdimamt').value=0;$('#czdimamt').dispatchEvent(new Event('input'));CZ.ver++;czPaint()}")
    c38_0,_=px(i38)
    pal38=pg.evaluate('(z)=>S.pal[z]',z38)
    ok(c38_0==pal38,'Dim 0%% leaves non-picked pixels in their real colour %s (pal %s)'%(c38_0,pal38))
    ok(pg.evaluate("()=>localStorage.getItem('nhl-sprite-tagger-cz-dim')")=='0','Dim slider value is saved in localStorage')
    pg.evaluate("()=>{$('#czdimamt').value=100;$('#czdimamt').dispatchEvent(new Event('input'));CZ.ver++;czPaint()}")
    c38,_=px(i38)
    ok(max(c38)<90 and c38[0]==c38[1]==c38[2],'Dim 100%% restores full dimming %s'%c38)
    # make zone 43 the active zone, name it and add sub-names
    pg.click('#czzones .czrow[data-i="43"]');ok(pg.evaluate('()=>CZ.act')==43 and pg.evaluate('()=>CZ.hl')==[43],'plain click makes 43 the only highlight + active zone')
    pg.fill('#czzname','jersey medium');pg.press('#czzname','Enter');pg.click('#czinfo')
    for nm in ['helmet','socks','jersey body']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(50)
    zs=pg.evaluate('()=>S.cz.zones[43]');ok(zs['name']=='jersey medium' and [s['name'] for s in zs['subs']]==['helmet','socks','jersey body'],'zone 43 name + 3 sub-names stored '+json.dumps(zs))
    # picking a sub-name selects the pixels it already covers (none yet)
    pg.click('#czsubs .czsub[data-key="43/s1"]',position={'x':4,'y':8});ok(pg.evaluate('()=>CZ.sub')=='43/s1','sub-name "helmet" is the current label')
    ok(pg.evaluate('()=>czSelCount()')==0,'a new empty sub-name selects 0 px')
    ok(pg.is_visible('#czsubact') and pg.is_visible('#czsubs .czsub[data-key="43/s1"] .czactchip'),'active sub-name has an obvious indicator')
    # Magic auto-applies to the active sub-name (no Apply click)
    pg.keyboard.press('w');_,(x,y)=px(i43);pg.mouse.click(cv['x']+x,cv['y']+y)
    n=pg.evaluate('()=>czSelCount()');ok(n>0,'Magic select picks %d connected zone-43 px'%n)
    lab=pg.evaluate("(f)=>S.cz.labels[f]&&S.cz.labels[f]['43/s1']",f)
    ok(lab and lab['state']=='approved' and sum(r[1] for r in lab['runs'])==n,'Magic auto-applies those pixels as "helmet" (approved, no Apply click)')
    pg.keyboard.press('Control+z');ok(not pg.evaluate("(f)=>S.cz.labels[f]&&S.cz.labels[f]['43/s1']",f),'Ctrl+Z undoes the auto-applied label as one step')
    pg.keyboard.press('Control+y');lab=pg.evaluate("(f)=>S.cz.labels[f]&&S.cz.labels[f]['43/s1']",f)
    ok(lab and sum(r[1] for r in lab['runs'])==n,'Ctrl+Y redoes the auto-applied label')
    # px count is the current (active) frame only; game-wide total is in the tooltip
    pg.evaluate("(f)=>{CZ.actF=f;czPanel()}",f)
    here=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="43/s1"] .czn');return n?n.textContent:null}""")
    tip=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="43/s1"] .czn');return n?n.getAttribute('data-tip'):null}""")
    ok(here==('%d px'%n),'sub-name px count is this sprite only (%s, expected %d px)'%(here,n))
    ok(tip and 'Game-wide' in tip and str(n) in tip,'tooltip carries the game-wide total: %s'%tip)
    other=pg.evaluate("()=>CZ.frames.find(ff=>ff!==CZ.actF)")
    if other is not None:
        pg.evaluate("(f)=>{CZ.actF=f;czPanel()}",other)
        here2=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="43/s1"] .czn');return n?n.textContent:null}""")
        tip2=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="43/s1"] .czn');return n?n.getAttribute('data-tip'):null}""")
        ok(here2=='0 px','a sprite with no labels for that sub-name shows 0 px (got %s)'%here2)
        ok(tip2 and 'Game-wide' in tip2 and str(n) in tip2,'0 px row still keeps the game-wide total in the tooltip: %s'%tip2)
        pg.evaluate("(f)=>{CZ.actF=f;czPanel()}",f)
    # picking the sub-name again selects the pixels already assigned in visible sprites
    pg.evaluate("()=>{CZ.sub=null;CZ.sel.clear();czPanel()}")
    pg.click('#czsubs .czsub[data-key="43/s1"]',position={'x':4,'y':8})
    ok(pg.evaluate('()=>CZ.sub')=='43/s1' and pg.evaluate('()=>czSelCount()')==n,'picking "helmet" selects its %d already-labelled px'%n)
    # Magic at 16x after panning: click a picked-zone connected block and check the count
    blk=pg.evaluate("""()=>{CZ.sub=null;CZ.sel.clear();czPanel();
      const f=CZ.frames[0],fr=S.frames[f],w=fr.w,seen=new Uint8Array(fr.px.length);let best=[],bestI=-1;
      for(let i=0;i<fr.px.length;i++){
        if(seen[i]||fr.px[i]!==43)continue;const st=[i],a=[];
        while(st.length){const j=st.pop();if(seen[j]||fr.px[j]!==43)continue;seen[j]=1;a.push(j);const x=j%w;
          if(x>0)st.push(j-1);if(x<w-1)st.push(j+1);if(j>=w)st.push(j-w);if(j+w<fr.px.length)st.push(j+w)}
        if(a.length>best.length){best=a;bestI=a[0]}}
      return {f,n:best.length,i:bestI}}""")
    pg.evaluate("""(blk)=>{
      CZ.tool='magic';czTools();
      czZoomTo(16);CZ.ox-=70;CZ.oy-=45;
      const [W,H]=czStageWH();
      const k=CZ.kof.get(blk.f),[sx,sy]=czSpriteXY(k,blk.f),fr=S.frames[blk.f];
      const x=blk.i%fr.w,y=(blk.i/fr.w)|0;
      const cx=CZ.ox+(sx+x+.5)*CZ.z, cy=CZ.oy+(sy+y+.5)*CZ.z;
      if(cx<16||cy<16||cx>W-16||cy>H-16){CZ.ox+=Math.round(W/2-cx);CZ.oy+=Math.round(H/2-cy)}
      czPaint()}""",blk)
    cv16=pg.query_selector('#czcv').bounding_box()
    x,y=pg.evaluate(POS,[blk['f'],blk['i']])
    pg.mouse.click(cv16['x']+x,cv16['y']+y)
    n16=pg.evaluate('()=>czSelCount()')
    ok(blk['n']>1 and n16==blk['n'],'Magic at 16x after pan selects the whole %d-px connected block (got %d)'%(blk['n'],n16))
    pg.click('#czfit');pg.click('#czdesel')
    # restore helmet as the active sub-name for the following select-then-label checks
    pg.click('#czsubs .czsub[data-key="43/s1"]',position={'x':4,'y':8})
    # rectangle select across sprites (add with Shift), then subtract with Alt
    pg.keyboard.press('m');pg.click('#czdesel')
    pg.mouse.move(cv['x']+5,cv['y']+5);pg.mouse.down();pg.mouse.move(cv['x']+cv['width']-5,cv['y']+cv['height']*0.45,steps=5);pg.mouse.up()
    nr=pg.evaluate('()=>[czSelCount(),CZ.sel.size,[...CZ.sel.keys()].every(f=>{const m=CZ.sel.get(f),fr=S.frames[f];return m.every((x,i)=>!x||fr.px[i]===43)})]')
    ok(nr[0]>0 and nr[1]>1 and nr[2],'Rectangle selects %d px over %d sprites, only highlighted zone 43'%(nr[0],nr[1]))
    pg.keyboard.down('Alt');pg.mouse.move(cv['x']+5,cv['y']+5);pg.mouse.down();pg.mouse.move(cv['x']+cv['width']/2,cv['y']+cv['height']*0.45,steps=5);pg.mouse.up();pg.keyboard.up('Alt')
    n2=pg.evaluate('()=>czSelCount()');ok(0<n2<nr[0],'Alt+drag subtracts (%d -> %d px)'%(nr[0],n2))
    pg.keyboard.press('+');ok(pg.evaluate('()=>CZ.mode')=='add','key + sets Add mode');pg.click('#czmodes button[data-mode="replace"]')
    # polygon: 3 points then click the first point
    pg.keyboard.press('l');pg.click('#czdesel');cx,cy=cv['x'],cv['y']
    for (a,b2) in [(20,20),(300,30),(160,330)]:pg.mouse.click(cx+a,cy+b2);pg.wait_for_timeout(30)
    pg.mouse.click(cx+21,cy+21);npo=pg.evaluate('()=>[czSelCount(),CZ.poly]')
    ok(npo[0]>0 and npo[1] is None,'Polygon closes on the first point and selects %d px'%npo[0])
    pg.keyboard.press('Escape');ok(pg.evaluate('()=>czSelCount()')==0,'Esc deselects')
    # pencil: zone-43 pixel takes label "socks"; a zone-38 pixel is refused
    pg.click('#czsubs .czsub[data-key="43/s2"]',position={'x':4,'y':8});pg.keyboard.press('b')
    i43b=pg.evaluate("([f,a])=>{const fr=S.frames[f];return fr.px.findIndex((x,i)=>x===43&&i!==a)}",[f,i43])
    _,(x,y)=px(i43b);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])=='43/s2','Pencil paints one zone-43 pixel as "socks"')
    _,(x,y)=px(i38);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i38]) is None,'Pencil refuses a pixel of another zone (38)')
    # undo / redo
    pg.keyboard.press('Control+z');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])!='43/s2','Ctrl+Z undoes the pencil pixel')
    pg.keyboard.press('Control+y');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])=='43/s2','Ctrl+Y redoes it')
    pg.keyboard.press('e');pg.mouse.click(cx+x,cy+y);_,(x,y)=px(i43b);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b]) is None,'Eraser removes the label')
    # suggested vs approved
    f2=first[1]
    pg.evaluate("(f)=>{const fr=S.frames[f];const a=[];fr.px.forEach((v,i)=>{if(v===43)a.push(i)});czSuggest(f,'43/s3',a);afterEdit();CZ.actF=f;czRefresh()}",f2)
    ok(pg.is_visible('#czside .czappr') and 'suggested' in pg.inner_text('#czside'),'suggested label listed with an Approve button')
    pg.click('#czapprall');ok(pg.evaluate("(f)=>S.cz.labels[f]['43/s3'].state",f2)=='approved','Approve all in sprite marks it approved')
    pg.evaluate("(f)=>{delete S.cz.labels[f];if(CZ.lab)CZ.lab.delete(f);const i=S.frames[f].px.findIndex(v=>v===43);czSuggest(f,'43/s1',[i]);afterEdit();czRefresh()}",first[2])
    pg.click('#cznextsug');ok(pg.evaluate('()=>CZ.actF')==first[2],'Next > jumps to the sprite with suggestions')
    pg.click('#czside .czappr');ok(pg.evaluate("(f)=>S.cz.labels[f]['43/s1'].state",first[2])=='approved','per-label Approve')
    # data integrity
    ok([pg.evaluate(PIX,ff) for ff in first]==h0,'frame pixel data unchanged')
    ok(pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags"),'tag data unchanged by Colour Zones edits')
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    names=[n for n,_ in puts];ok(names==['94g.zones.json'],'Save writes only data/94g.zones.json (not the tag file): %s'%names)
    j=json.loads(puts[0][1]);ok(j['format']=='nhl-sprite-colour-zones' and j.get('version')==2 and '43' in j['zones'] and str(f) in j['labels'],'saved zones file is v2, has zone 43 and labels')
    ok('"runs": [[' in puts[0][1],'runs are written on one line per label')
    ok('groups' in j,'v2 file includes a groups map')
    # --- shared sub-names across several picked zones ---
    # pick three zones present in the first sprite, add "left pant" / "right pant" once
    zs=pg.evaluate("""()=>{const f=CZ.frames[0],px=S.frames[f].px,c={};for(const v of px)if(v!==S.tr)c[v]=(c[v]||0)+1;
      return Object.keys(c).map(Number).sort((a,b)=>c[b]-c[a]).slice(0,3)}""")
    ok(len(zs)==3,'found 3 zones in the first sprite to share: %s'%zs)
    pg.evaluate("""(zs)=>{CZ.hl=zs.slice();CZ.act=zs[0];CZ.sub=null;CZ.sel.clear();czPanel();CZ.ver++;czDraw()}""",zs)
    ok('Shared sub-names spanning' in pg.inner_text('#czside') and pg.is_visible('#czaddsub'),'several picked zones show the shared sub-name editor')
    pg.fill('#cznewsub','left pant');pg.press('#cznewsub','Enter');pg.wait_for_timeout(50)
    pg.fill('#cznewsub','right pant');pg.press('#cznewsub','Enter');pg.wait_for_timeout(50)
    gs=pg.evaluate('()=>S.cz.groups')
    ok(gs and gs.get('g1') and gs['g1']['name']=='left pant' and gs['g1']['zones']==sorted(zs) and gs['g2']['name']=='right pant',
       'shared groups g1/g2 span the picked zones %s'%gs)
    ok(pg.evaluate('()=>CZ.sub')=='g2','the new shared sub-name is active')
    ok(pg.is_visible('#czsubs .czsub[data-key="g1"] .czgrpchip') and 'shared' in pg.inner_text('#czsubs .czsub[data-key="g1"]'),
       'a shared group is marked in the list')
    # Magic with several zones picked floods across all of them
    flood=pg.evaluate("""()=>{
      const f=CZ.frames[0],fr=S.frames[f],w=fr.w,seen=new Uint8Array(fr.px.length);
      const ok=j=>CZ.hl.includes(fr.px[j]);
      let best={n:0,i:-1,zones:[]};
      for(let i=0;i<fr.px.length;i++){
        if(seen[i]||!ok(i))continue;const st=[i],a=[],zs=new Set();
        while(st.length){const j=st.pop();if(seen[j]||!ok(j))continue;seen[j]=1;a.push(j);zs.add(fr.px[j]);
          const x=j%w;if(x>0)st.push(j-1);if(x<w-1)st.push(j+1);if(j>=w)st.push(j-w);if(j+w<fr.px.length)st.push(j+w)}
        if(zs.size>1&&a.length>best.n)best={n:a.length,i:a[0],zones:[...zs].sort((a,b)=>a-b)}}
      return {f, ...best}}""")
    ok(flood['n']>1 and len(flood['zones'])>1,'there is a connected blob of %d px across zones %s'%(flood['n'],flood['zones']))
    pg.evaluate("()=>{CZ.sub=null;CZ.sel.clear();czPanel()}")  # tools only select, to measure flood without auto-apply first
    pg.keyboard.press('w');cvb=pg.query_selector('#czcv').bounding_box()
    pg.click('#czfit');pg.wait_for_timeout(50)
    x,y=pg.evaluate(POS,[flood['f'],flood['i']])
    cvb=pg.query_selector('#czcv').bounding_box()
    pg.mouse.click(cvb['x']+x,cvb['y']+y)
    nF=pg.evaluate('()=>czSelCount()')
    zonesIn=pg.evaluate("""()=>{const s=new Set();for(const[f,m]of CZ.sel){const px=S.frames[f].px;m.forEach((x,i)=>{if(x)s.add(px[i])})}return [...s].sort((a,b)=>a-b)}""")
    ok(nF==flood['n'] and zonesIn==flood['zones'],'Magic with several zones picked selects the whole %d-px multi-shade blob %s (got %d, %s)'%(flood['n'],flood['zones'],nF,zonesIn))
    # auto-apply stores each pixel under its own zone tagged with the shared id
    pg.click('#czsubs .czsub[data-key="g1"]',position={'x':4,'y':8})
    # picking g1 clears sel and selects existing g1 pixels (none); then magic replace+auto-apply
    pg.keyboard.press('w');pg.mouse.click(cvb['x']+x,cvb['y']+y)
    labs=pg.evaluate("""(f)=>{const L=S.cz.labels[f]||{};const out={};for(const k of Object.keys(L))if(k.endsWith('/g1'))out[k]=L[k].runs.reduce((a,r)=>a+r[1],0);return out}""",flood['f'])
    ok(labs and all(k.split('/')[1]=='g1' for k in labs) and sum(labs.values())==flood['n'] and set(int(k.split('/')[0]) for k in labs)==set(flood['zones']),
       'auto-apply stores left-pant pixels under each zone as <index>/g1: %s'%labs)
    # current-frame px count, game-wide in the tooltip
    pg.evaluate("(f)=>{CZ.actF=f;czPanel()}",flood['f'])
    here=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="g1"] .czn');return n?n.textContent:null}""")
    tip=pg.evaluate("""()=>{const n=document.querySelector('#czsubs .czsub[data-key="g1"] .czn');return n?n.getAttribute('data-tip'):null}""")
    ok(here==('%d px'%flood['n']),'shared sub-name px count is this sprite only (%s)'%here)
    ok(tip and 'Game-wide' in tip,'shared sub-name tooltip has the game-wide total: %s'%tip)
    # per-zone subs still exist alongside shared groups
    ok(pg.evaluate("()=>S.cz.zones[43]&&S.cz.zones[43].subs.some(s=>s.name==='helmet')"),'per-zone sub-names are unchanged and still work')
    puts.clear()
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    j2=json.loads(puts[0][1])
    ok(j2['version']==2 and 'g1' in j2['groups'] and j2['groups']['g1']['zones']==sorted(zs) and any(k.endswith('/g1') for k in j2['labels'].get(str(flood['f']),{})),'saved v2 file carries groups and per-zone group labels')
    # C / Shift+C / S while hovering a sprite pixel (any tool); ignored in text fields
    pg.click('#czfit')
    fC=pg.evaluate('()=>CZ.frames[0]')
    pg.evaluate("(f)=>{CZ.tool='magic';CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel.clear();CZ.actF=f;czReveal(f);czTools();czPanel();czDraw()}",fC)
    cv=pg.query_selector('#czcv').bounding_box()
    def hover_pix(f,i):
        x,y=pg.evaluate(POS,[f,i]);pg.mouse.move(cv['x']+x,cv['y']+y);pg.wait_for_timeout(80)
    i43h=pg.evaluate(FIND,[fC,43]);hover_pix(fC,i43h)
    ok(pg.evaluate('()=>CZ.hz')==43,'hovering a zone-43 pixel sets the hover zone before C')
    pg.keyboard.press('c')
    ok(pg.evaluate('()=>CZ.hl')==[43] and pg.evaluate('()=>CZ.act')==43 and pg.evaluate('()=>CZ.tool')=='magic',"C picks the hovered pixel's colour zone with Magic active (same as the swatch)")
    i34h=pg.evaluate(FIND,[fC,34]);hover_pix(fC,i34h)
    pg.keyboard.press('Shift+c')
    ok(pg.evaluate('()=>CZ.hl')==[43,34],'Shift+C adds the hovered zone to the picked set')
    hl0=pg.evaluate('()=>CZ.hl.slice()');pg.click('#czzname');pg.wait_for_timeout(30);pg.keyboard.press('c')
    ok(pg.evaluate('()=>CZ.hl')==hl0 and 'c' in (pg.input_value('#czzname') or '').lower(),'C is ignored while a text field is focused (the letter goes into the field)')
    pg.evaluate("()=>{const n=$('#czzname');if(n)n.blur()}")
    labi=pg.evaluate("(f)=>{const fr=S.frames[f];for(let i=0;i<fr.px.length;i++)if(czGetLab(f,i)==='43/s1')return i;return -1}",fC)
    unli=pg.evaluate("(f)=>{const fr=S.frames[f];for(let i=0;i<fr.px.length;i++)if(fr.px[i]!==S.tr&&!czGetLab(f,i))return i;return -1}",fC)
    ok(labi>=0 and unli>=0,'test pixels: labelled helmet %s and unlabelled %s'%(labi,unli))
    pg.evaluate("()=>{CZ.hl=[43];CZ.act=43;CZ.sub=null;CZ.sel.clear();czPanel();czDraw()}")
    hover_pix(fC,labi);pg.keyboard.press('s')
    ok(pg.evaluate('()=>CZ.sub')=='43/s1' and pg.evaluate('()=>czSelCount()')>0,"S activates the hovered pixel's sub-name, selects its pixels, and leaves it auto-applying")
    pg.evaluate("()=>{CZ.sub=null;CZ.sel.clear();czPanel();czDraw()}")
    hover_pix(fC,unli);pg.keyboard.press('s')
    ok(pg.evaluate('()=>CZ.sub') is None and 'no sub-name' in pg.inner_text('#czinfo').lower(),'S on an unlabelled pixel shows a short hint')
    gi=pg.evaluate("(f)=>{const L=S.cz.labels[f]||{};for(const k of Object.keys(L))if(k.endsWith('/g1')){for(const[a,l]of L[k].runs)return [f,a,+k.split('/')[0]]}return null}",flood['f'])
    if gi:
        pg.evaluate("(f)=>{CZ.actF=f;czReveal(f);CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel.clear();czPanel();czDraw()}",gi[0])
        cv=pg.query_selector('#czcv').bounding_box();hover_pix(gi[0],gi[1]);pg.keyboard.press('s')
        ok(pg.evaluate('()=>CZ.sub')=='g1' and gi[2] in pg.evaluate('()=>CZ.hl') and pg.evaluate('()=>czSelCount()')>0,
           'S on a shared-group pixel picks its zone if needed and activates the shared sub-name')
    # Ctrl+S / Cmd+S save in both views, even in a text field, and prevent the browser dialog
    pg.evaluate("""()=>{window.__saveN=0;if(!window.__saveHooked){window.__saveHooked=1;const o=save;window.save=function(){window.__saveN++;return o.apply(this,arguments)}}
      window.__prevS=null;const h=e=>{if((e.ctrlKey||e.metaKey)&&(e.key==='s'||e.key==='S'))window.__prevS=e.defaultPrevented};addEventListener('keydown',h)}""")
    nS=pg.evaluate('()=>window.__saveN');pg.click('#czzname');pg.keyboard.press('Control+s');pg.wait_for_timeout(80)
    ok(pg.evaluate('()=>window.__saveN')==nS+1 and pg.evaluate('()=>window.__prevS') is True,'Ctrl+S triggers Save in Colour Zones with a text field focused and preventDefault is set')
    pg.evaluate("""()=>{window.__prevS=null;const e=new KeyboardEvent('keydown',{key:'s',code:'KeyS',metaKey:true,bubbles:true,cancelable:true});window.dispatchEvent(e)}""")
    ok(pg.evaluate('()=>window.__saveN')==nS+2 and pg.evaluate('()=>window.__prevS') is True,'Cmd+S (metaKey) also triggers Save and preventDefault')
    pg.evaluate("()=>czClose()")
    pg.evaluate("()=>{let i=document.getElementById('tmpsaveinp');if(!i){i=document.createElement('input');i.id='tmpsaveinp';i.type='text';document.body.appendChild(i)}i.focus();window.__prevS=null}")
    nS=pg.evaluate('()=>window.__saveN');pg.keyboard.press('Control+s');pg.wait_for_timeout(80)
    ok(pg.evaluate('()=>window.__saveN')==nS+1 and pg.evaluate('()=>window.__prevS') is True,'Ctrl+S triggers Save on the sheet with a text field focused and preventDefault is set')
    # --- sample 23: fresh page, illustrative in-memory labels (never saved) ---
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first);pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    pg.evaluate("()=>{$('#czcols').value=3;czSetFrames()}")
    pg.click('#czzones .czrow[data-i="43"]');pg.fill('#czzname','jersey medium');pg.press('#czzname','Enter')
    for nm in ['helmet','socks','jersey body']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(30)
    # helmet = top third of the zone-43 pixels, socks = bottom third (suggested on odd sprites), jersey body = the rest
    pg.evaluate("""()=>{for(const [k,f] of CZ.frames.entries()){const fr=S.frames[f];const ys=[];fr.px.forEach((v,i)=>{if(v===43)ys.push((i/fr.w)|0)});if(!ys.length)continue;
        const y0=Math.min(...ys),y1=Math.max(...ys),h=y1-y0+1;const H=[],So=[],J=[];
        fr.px.forEach((v,i)=>{if(v!==43)return;const y=(i/fr.w)|0;if(y<y0+h*0.25)H.push(i);else if(y>y0+h*0.7)So.push(i);else J.push(i)});
        czWrite(f,H,'43/s1');czWrite(f,J,'43/s3');if(k%2)czSuggest(f,So,'43/s2');else czWrite(f,So,'43/s2')}
      // (czSuggest takes key then pixels)
    }""".replace("czSuggest(f,So,'43/s2')","czSuggest(f,'43/s2',So)"))
    pg.evaluate("""()=>{afterEdit();CZ.sub='43/s1';CZ.actF=CZ.frames[1];CZ.tool='magic';czTools();CZ.z=6;CZ.ox=8;CZ.oy=8;czZoomUI();CZ.ver++;czPanel();$('#czside').scrollTop=0;czDraw()}""")
    pg.wait_for_timeout(100)
    f1=pg.evaluate('()=>CZ.frames[2]');i1=pg.evaluate("(f)=>{const fr=S.frames[f];return fr.px.findIndex((v,i)=>v===43&&czGetLab(f,i)==='43/s1')}",f1)
    pg.evaluate("()=>{CZ.hl=[43];CZ.ver++;czPanel();$('#czside').scrollTop=0;czDraw()}");pg.wait_for_timeout(100)
    _,(x,y)=px(i1,f1);pg.mouse.click(cx+x,cy+y);pg.mouse.move(cx+x+1,cy+y)
    pg.evaluate("()=>{$('#czside').scrollTop=0}")
    pg.wait_for_timeout(300);pg.screenshot(path=os.path.join(OUT,'23_94g_colour_zones.png'))
    ok(not errs,'no page errors '+str(errs))
    b.close()
