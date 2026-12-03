import sys,glob,os,numpy as np,joblib
sys.path[:0]=['/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/tools','/workspace/g94-to-pc-zones/v5/final3m/backport']
import paths
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34);FS=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
BP,GIDX=paths.guide();PAL=np.array(BP,np.uint8)
BG=(235,235,235)
def paint(idx,pal,tr=(255,)):
  h,w=idx.shape;o=np.zeros((h,w,3),np.uint8);o[:]=BG
  m=~np.isin(idx,tr)&(idx>=0);o[m]=pal[np.clip(idx[m],0,len(pal)-1)];return o
def cell(img,S,cw,ch):
  im=Image.fromarray(img).resize((img.shape[1]*S,img.shape[0]*S),Image.NEAREST);c=Image.new('RGB',(cw,ch),BG);c.paste(im,((cw-im.width)//2,ch-im.height));return c
def sheet(title,cols,rows,S,out):
  cw=max(a.shape[1] for r in rows for a in r[1])*S+20;ch=max(a.shape[0] for r in rows for a in r[1])*S+50
  W=cw*len(cols);H=70+ch*len(rows);im=Image.new('RGB',(W,H),(255,255,255));d=ImageDraw.Draw(im);d.text((8,6),title,font=FS,fill=(0,0,0))
  for j,c in enumerate(cols):d.text((j*cw+cw//2-12,34),c,font=F,fill=(0,0,0))
  for i,(lab,arrs) in enumerate(rows):
    y=70+i*ch;d.text((6,y+2),lab,font=FS,fill=(0,0,0))
    for j,a in enumerate(arrs):im.paste(cell(a,S,cw,ch-30),(j*cw,y+30))
  assert W<=1000,W;im.save(out);print(out,im.size)
# expansion: A final3l, B final3m, C difference (black = same, yellow-on-black = changed)
rows=[]
for s,g,n in (('exclusive_pc_locs','94g',None),):
  pass
cand=[]
for g in ('93g','94g'):
  for f in glob.glob(f'final3m/exclusive_pc_locs/{g}/npy/*.npy'):
    b=np.load(f);a=np.load(f.replace('final3m','final3l'));d=int((a!=b).sum())
    cand.append((d,g,int(os.path.basename(f).split('_')[1]),a,b))
cand.sort(key=lambda t:-t[0]);pick=[c for c in cand if c[1]=='93g'][:2]+[c for c in cand if c[1]=='94g'][:3]
for d,g,n,a,b in pick:
  df=np.zeros(a.shape+(3,),np.uint8);df[:]=(40,40,40);df[a!=b]=(255,230,0);df[a==255]=BG
  rows.append((f'{g.upper().replace("G","G")} {n} ({d} px)',[paint(a.astype(int),PAL),paint(b.astype(int),PAL),df]))
sheet('EXPANSION A=before B=after C=changed',['A','B','C'],rows,5,'final3m/samples/expansion_compare.png')
# backport
import bk_shade_tag as K
from feat import aligned_arrays,pairs,split,A
import zones as ZN
ZR=np.zeros((64,3),np.uint8)
for k,(nm,c) in ZN.Z.items():
  if k:ZR[32+k]=c
rows=[]
tr,te=split(pairs('skater'))
for n,o in te[3::14][:4]:
  g,_=aligned_arrays(n,o);a=np.asarray(A['PC'][o['pc']]).astype(int)
  prod,m=K.prod(a,o['pc']-1)
  mdl=joblib.load('final3m/backport/shade_skater_tag.joblib')['m']
  ys,xs,X=K.feats(a);T=K.tagX(o['pc']-1,*a.shape)[ys*a.shape[1]+xs];Xf=np.concatenate([X,T],1)
  pr=mdl.predict_proba(Xf);C=mdl.classes_;new=prod.copy()
  rp=lambda i:K.ramp_of_g(int(K.G_[i])) if K.G_[i]>=0 else None
  for k,(y,x) in enumerate(zip(ys,xs)):
    r=rp(a[y,x])
    if r and m[y,x]:
      msk=np.array([c in K.RAMPS[r] for c in C]);new[y,x]=C[int(np.argmax(np.where(msk,pr[k],-1)))]
  rows.append((f'94G {n} / PC {o["pc"]-1}',[paint(a,PAL_:=None) if False else np.full(a.shape+(3,),BG,np.uint8),paint(prod,ZR,(0,)),paint(new,ZR,(0,)),paint(g.astype(int),ZR,(0,))]))
sheet('BACKPORT A=before B=after C=real 94G',['A','B','C'],[(l,[x[1],x[2],x[3]]) for l,x in rows],8,'final3m/samples/backport_compare.png')
