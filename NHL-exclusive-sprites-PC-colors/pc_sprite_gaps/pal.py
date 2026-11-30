"""BOS home colours for 95 PC sprite indices (same as g94-to-pc-zones teams.teamact) and the 94G default palette."""
import json,numpy as np
RINK=np.frombuffer(open('/workspace/wt-exclusive/PAL-To-ACT/rinkpal.act','rb').read()[:768],np.uint8).reshape(256,3).astype(int)
REC={s:{t['code']:t for t in json.load(open(f'/workspace/wt-exclusive/sprite-textures/out/data/{s}.json'))} for s in ('HOME','AWAY')}
def teamact(code,side):
  t=REC['HOME' if side=='h' else 'AWAY'][code];a=np.zeros((256,3),int)
  for i in range(256):
    v=t['map'][i];a[i]=RINK[v] if v<128 else [c*4 for c in t['colors'][v-128]]
  return a
GP=np.frombuffer(open('/workspace/g94-to-pc-zones/v4/pair192/genesis_palette_abdulpsd.act','rb').read()[:768],np.uint8).reshape(256,3).copy()
GP[1]=[225,225,255]; GP[2]=[170,170,255]; GP[28]=[255,40,40]; GP[29]=[90,0,20]
