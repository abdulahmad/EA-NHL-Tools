"""Genesis .anim decoder (same layout as build_fight.decode_with_origin; frames 1-based)."""
import struct,numpy as np
DIM=[(1,1),(1,2),(1,3),(1,4),(2,1),(2,2),(2,3),(2,4),(3,1),(3,2),(3,3),(3,4),(4,1),(4,2),(4,3),(4,4)]
def decode(path, frames):
  b=path if isinstance(path,(bytes,bytearray)) else open(path,'rb').read()
  L=struct.unpack('>I',b[4:8])[0]; ft=L
  if struct.unpack('>H',b[ft:ft+2])[0]==0: ft+=2
  T=10; out={}
  for want in frames:
    i=want-1
    o=struct.unpack('>H',b[ft+2*i:ft+2*i+2])[0]+L
    o2=struct.unpack('>H',b[ft+2*i+2:ft+2*i+4])[0]+L
    sp=[]
    for k in range((o2-o)//8):
      x,y,t,p,s=struct.unpack('>hhHBB',b[o+8*k:o+8*k+8]); w,h=DIM[s&15]
      sp.append((x,y,t,(p>>4)&1,(p>>3)&1,(p>>5)&3,w,h))
    x0=min(s[0] for s in sp); y0=min(s[1] for s in sp)
    W=max(s[0]+s[6]*8 for s in sp)-x0; H=max(s[1]+s[7]*8 for s in sp)-y0
    c=np.zeros((H,W),np.uint8)
    for x,y,t,vf,hf,pi,w,h in sp:
      tl=np.zeros((h*8,w*8),np.uint8); idx=T+t*32
      for cx in range(w):
        for cy in range(h):
          raw=np.frombuffer(b[idx:idx+32],np.uint8); idx+=32
          if len(raw)<32: continue
          tl[cy*8:cy*8+8,cx*8:cx*8+8]=np.stack([raw>>4,raw&15],1).reshape(8,8)
      if hf: tl=tl[:,::-1]
      if vf: tl=tl[::-1]
      m=tl>0; sub=c[y-y0:y-y0+h*8, x-x0:x-x0+w*8]; sub[m]=tl[m]+16*pi
    out[want]=dict(img=c,x0=int(x0),y0=int(y0),W=int(W),H=int(H),pieces=sp)
  return out
