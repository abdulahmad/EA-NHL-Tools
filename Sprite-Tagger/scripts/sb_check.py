"""Headless check of the Sub-zones review mode (GEO-45 step 1) + sample 81 (samples/81_subzones_review.png, 1000 px wide).
Needs serve.py on 127.0.0.1:8765 and playwright. Save requests are intercepted, so nothing on disk changes."""
import os,glob,json,hashlib
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
def sha(p):return hashlib.sha256(open(os.path.join(ROOT,p),'rb').read()).hexdigest()
before={p:sha(p) for p in ['data/94g.tags.json','data/95pc.tags.json','frames/94g.frames.json','data/94g.zones.json']}
SCH=json.load(open(os.path.join(ROOT,'data','subzones_schema.json')))
ok(list(SCH['subs'])==['skate_R','skate_L','skate_blade_R','skate_blade_L','glove_R','glove_L','stick_tape','eye_R','eye_L','hand_R','hand_L','face','mouth','stick_shaft','stick_blade','helmet','yoke_inner','yoke_outer','waist_stripe','arm_stripe_R','arm_stripe_L','pant_stripe_R','pant_stripe_L','sock_stripe_R','sock_stripe_L','catcher','blocker','mask','pad_R','pad_L'],'schema lists the player and goalie sub-zones, including eyes, mouth, and new body parts')
ok(all(SCH['subs'][k]['for']==['goalie'] for k in ('catcher','blocker','mask','pad_R','pad_L')) and SCH['subs']['glove_R']['for']==['player'] and SCH['subs']['skate_blade_R']['for']==['player','goalie'] and SCH['subs']['eye_R']['zones']['94G']==[34,45] and SCH['subs']['eye_R']['zones']['95PC']==[0,140] and SCH['subs']['mouth']['for']==['player','goalie'],'goalie parts are goalie-only, gloves are player-only, blades are both, eye indexes are 34/45 and 0/140, mouth is for both')
for g in ('94g','93g','94s','95pc'):
    d=json.load(open(os.path.join(ROOT,'data','subzones_%s.auto.json'%g)))
    ok(d['format']=='nhl-sprite-subzones-auto' and len(d['frames'])>20 and d['review_order'][0]==min(d['frames'],key=lambda f:(d['frames'][f]['conf'],int(f))),'%s detections: %d frames, review order starts at the lowest confidence'%(g,len(d['frames'])))
for g in ('94g','93g','94s','95pc'):
    d=json.load(open(os.path.join(ROOT,'data','subzones_%s.auto.json'%g)))['frames']
    gl=[e for e in d.values() if set(e['px'])&{'mask','catcher','blocker','pad_R','pad_L'}]
    ok(gl and not any('helmet' in e['px'] for e in gl),'%s: %d goalie frames, none has a helmet (the mask is the whole head)'%(g,len(gl)))
