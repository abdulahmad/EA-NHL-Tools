import sys,glob,os,json,numpy as np,joblib
sys.path[:0]=['/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/tools','/workspace/g94-to-pc-zones/v5/final3m/backport']
import paths
from PIL import Image,ImageDraw,ImageFont
R='/workspace/colour-r2/Sprite-Tagger/'
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F=ImageFont.truetype(FB,34);FS=ImageFont.truetype(FB,22);FT=ImageFont.truetype(FB,14)
BG=(150,170,200)
# palettes
BP,_=paths.guide();PC_GUIDE=np.array(BP,np.uint8)
D2P=json.load(open('/tmp/g2pc_direct.json'));G_GUIDE=np.zeros((256,3),np.uint8);G2PC={}
for gk,c in D2P.items():
  top=max(c,key=c.get);G2PC[int(gk)]=int(top);G_GUIDE[int(gk)]=PC_GUIDE[int(top)]
GLAB={g:f'{g}<-{p}' for g,p in G2PC.items()}
t95=json.load(open(R+'palettes/teams_95pc.json'))['teams']['BOS']['home'];PC_BOS=np.array(t95,np.uint8)
t94=json.load(open(R+'palettes/teams_94g.json'))['teams']['BOS']['home'];G_BOS=np.zeros((256,3),np.uint8)
for k in range(16):G_BOS[32+k]=t94[k]
PALS={'guide':dict(pc=PC_GUIDE,g=G_GUIDE,name='GUIDE (PC pal carried back)'),'boston':dict(pc=PC_BOS,g=G_BOS,name='BOSTON HOME')}
def paint(idx,pal,tr):
  o=np.zeros(idx.shape+(3,),np.uint8);o[:]=BG;m=~np.isin(idx,tr)&(idx>=0);o[m]=pal[np.clip(idx[m],0,255)];return o
def rg_pairs(img,idx_mask):
  r=img[...,0].astype(int);g=img[...,1].astype(int);b=img[...,2].astype(int)
  red=(r>g+60)&(r>b+60);grn=(g>r+40)&(g>b+40);n=0
  for dy,dx in((0,1),(1,0)):
    A=red[:img.shape[0]-dy,:img.shape[1]-dx];B=grn[dy:,dx:];n+=int((A&B).sum());n+=int((grn[:img.shape[0]-dy,:img.shape[1]-dx]&red[dy:,dx:]).sum())
  return n
