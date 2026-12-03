#!/usr/bin/env python3
"""Validate the hard crest rule 'final direction faces away => no crest' against real 95 PC frames and Abdul's 95 PC direction tags.
Part A (fast, tags + frames only): crest pixels (192-244) per direction on 95 PC player frames, human tags only and all tags.
Part B (--heldout): the 55 held-out 94G/95 PC pairs of final3m: crest pixels the model puts on frames with a final away direction
vs the crest pixels of the paired real 95 PC frame. Writes validate_crest_rule.json."""
import sys,os,json,collections
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
import crest_rule as CR
TF=CR.TF
import importlib.util
_sp=importlib.util.spec_from_file_location('tagger_common',os.path.join(os.path.dirname(TF.__file__),'common.py'));_cm=importlib.util.module_from_spec(_sp);_sp.loader.exec_module(_cm)
load_frames=_cm.load_frames
DIRS=TF.DIRS
def partA():
  F=load_frames('95PC'); fm=json.load(open(os.path.join(TF.DATA,'frame_matches.json')))['games']['95PC']
  partner={int(k) for g in ('94G','93G') for k in fm.get(g,{})}
  res={}
  for label,only_human,only_partner in (('human tags, all player frames',True,False),('human tags, frames with a Genesis partner',True,True),('all tags (auto included)',False,False)):
    rows={d:dict(frames=0,opaque=0,crest_px=0,frames_with_crest=0) for d in DIRS}
    for k,fr in F.items():
      if TF.klass('95PC',k)!='player': continue
      t=TF.final('95PC',k,'direction')
      if t['value'] not in DIRS or (only_human and not t['human']): continue
      if only_partner and k not in partner: continue
      m=CR.crest_mask(fr); r=rows[t['value']]
      r['frames']+=1; r['opaque']+=int((fr!=255).sum()); r['crest_px']+=int(m.sum()); r['frames_with_crest']+=int(m.any())
    res[label]=rows
  # real 95 PC crest pixels the rule would strip = crest px on frames whose final direction is in AWAY_DIRS
  for label,rows in res.items():
    s=sum(rows[d]['crest_px'] for d in TF.AWAY_DIRS); n=sum(rows[d]['frames_with_crest'] for d in TF.AWAY_DIRS)
    rows['_stripped_by_rule']=dict(away_dirs=sorted(TF.AWAY_DIRS),crest_px=s,frames=n)
  # auto-tagged away frames that do show a crest = suspect auto direction (conflict with the colours)
  sus=[]
  for k,fr in F.items():
    t=TF.final('95PC',k,'direction')
    if TF.klass('95PC',k)=='player' and not t['human'] and t['value'] in TF.AWAY_DIRS and CR.crest_mask(fr).sum()>=8: sus.append((k,t['value'],int(CR.crest_mask(fr).sum()),t['src']))
  res['auto_away_frames_with_crest>=8px']=sus
  return res
def partB():
  sys.path[:0]=['/workspace/g94-to-pc-zones/v5/final3m/work']
  import eval_and_build as E
  from percolor import pairs,split,aligned_arrays,famof
  E.init_valid(); tr,te=split(pairs('skater')); rows=[]
  for n,o in te:
    g,p=aligned_arrays(n,o); g=g.astype(int)
    out=np.asarray(E._build_with_kpred(n)[0]).astype(int)
    m=(g>0)&(p>=0)&(out!=255); pcm=(p>=192)&(p<=244)&m; mc=CR.crest_mask(out)&m
    d=TF.final('94G',n,'direction'); pd=TF.final('95PC',o['pc'],'direction')
    rows.append(dict(frame=n,pc=o['pc'],dir94=d['value'],dir94_human=d['human'],pc_dir=pd['value'],pc_dir_human=pd['human'],mir=bool(o['mir']),
                     model_crest=int(mc.sum()),pc_crest=int(pcm.sum()),both=int((mc&pcm).sum()),away=bool(d['value'] in TF.AWAY_DIRS)))
  return rows
if __name__=='__main__':
  R=dict(A=partA())
  if '--heldout' in sys.argv:
    B=partB(); R['B']=B
    aw=[r for r in B if r['away']]
    R['B_summary']=dict(heldout_pairs=len(B),with_final_dir=sum(r['dir94'] is not None for r in B),away_frames=len(aw),
       model_crest_px_on_away=sum(r['model_crest'] for r in aw),model_crest_px_on_human_away=sum(r['model_crest'] for r in aw if r['dir94_human']),real_pc_crest_stripped_human_away=sum(r['both'] for r in aw if r['dir94_human']),real_pc_crest_px_human_away=sum(r['pc_crest'] for r in aw if r['dir94_human']),real_pc_crest_px_on_away=sum(r['pc_crest'] for r in aw),
       real_pc_crest_stripped=sum(r['both'] for r in aw),away_frames_human_tagged=sum(r['dir94_human'] for r in aw))
  json.dump(R,open(os.path.join(HERE,'validate_crest_rule.json'),'w'),indent=1)
  print(json.dumps({k:v for k,v in R.items() if k!='B'},indent=1)[:6000])