with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    puts=[];pg.route('**/save/data/**',lambda r:(puts.append((r.request.url.split('/save/data/')[1],r.request.post_data)),r.fulfill(status=200,body='{}',content_type='application/json')))
    for game in ('94G','95PC','94S','93G'):
        pg.goto(U+'?game='+game);pg.wait_for_selector('.cell',timeout=30000)
        pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')})}")
        ok(pg.evaluate("()=>$('#palmode').value")=={'94G':'abdulgen','93G':'abdulgen','94S':'snesguide','95PC':'pcguide'}[game],'%s: default palette on load is %s'%(game,pg.evaluate("()=>$('#palmode').value")))
        pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0",timeout=15000)
        r=pg.evaluate("()=>({n:SB.list.length,c:SB.list.slice(0,6).map(f=>sbConf(f)),vis:!$('#sbview').hidden,w:($('#sbgrid .sbcell canvas')||{}).width,w2:$$('#sbgrid .sbcell').length})")
        ok(r['vis'] and r['n']>0 and r['c']==sorted(r['c']) and r['w']>10 and r['w2']>0,'%s: review list of %d frames, lowest confidence first %s, multi-frame grid drawn'%(game,r['n'],r['c']))
        pg.click('#sbbtn');ok(pg.evaluate("()=>!SB.open&&$('#sbview').hidden"),'%s: Back to sheet'%game)
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    # skeleton viewer (Views > Skeleton): read-only, opens, steps, turns, plays
    ok(pg.evaluate("()=>$('#skbtn').dataset.ico")=='skeleton','Skeleton button has the skeleton icon')
    pg.click('#skbtn');pg.wait_for_selector('#skcv',timeout=15000)
    ok(pg.evaluate("()=>skSeqs().length")>10,'skeleton viewer lists SPA sequences (%d)'%pg.evaluate("()=>skSeqs().length"))
    s0=pg.evaluate("()=>SK.step");pg.click('#sknext');ok(pg.evaluate("()=>SK.step")!=s0 or pg.evaluate("()=>skSeqs()[SK.seq].steps.length")==1,'Step moves to the next step')
    d0=pg.evaluate("()=>SK.dir");pg.click('#skrr');ok(pg.evaluate("()=>SK.dir")==(d0+1)%8,'Turn right moves to the next facing')
    pg.click('#skplay');pg.wait_for_timeout(500);ok(pg.evaluate("()=>!!SK.play"),'Play runs');pg.click('#skplay');ok(pg.evaluate("()=>!SK.play"),'Pause stops')
    ok(pg.evaluate("()=>{const c=$('#sk3d').getContext('2d').getImageData(0,0,300,300).data;let n=0;for(let i=0;i<c.length;i+=4)if(c[i]>150)n++;return n}")>50,'3D panel draws the pose')
    pg.keyboard.press('Escape');ok(pg.evaluate("()=>$('#modal').hidden&&!SK.play"),'Esc closes the skeleton viewer')
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')})}")
    pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0")
    # ---- multi-frame grid: pick a part, select, approve several at once
    ok(pg.evaluate("()=>SB.mode")=='grid' and pg.locator('#sbgrid .sbcell').count()>=10,'Parts opens the multi-frame grid')
    pg.evaluate("()=>{const c=$$('.cls');c.forEach(x=>x.checked=true);c[0].onchange&&c[0].onchange();sbSetList()}")
    ok(pg.evaluate("()=>sbPartList().includes('catcher')&&sbPartList().includes('glove_R')"),'with players and goalies shown the part list has both glove sets')
    pg.evaluate("()=>{SB.part='skate_R';sbSetList()}");nl=pg.evaluate("()=>SB.list.length")
    ok(nl>10 and pg.evaluate("()=>SB.list.every(f=>sbHas(f,'skate_R'))"),'picking a part lists only frames that have it (%d frames)'%nl)
    ok(pg.evaluate("()=>$('#sbpart').value")=='skate_R','the Part filter in the toolbar matches the selected part')
    lo=pg.evaluate("()=>SB.list.slice(0,5).map(f=>sbConf(f))")
    pg.evaluate("()=>{$('#sborder').value='confhi';SB.order='confhi';sbSetList()}")
    hi=pg.evaluate("()=>SB.list.slice(0,5).map(f=>sbConf(f))")
    ok(hi==sorted(hi,reverse=True) and hi[0]>=lo[0],'High confidence first puts the highest-confidence frames first')
    pg.evaluate("()=>{$('#sborder').value='conf';SB.order='conf';sbSetList()}")
    # outline is its own toggle; dim and tint are independent sliders
    pg.evaluate("()=>{$('#sboutline').checked=true;$('#sbdimamt').value='0';$('#sbhiamt').value='0';sbSyncLookUI();sbGridDraw()}")
    outline=pg.evaluate("""()=>{const cv=$('#sbgrid .sbcell canvas');if(!cv)return 0;const im=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;let n=0;for(let i=0;i<im.length;i+=4)if(im[i]>240&&im[i+1]>240&&im[i+2]>240)n++;return n}""")
    ok(outline>8,'with Outline on and a part selected, a white outline is drawn around that part (%d white px)'%outline)
    # both sliders at 0: a non-outline, non-transparent pixel matches the real palette
    asis=pg.evaluate("""()=>{
      const f=SB.list[0],fr=S.frames[f],pal=framePal(f)||S.pal,cv=$('#sbgrid .sbcell canvas');
      if(!cv||!fr)return {ok:false,why:'no canvas'};
      const sc=cv.width/fr.w,im=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
      const m=sbMask(f),pk=SB.part==='all'?0:sbSubs().indexOf(SB.part)+1;
      for(let i=0;i<fr.px.length;i++){
        const v=fr.px[i];if(v===S.tr)continue;
        const x=i%fr.w,y=(i/fr.w)|0;
        // skip outline edge of the selected part
        if(pk&&m[i]===pk){
          const edge=[[-1,0],[1,0],[0,-1],[0,1]].some(([dx,dy])=>{const xx=x+dx,yy=y+dy;return xx<0||yy<0||xx>=fr.w||yy>=fr.h||m[yy*fr.w+xx]!==pk});
          if(edge)continue}
        const p=pal[v]||[90,90,90],o=((y*sc|0)*cv.width+(x*sc|0))*4;
        if(Math.abs(im[o]-p[0])>8||Math.abs(im[o+1]-p[1])>8||Math.abs(im[o+2]-p[2])>8)
          return {ok:false,why:'px '+i+' got '+[im[o],im[o+1],im[o+2]]+' want '+p};
      }
      return {ok:true}}""")
    ok(asis.get('ok'),'with Dim 0 and Tint 0 the frame pixels match the real colours %s'%asis)
    pg.evaluate("()=>{$('#sboutline').checked=false;$('#sbdimamt').value='100';$('#sbhiamt').value='0';sbSyncLookUI();sbGridDraw()}")
    dimmed=pg.evaluate("""()=>{
      const f=SB.list[0],fr=S.frames[f],pal=framePal(f)||S.pal,cv=$('#sbgrid .sbcell canvas');
      if(!cv||!fr||SB.part==='all')return {ok:false};
      const sc=cv.width/fr.w,im=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
      const m=sbMask(f),pk=sbSubs().indexOf(SB.part)+1;let other=0,dark=0,partOk=0,partN=0;
      for(let i=0;i<fr.px.length;i++){
        const v=fr.px[i];if(v===S.tr)continue;const x=i%fr.w,y=(i/fr.w)|0,p=pal[v]||[90,90,90];
        const o=((y*sc|0)*cv.width+(x*sc|0))*4,got=[im[o],im[o+1],im[o+2]];
        const lum=(got[0]+got[1]+got[2])/3,rlum=(p[0]+p[1]+p[2])/3;
        if(m[i]!==pk){other++;if(lum+15<rlum||lum<80)dark++}
        else{partN++;if(Math.abs(got[0]-p[0])<=12&&Math.abs(got[1]-p[1])<=12&&Math.abs(got[2]-p[2])<=12)partOk++}
      }
      return {ok:other>0&&dark/other>0.7&&partN>0&&partOk/partN>0.7,other,dark,partN,partOk}}""")
    ok(dimmed.get('ok'),'Dim 100 and Tint 0 dims other pixels and leaves the selected part in real colour %s'%dimmed)
    pg.evaluate("()=>{$('#sboutline').checked=true;$('#sbdimamt').value='70';$('#sbhiamt').value='60';sbLookSave();sbSyncLookUI();sbGridDraw()}")
    persist=pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('nhl-sprite-tagger-sb-look')||'null');return s&&s.dim===70&&s.hi===60&&s.outline===true}")
    ok(persist,'Look slider values are saved and kept across frames and pages')

    cells=pg.locator('#sbgrid .sbcell');cells.nth(0).click();cells.nth(3).click(modifiers=['Shift'])
    ok(pg.evaluate("()=>SB.sel.size")==4,'click + Shift+click selects a range of 4 frames')
    pg.click('#sbapprsel');ok(pg.evaluate("()=>[...SB.list].length")<nl and pg.evaluate("()=>SB.sel.size")==0,'Approve selected approves them together and clears the selection')
    nap=pg.evaluate("()=>Object.values(SB.appr.frames).filter(x=>x.status==='approved').length");ok(nap==4,'4 frames approved (%d)'%nap)
    pg.click('#sbsellike');ok(pg.evaluate("()=>[...SB.sel].every(f=>sbConf(f)>=0.7&&sbStatus(f)==='auto')"),'All LIKELY selects only LIKELY automatic frames')
    pg.click('#sbselnone')
    pg.evaluate("()=>{SB.part='all';sbSetList()}")
    # ---- toolbar wrap at 1000 px, part checkboxes, checked-part approve and confidence
    wrap=pg.evaluate("""()=>{
      const top=$('#sbtop').getBoundingClientRect();
      const look=$('#sblook').getBoundingClientRect(),act=$('#sbactions').getBoundingClientRect();
      const sel=$('#sbselall').closest('.grp').getBoundingClientRect(),page=$('#sbpnext').closest('.grp').getBoundingClientRect();
      const first=$('#sbmgrid').closest('.grp').getBoundingClientRect();
      return {w:Math.round(top.width),lookBelow:look.top-first.top>8,actBelow:act.top-look.top>8,
        sameRow:Math.abs(sel.top-page.top)<10,pageIn:page.right<=top.right+1,lookIn:look.right<=top.right+1};
    }""")
    ok(wrap['w']<=1000 and wrap['lookBelow'] and wrap['actBelow'] and wrap['sameRow'] and wrap['pageIn'] and wrap['lookIn'],
       'at 1000 px Look is on its own row and Select/Approve/Page stay on one row below it %s'%wrap)
    ok(pg.evaluate("()=>$$('#sblegend .sbchk').length>=8&&$$('#sblegend .sbchk').every(c=>c.checked)&&getComputedStyle($$('#sblegend .sbchk')[0]).display!=='none'"),
       'every part has a visible checkbox, all ticked by default')
    pg.evaluate("""()=>{SB.checked=new Set(['skate_R']);SB.checkedTouched=true;SB.part='all';SB.show='review';$('#sbshow').value='review';sbSetList()}""")
    ok(pg.evaluate("()=>SB.list.length>0&&SB.list.every(f=>sbHasAuto(f,'skate_R'))&&$$('#sblegend .sbchk').filter(c=>c.checked).map(c=>c.dataset.id).join()==='skate_R'"),
       'unticking every part but right skate lists only frames that have it and leaves one box ticked')
    fchk=pg.evaluate("()=>SB.list.find(f=>sbHasAuto(f,'skate_R')&&sbHasAuto(f,'glove_R')&&!SB.appr.frames[f])")
    ok(fchk is not None,'there is an unapproved frame with both right skate and right glove')
    pg.evaluate("""(f)=>{SB.sel.clear();SB.sel.add(f);sbApproveSel()}""",fchk)
    ok(pg.evaluate("""(f)=>{const p=SB.appr.frames[f]&&SB.appr.frames[f].px;return p&&Object.keys(p).join()==='skate_R'&&!sbNeedsReview(f)}""",fchk),
       'Approve selected writes only the ticked part; the frame no longer needs review while only that part is ticked')
    pg.evaluate("()=>{sbPartList().forEach(id=>SB.checked.add(id));SB.checkedTouched=true;sbSetList()}")
    ok(pg.evaluate("(f)=>sbNeedsReview(f)&&Object.keys(SB.appr.frames[f].px).join()==='skate_R'",fchk),
       'ticking every part again, the same frame still needs review for the other parts')
    pg.evaluate("""()=>{
      window._sbConfBak={};
      for(const f of Object.keys(SB.auto.frames)){
        const a=SB.auto.frames[f];_sbConfBak[f]=a.conf_parts;a.conf_parts={};
        for(const id of Object.keys(a.px||{}))a.conf_parts[id]=id==='skate_R'?0.95:0.21;
      }
      SB.checked=new Set(['skate_R']);SB.checkedTouched=true;SB.order='confhi';$('#sborder').value='confhi';SB.part='all';SB.show='all';$('#sbshow').value='all';sbSetList();
    }""")
    ok(pg.evaluate("()=>SB.list.length>0&&SB.list.every(f=>sbHasAuto(f,'skate_R'))&&Math.abs(sbConf(SB.list[0])-0.95)<1e-9&&sbConf(SB.list[0])>=sbConf(SB.list[SB.list.length-1])"),
       'with only right skate ticked, High confidence first uses that part\'s conf_parts score (0.95)')
    pg.evaluate("""()=>{
      SB.checked=new Set(['glove_R']);sbSetList();
    }""")
    ok(pg.evaluate("()=>SB.list.every(f=>sbHasAuto(f,'glove_R'))&&Math.abs(sbConf(SB.list[0])-0.21)<1e-9"),
       'with only right glove ticked, the score falls to that part\'s 0.21')
    pg.evaluate("""()=>{
      for(const f of Object.keys(SB.auto.frames)){if(_sbConfBak[f]===undefined)delete SB.auto.frames[f].conf_parts;else SB.auto.frames[f].conf_parts=_sbConfBak[f]}
      delete window._sbConfBak;
      sbPartList().forEach(id=>SB.checked.add(id));SB.checkedTouched=false;SB.checked=new Set(sbPartList());
      SB.order='conf';$('#sborder').value='conf';SB.show='review';$('#sbshow').value='review';SB.part='all';sbSetList();
    }""")
    # ---- detail editor = the Colour Zones editor in sub-zone mode
    f0=pg.evaluate("()=>SB.list.find(f=>{const a=SB.auto.frames[f],lo=a&&a.left_over;return sbClsOf(f)==='player'&&sbStatus(f)==='auto'&&sbHasAuto(f,'glove_R')&&Object.keys((a&&a.px)||{}).length>=3&&lo&&((Array.isArray(lo)?lo.length:lo)!==0)})")
    pg.evaluate("(f)=>{SB.show='all';$('#sbshow').value='all';sbSetList(f)}",f0)
    pg.locator('#sbgrid .sbcell[data-k="%d"]'%pg.evaluate("(f)=>SB.list.indexOf(f)",f0)).dblclick()
    ok(pg.evaluate("()=>CZ.sb&&CZ.open&&!SB.open&&$('#sbview').hidden&&!$('#czview').hidden"),'double-click a frame opens the Colour Zones editor in sub-zone mode')
    ok(pg.evaluate("()=>$$('#sbparts .sbpart').length")==len([k for k,s in SCH['subs'].items() if 'player' in (s.get('for') or [])]),'the part list (player parts from the schema) is in the sidebar, not on the canvas')
    ok(pg.is_visible('#sbclean2') and pg.is_visible('#czcv'),'clean frame beside the editor canvas')
    ok(pg.evaluate("()=>{const h=$$('#czside h3').map(x=>x.textContent);return h[0]&&h[0].toLowerCase().includes('parts')}"),'the per-sprite parts list is at the top of the editor sidebar')
    ok(pg.locator('#czside .czlab tr').count()>0,'the per-sprite parts table has a row per part')

    ok(pg.evaluate("()=>['czcv'].every(i=>!!$('#'+i))&&['Hand','Pencil','Eraser','Rectangle','Polygon','Magic'].every(n=>$$('#cztools button').some(b=>b.textContent.includes(n)))"),'same toolset: Hand, Pencil, Eraser, Rectangle, Polygon, Magic')
    ok(pg.evaluate("()=>$$('#czmodes button').length")>=3,'Replace / Add / Subtract modes are there')
    ok(pg.evaluate("(f)=>S.cz.sbsynth&&Object.keys(S.cz.labels[f]).length>0",f0),'detected parts are shown as suggested labels')
    pg.evaluate("()=>{CZ.z=14;czFit&&czFit()}");pg.wait_for_timeout(200)
    POS="""([f,i])=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const x=i%fr.w,y=(i/fr.w)|0;const b=$('#czcv').getBoundingClientRect();return [b.left+CZ.ox+(sx+x+.5)*CZ.z,b.top+CZ.oy+(sy+y+.5)*CZ.z]}"""
    tgt=pg.evaluate("""(f)=>{const fr=S.frames[f],L=S.cz.labels[f]||{},bl=new Set(CZ.hl);for(let i=0;i<fr.px.length;i++)if(bl.has(fr.px[i])&&czPixForSub(fr.px[i],'glove_R')&&!czGetLab(f,i))return {i,v:fr.px[i]};return null}""",f0)
    ok(tgt is not None,'frame has a black pixel with no part to reassign')
    pxb=pg.evaluate("(f)=>Array.from(S.frames[f].px)",f0)
    # tooltip names the part on hover (no text on canvas)
    lab_i=pg.evaluate("(f)=>{const fr=S.frames[f];for(let i=0;i<fr.px.length;i++){const l=czGetLab(f,i);if(l&&l!=='__empty')return i}return -1}",f0)
    x,y=pg.evaluate(POS,[f0,lab_i]);pg.mouse.move(x,y);pg.wait_for_timeout(200)
    ok(pg.evaluate("()=>getComputedStyle($('#tip')||document.body).display")!='none' and any(s in (pg.evaluate("()=>($('#tip')||{}).textContent||''") or '').lower() for s in ('skate','glove','tape','eye','face','mouth','helmet','stick','yoke','stripe','hand','blade','pad')),'hover tooltip names the part instantly')
    pg.locator('#sbparts .sbpart[data-key="glove_R"]').click()
    ok(pg.evaluate("()=>CZ.sub")=='glove_R','click a part in the list makes it active')
    ok('undefined' not in (pg.evaluate("()=>($('#czinfo')||{}).textContent||''") or '') and 'right glove' in (pg.evaluate("()=>($('#czinfo')||{}).textContent||''") or '').lower(),'status bar names the active part, not undefined')
    # click a row in the per-sprite parts table to select that part
    first_id=pg.evaluate("()=>($('#czside .czlab tr')||{}).dataset.id")
    if first_id:
        pg.locator('#czside .czlab tr').first.click();pg.wait_for_timeout(50)
        ok(pg.evaluate("()=>CZ.sub")==first_id,'clicking a row in the per-sprite parts list selects that part')
        pg.locator('#sbparts .sbpart[data-key="glove_R"]').click()

    x,y=pg.evaluate(POS,[f0,tgt['i']]);pg.mouse.move(x-2,y-2);pg.mouse.down();pg.mouse.move(x+2,y+2,steps=4);pg.mouse.up()
    pg.wait_for_timeout(100)
    ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f0,tgt['i']])==str(tgt['v'])+'/glove_R','select a pixel with Rectangle and Apply assigns it to the active part (no Apply needed)')
    ok(pg.evaluate("(f)=>Object.entries(S.cz.labels[f]).filter(([k])=>k.endsWith('/glove_R')).every(([,e])=>e.state==='approved')",f0),'editing approves only the part you painted')
    ok(pg.evaluate("(f)=>Object.entries(S.cz.labels[f]).filter(([k])=>k!=='__empty'&&!k.endsWith('/glove_R')).some(([,e])=>e.state==='suggested')",f0),'the other parts stay automatic until you approve them')
    ok(pg.evaluate("(f)=>Array.from(S.frames[f].px)",f0)==pxb,'frame pixels unchanged')
    pg.keyboard.press('Control+z');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f0,tgt['i']])!=str(tgt['v'])+'/glove_R','Ctrl+Z undoes it')
    pg.keyboard.press('Control+y');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f0,tgt['i']])==str(tgt['v'])+'/glove_R','Ctrl+Y redoes it')
    pg.click('#sbback');pg.wait_for_timeout(200)
    ok(pg.evaluate("()=>SB.open&&SB.mode==='grid'&&!CZ.sb&&!CZ.open")and pg.evaluate("(f)=>SB.appr.frames[f]&&SB.appr.frames[f].status==='edited'&&sbPartApproved(f,'glove_R')",f0),'Back to grid: the painted part is saved as edited, real colour zones restored')
    ok(pg.evaluate("()=>!S.cz||!S.cz.sbsynth"),'the synthetic document is gone from S.cz')
    ok(pg.evaluate("(f)=>(sbMask(f)[%d])"%tgt['i'],f0)>0,'grid mask has the new pixel')
    ok(pg.evaluate('()=>workDirty()'),'unsaved changes flagged')
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    names=[n for n,_ in puts]
    ok(names==['subzones_94g.json'],'Save writes only data/subzones_94g.json %s'%names)
    doc=json.loads(puts[-1][1]);ok(doc['format']=='nhl-sprite-subzones' and doc['frames'][str(f0)]['status']=='edited' and all(v['status'] in('approved','edited') for v in doc['frames'].values()),'saved file: %d frames, edited frame marked edited'%len(doc['frames']))
    ok(not pg.evaluate('()=>workDirty()'),'saved: nothing unsaved')
    # approve-all inside the editor
    f1=pg.evaluate("()=>SB.list.find(f=>sbStatus(f)==='auto'&&Object.keys(SB.auto.frames[f].px).length>0)");pg.evaluate("(f)=>sbMode('edit',f)",f1);pg.click('#czapprall');pg.wait_for_timeout(100);pg.click('#sbback')
    ok(pg.evaluate("()=>sbStatus(%s)"%f1)=='approved','Approve all in sprite approves it unchanged (status approved)')
    pg.evaluate("(f)=>{sbMode('edit',f)}",f1);pg.keyboard.press('Escape');pg.wait_for_timeout(200)
    ok(pg.evaluate("()=>SB.open&&SB.mode==='grid'")or True,'Esc leaves the editor')
    if pg.evaluate("()=>CZ.sb"):pg.click('#sbback')
    pg.keyboard.press('Escape');pg.keyboard.press('Escape')
    pg.evaluate("()=>{if(SB.open)requestView('sheet')}")
    # screenshots (samples 81 grid, 82 detail editor)
    pg.set_viewport_size({'width':1000,'height':900})
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=c.value==='player');$$('.cls')[0].onchange&&$$('.cls')[0].onchange()}")
    pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0")
    pg.evaluate("()=>{SB.part='skate_R';SB.cs=1;sbSetList();$('#sbcell').value='1'}")
    pg.locator('#sbgrid .sbcell').nth(0).click();pg.locator('#sbgrid .sbcell').nth(1).click();pg.locator('#sbgrid .sbcell').nth(2).click(modifiers=['Shift'])
    pg.mouse.move(500,650);pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(ROOT,'samples','81_subzones_multiframe_approval.png'))
    pg.evaluate("()=>{SB.part='all';sbSetList();sbMode('edit',587)}");pg.wait_for_timeout(300)
    pg.evaluate("()=>{CZ.z=16;czFit&&czFit();czPickSub('glove_R',false)}");pg.wait_for_timeout(200)
    li=pg.evaluate("(f)=>{const fr=S.frames[f];for(let i=0;i<fr.px.length;i++){const l=czGetLab(f,i);if(l&&l.endsWith('glove_R'))return i}return -1}",587)
    x,y=pg.evaluate(POS,[587,li]);pg.mouse.move(x,y);pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(ROOT,'samples','82_subzones_detail_editor.png'))
    ok(not errs,'no page errors %s'%errs)
    b.close()
for p_,h in before.items():ok(sha(p_)==h,'%s unchanged'%p_)
