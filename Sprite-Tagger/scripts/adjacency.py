"""Adjacency rules: which palette values touch which (4-neighbour, transparent included), counted over every
player and goalie frame of a game. Writes data/adjacency_94g.json and data/adjacency_95pc.json.

pairs[a][b] = number of (pixel a, 4-neighbour b) pairs, counted in both directions, so pairs[a][b] == pairs[b][a].
Class comes from the tag file (reviewed class tags win), so re-run this after retagging classes."""
import os,sys,json,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
def count(a,tr,P):
    b=np.pad(a.astype(np.int64),1,constant_values=tr)
    for dy,dx in((0,1),(1,0)):
        p=b[:b.shape[0]-dy,:b.shape[1]-dx];q=b[dy:,dx:]
        k=(p!=q)|(p!=tr)            # skip transparent-transparent
        u=p[k]*256+q[k];v=q[k]*256+p[k]
        for arr in(u,v):
            for key,n in zip(*np.unique(arr,return_counts=True)):P[int(key)//256][int(key)%256]+=int(n)
def build(game):
    T=load_tags(game);F=load_frames(game);tr=GAMES[game]['transparent'];out={'game':game,'transparent':tr,'neighbourhood':'4 (up, down, left, right)','classes':{}}
    for c in('player','goalie'):
        P=collections.defaultdict(collections.Counter);n=0
        for f,e in T['frames'].items():
            if e['class']['value']!=c:continue
            count(F[int(f)],tr,P);n+=1
        zs=sorted(set(P)|{b for a in P for b in P[a]})
        out['classes'][c]={'frames':n,'zones':zs,'pairs':{str(a):{str(b):P[a][b] for b in sorted(P[a])} for a in zs}}
    p=os.path.join(DATA,'adjacency_%s.json'%game.lower());save_json(p,out)
    for c,v in out['classes'].items():print(game,c,v['frames'],'frames',len(v['zones']),'values',sum(len(x) for x in v['pairs'].values()),'pairs')
if __name__=='__main__':
    for g in sys.argv[1:] or GAMES:build(g)