def cell(img,S,cw,ch):
  im=Image.fromarray(img).resize((img.shape[1]*S,img.shape[0]*S),Image.NEAREST);c=Image.new('RGB',(cw,ch),BG);c.paste(im,((cw-im.width)//2,ch-im.height));return c
def strip(d,items,W):
  """items: list of (title,palette,indices)"""
  rows=[];
  for title,pal,ids in items:
    n=len(ids);per=16;cw=W//per;nr=(n+per-1)//per
    rows.append((title,pal,ids,per,cw,nr))
  H=sum(34+r[5]*(cw+38) for r in rows for cw in [r[4]])
  return rows,H
def sheet(title,cols,rows,S,out,pals):
  cw=max(a.shape[1] for r in rows for a in r[1])*S+16;ch=max(a.shape[0] for r in rows for a in r[1])*S+36
  W=cw*len(cols);assert W<=1000,W
  st,SH=strip(None,pals,W);H=70+ch*len(rows)+SH+10
  im=Image.new('RGB',(W,H),(255,255,255));d=ImageDraw.Draw(im);d.text((8,6),title,font=FS,fill=(0,0,0))
  for j,c in enumerate(cols):d.text((j*cw+8,34),c,font=F if len(c)==1 else FS,fill=(0,0,0))
  rg=0
  for i,(lab,arrs) in enumerate(rows):
    y=70+i*ch;d.text((6,y+2),lab,font=FS,fill=(0,0,0))
    for j,a in enumerate(arrs):im.paste(cell(a,S,cw,ch-30),(j*cw,y+30));rg+=rg_pairs(a,None)
  y=70+ch*len(rows)+6
  for title_,pal,ids,per,cwd,nr in st:
    d.text((6,y),title_,font=FS,fill=(0,0,0));y+=30
    for k,i in enumerate(ids):
      x=(k%per)*cwd;yy=y+(k//per)*(cwd+38);d.rectangle([x+2,yy,x+cwd-2,yy+cwd-2],fill=tuple(int(v) for v in pal[i]),outline=(0,0,0),width=2)
      d.text((x+2,yy+cwd),str(i),font=FT,fill=(0,0,0))
      if pal is G_GUIDE and i in G2PC:d.text((x+2,yy+cwd+16),'<-'+str(G2PC[i]),font=FT,fill=(0,0,0))
    y+=nr*(cwd+38)+4
  im.save(out);print(out,im.size,'red/green adjacent px pairs:',rg);return rg
def used(arrs,tr):
  s=set()
  for a in arrs:s|={int(v) for v in np.unique(a) if v not in tr and v>=0}
  return sorted(s)
V='final3m/';OUTD='/workspace/colour-guide-pcmap/NHL-exclusive-sprites-PC-colors/samples_round2/'
# ---- data
cand=[]
for g in ('93g','94g'):
  for f in glob.glob(V+f'exclusive_pc_locs/{g}/npy/*.npy'):
    b=np.load(f);a=np.load(f.replace('final3m','final3l'));cand.append((int((a!=b).sum()),g,int(os.path.basename(f).split('_')[1]),a.astype(int),b.astype(int)))
cand.sort(key=lambda t:-t[0]);pick=[c for c in cand if c[1]=='93g'][:2]+[c for c in cand if c[1]=='94g'][:3]
import bk_shade_tag as K
from feat import aligned_arrays,pairs,split,A
tr,te=split(pairs('skater'));mdl=joblib.load(V+'backport/shade_skater_tag.joblib')['m'];bk=[]
for n,o in te[3::14][:4]:
  g,_=aligned_arrays(n,o);a=np.asarray(A['PC'][o['pc']]).astype(int);prod,m=K.prod(a,o['pc']-1)
  ys,xs,X=K.feats(a);T=K.tagX(o['pc']-1,*a.shape)[ys*a.shape[1]+xs];pr=mdl.predict_proba(np.concatenate([X,T],1));C=mdl.classes_;new=prod.copy()
  for k,(y,x) in enumerate(zip(ys,xs)):
    r=K.ramp_of_g(int(K.G_[a[y,x]])) if K.G_[a[y,x]]>=0 else None
    if r and m[y,x]:new[y,x]=C[int(np.argmax(np.where(np.array([c in K.RAMPS[r] for c in C]),pr[k],-1)))]
  bk.append((n,o['pc']-1,a,prod,new,g.astype(int)))
# exclusive source frames (Genesis) vs 95 PC render
ex=[]
for d,g,n,a,b in [c for c in cand if c[1]=='94g'][:2]+[c for c in cand if c[1]=='93g'][:2]:
  src=np.asarray(A['G94' if g=='94g' else 'G93'][n]).astype(int);ex.append((g,n,src,b))
out={}
for ver,P in PALS.items():
  nm=OUTD+f'{ver}_'
  # expansion
  rows=[(f'{g.upper()} {n} -> 95 PC',[paint(a,P['pc'],(255,)),paint(b,P['pc'],(255,)),np.where((a!=b)[...,None],np.array([255,230,0],np.uint8),np.where((a==255)[...,None],np.array(BG,np.uint8),np.array([40,40,40],np.uint8)))]) for d,g,n,a,b in pick]
  ids=used([r[3] for r in pick]+[r[4] for r in pick],(255,))
  out[nm+'expansion']=sheet(f'EXPANSION to 95 PC colours - {P["name"]}',['A 95PC before','B 95PC after','C changed px'],rows,5,nm+'expansion_compare.png',[('95 PC palette (index numbers):',P['pc'],ids)])
  # backport
  rows=[(f'94G {n} / 95 PC {pc}',[paint(a,P['pc'],(255,)),paint(pr,P['g'],(0,)),paint(nw,P['g'],(0,)),paint(g,P['g'],(0,))]) for n,pc,a,pr,nw,g in bk]
  gi=used([r[3] for r in bk]+[r[4] for r in bk]+[r[5] for r in bk],(0,));pi=used([r[2] for r in bk],(255,))
  out[nm+'backport']=sheet(f'CONTROLS (exist in 94G) - {P["name"]}',['P 95PC','A 94G before','B 94G after','C real 94G'],rows,6,nm+'backport_compare.png',[('94G palette (94G index<-95 PC index it came from):',P['g'],gi),('95 PC palette (index numbers):',P['pc'],pi)])
  # exclusive frames
  rows=[(f'{g.upper()} {n} -> 95 PC',[paint(s,P['g'],(0,)),paint(b,P['pc'],(255,))]) for g,n,s,b in ex]
  out[nm+'exclusive']=sheet(f'EXCLUSIVE FRAMES - {P["name"]}',['A source (94G/93G)','B 95 PC after'],rows,7,nm+'exclusive_frames.png',[('94G/93G palette (94G index<-95 PC index):',P['g'],used([r[2] for r in ex],(0,))),('95 PC palette:',P['pc'],used([r[3] for r in ex],(255,)))])


# ---- PC-only backports
import direct_map as DM,pandas as pd
from PIL import Image as _I
BKD='/workspace/colour-guide-pcmap/NHL-exclusive-sprites-PC-colors/pc_to_genesis_backport/'
spf=json.load(open('/workspace/colour-guide-pcmap/Sprite-Tagger/data/anims_95pc.json'))['spf']
def grp(n):
  for q in spf:
    if q['start']<=n<=q['end']:return q['name']
man=pd.read_csv(BKD+'manifest.csv');man=man[(man.tier=='none')&(man.kind!='fixed')].copy();man['spf']=man.pc_frame.map(grp)
PCP=DM.pc_pics();mods={k:joblib.load(V+f'backport/shade_{k}_tag.joblib')['m'] for k in('skater','goalie')}
pick=[]
for name in ('SPFgoalie95','SPFshotblock','SPFcrosscheck','SPFboards','SPFbenchcheck','SPFfaceoff','SPFanthem','SPFgoalie'):
  q=man[man.spf==name].sort_values(['zone_flag','pc_frame']);q=q.iloc[len(q)//2:len(q)//2+1] if len(q)>2 else q.iloc[:1];pick.append(q.iloc[0])
rows_d=[]
for r in pick:
  a=DM.pcarr(PCP[r.pc_frame]);base=np.array(_I.open(BKD+f'idx/pc_{r.pc_frame}_g94idx.png')).astype(int)
  prod,m=K.prod(a,r.pc_frame);new=base.copy();mdl=mods[r.kind]
  ys,xs,X=K.feats(a);T=K.tagX(r.pc_frame,*a.shape)[ys*a.shape[1]+xs];pr=mdl.predict_proba(np.concatenate([X,T],1));C=mdl.classes_
  for k,(y,x) in enumerate(zip(ys,xs)):
    rr=K.ramp_of_g(int(K.G_[a[y,x]])) if K.G_[a[y,x]]>=0 else None
    if rr and m[y,x] and base[y,x]>=33:new[y,x]=C[int(np.argmax(np.where(np.array([c in K.RAMPS[rr] for c in C]),pr[k],-1)))]
  rows_d.append((r.pc_frame,r.spf,r.kind,a,new))
for ver,P in PALS.items():
  nm=OUTD+f'{ver}_'
  rows=[(f'PC {n} {sp} ({kd})',[paint(a,P['pc'],(255,)),paint(b,P['g'],(0,))]) for n,sp,kd,a,b in rows_d]
  sheet(f'BACKPORT of PC-ONLY frames - {P["name"]}',['P 95 PC original','B 94G backport'],rows,6,nm+'backport_pc_only.png',[('94G palette (94G index<-95 PC index):',P['g'],used([r[4] for r in rows_d],(0,))),('95 PC palette:',P['pc'],used([r[3] for r in rows_d],(255,)))])
