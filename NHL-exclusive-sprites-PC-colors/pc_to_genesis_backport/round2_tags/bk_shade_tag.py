"""Backport round 2 (Dec 3 2026): learned shade within the zone-mapped ramp, conditioned on Sprite Tagger PC sub-zones + tags.
Zone->ramp stays the approved direct map. Eval on the same 55 skater / 23 goalie held-out pairs as earlier rounds."""
import sys,json,collections,numpy as np,joblib
CODE='/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/pc_to_genesis_backport/code'
sys.path[:0]=[CODE,'/workspace/pc-sprite-gaps/tools/NHL-exclusive-sprites-PC-colors/tools']
from feat import *
import direct_map as DM, g94_shade as SH
from sklearn.ensemble import HistGradientBoostingClassifier
TD='/workspace/g94-to-pc-zones/v5/final3m/tagdata/'
sz=json.load(open(TD+'subzones_95pc.auto.json'))['frames']
import os,importlib.util
_tp=os.environ.get('TAGS_FINAL_SCRIPTS','/workspace/pc-sprite-gaps/tools/Sprite-Tagger/scripts')
_sp=importlib.util.spec_from_file_location('tags_final',os.path.join(_tp,'tags_final.py'));TF=importlib.util.module_from_spec(_sp);_sp.loader.exec_module(TF)   # Abdul's 95 PC direction / orientation tags are final
PARTS=['arm_stripe_L','arm_stripe_R','blocker','catcher','eye_L','eye_R','face','glove_L','glove_R','helmet','mask','mouth','pad_L','pad_R','pant_stripe_L','pant_stripe_R','skate_L','skate_R','skate_blade_L','skate_blade_R','sock_stripe_L','sock_stripe_R','stick_blade','stick_shaft','stick_tape','waist_stripe','yoke_inner','yoke_outer']
DIRS=['N','NE','E','SE','S','SW','W','NW'];ORI=['upright','face_down','face_up','in_between']
def tagX(pc,H,W):
  N=H*W;X=np.zeros((N,len(PARTS)+1+1+8+4),np.float32);X[:,len(PARTS)]=1
  f=sz.get(str(pc))
  if f:
    cp=f.get('conf_parts',{})
    for pi,p in enumerate(PARTS):
      for s,l in (f.get('px',{}).get(p) or []):
        X[s:s+l,pi]=1;X[s:s+l,len(PARTS)]=0;X[s:s+l,len(PARTS)+1]=cp.get(p,0)
  o=len(PARTS)+2
  d=TF.direction('95PC',int(pc));r=TF.orientation('95PC',int(pc))
  if d in DIRS:X[:,o+DIRS.index(d)]=1
  if r in ORI:X[:,o+8+ORI.index(r)]=1
  return X
def warp(arr,o,shape,fill):
  out=np.full(shape+arr.shape[2:],fill,arr.dtype);W=arr.shape[1];ys,xs=np.mgrid[0:arr.shape[0],0:W]
  gx=(W-1-xs if o['mir'] else xs)+o['dx'];gy=ys+o['dy'];ok=(gy>=0)&(gy<shape[0])&(gx>=0)&(gx<shape[1])
  out[gy[ok],gx[ok]]=arr[ys[ok],xs[ok]];return out
RAMPS={'A':[35,36,37],'B':[40,41],'C':[42],'D':[43,44,45]}
def ramp_of_g(v):
  for k,l in RAMPS.items():
    if v in l:return k
def prod(a,n):
  """production backport: direct zone map + 94G shading option A (no tile/line step)"""
  base=np.zeros(a.shape,int);m=(a!=255)&(G_[a]>=0);base[m]=G_[a[m]]
  # non-zone pixels keep nothing here; fixed parts are in G_ already
  return SH.reshade(a,base,n,'A'),m
G_=DM.G
def pair_data(n,o,use_tag):
  g,pal=aligned_arrays(n,o);a=np.asarray(A['PC'][o['pc']]).astype(int)
  new,m=prod(a,o['pc']-1+1)   # shade_A anthem set uses census keys? pass census key as earlier code did (pcn)
  from sets import pcn
  nn=new
  Xp=feat_pc(a); 
  return g,pal,a,nn,m
def feat_pc(a):
  ys,xs,X=feats(a);full=np.zeros((a.size,X.shape[1]),float);full[ys*a.shape[1]+xs]=X;return full
def rows(pairs_,use_tag):
  out=[]
  for n,o in pairs_:
    g,pal=aligned_arrays(n,o);a=np.asarray(A['PC'][o['pc']]).astype(int)
    new,m=prod(a,o['pc']-1)
    ys,xs,X=feats(a);idx=ys*a.shape[1]+xs
    T=tagX(o['pc']-1,*a.shape)[idx] if use_tag else np.zeros((len(idx),0),np.float32)
    ga=warp(g.astype(int),o,a.shape,-1) if False else None
    # genesis target in PC coords: inverse of the alignment
    Wd=a.shape[1];gy=ys+o['dy'];gx=(Wd-1-xs if o['mir'] else xs)+o['dx']
    ok=(gy>=0)&(gy<g.shape[0])&(gx>=0)&(gx<g.shape[1])
    tgt=np.full(len(idx),-1);tgt[ok]=g[gy[ok],gx[ok]]
    out.append(dict(n=n,pc=o['pc'],X=np.concatenate([X,T],1),tgt=tgt,prod=new.ravel()[idx],mapped=m.ravel()[idx],pcidx=a.ravel()[idx]))
  return out
def cat(R,k):return np.concatenate([r[k] for r in R])
if __name__=='__main__':
  res={}
  for kind in ('skater','goalie'):
    tr,te=split(pairs(kind));res[kind]={}
    mm=joblib.load(CODE+f'/../models/model_{kind}_train.joblib') if False else None
    for use_tag in (False,True):
      Rtr=rows(tr,use_tag);Rte=rows(te,use_tag)
      X=cat(Rtr,'X');y=cat(Rtr,'tgt');mp=cat(Rtr,'mapped')&(y>=35)&(y<=45)&np.isin(cat(Rtr,'pcidx'),[i for i in range(256) if ramp_of_g(int(G_[i])) is not None])
      Xt=cat(Rte,'X');yt=cat(Rte,'tgt');mt=cat(Rte,'mapped');pt=cat(Rte,'prod');pci=cat(Rte,'pcidx')
      # ramp-constrained shade model: classes are Genesis indices of the ramp; fit on mapped team pixels where Genesis truth lies in the same ramp
      ramp_pc=np.array([ramp_of_g(int(G_[i])) if G_[i]>=0 else None for i in range(256)],object)
      cl=HistGradientBoostingClassifier(max_iter=120,learning_rate=0.1,max_leaf_nodes=31,min_samples_leaf=15,l2_regularization=1.0,categorical_features=CATIDX,random_state=0,early_stopping=False)
      rk=ramp_pc[cat(Rtr,'pcidx')]
      sel=mp&np.array([ramp_of_g(int(v)) is not None and ramp_of_g(int(v))==r for v,r in zip(y,rk)])
      cl.fit(X[sel],y[sel])
      pr=cl.predict_proba(Xt);C=cl.classes_
      newp=pt.copy();rt=ramp_pc[pci]
      for i in np.nonzero(mt&np.array([r is not None for r in rt]))[0]:
        al=RAMPS[rt[i]];msk=np.array([c in al for c in C]);
        if msk.any():newp[i]=C[int(np.argmax(np.where(msk,pr[i],-1)))]
      valid=(yt>=33)&(yt<=47);team=valid&mt&np.array([r is not None for r in rt])
      rr=lambda v:np.array([ramp_of_g(int(x)) or 'o' for x in v])
      d=dict(px=int(valid.sum()),team_px=int(team.sum()),
        prod_exact=float((pt==yt)[valid].mean()),new_exact=float((newp==yt)[valid].mean()),
        prod_team_exact=float((pt==yt)[team].mean()),new_team_exact=float((newp==yt)[team].mean()),
        prod_team_ramp=float((rr(pt)==rr(yt))[team].mean()),new_team_ramp=float((rr(newp)==rr(yt))[team].mean()),
        n_train=int(sel.sum()))
      res[kind]['tag' if use_tag else 'notag']=d;print(kind,use_tag,json.dumps(d),flush=True)
      if use_tag:joblib.dump(dict(m=cl,PARTS=PARTS),f'shade_{kind}_tag.joblib',compress=3)
  json.dump(res,open('bk_eval.json','w'),indent=1)
