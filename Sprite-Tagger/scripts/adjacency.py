"""Adjacency rules: which palette values touch which, counted over every player and goalie
frame of a game. Writes data/adjacency_<game>.json.

pairs[a][b]  = 4-neighbour (up, down, left, right) contact counts (backward compatible).
pairs8[a][b] = 8-neighbour counts (the 4-neighbour set plus the four diagonals).

Counted in both directions, so pairs[a][b] == pairs[b][a]. Transparent-transparent contacts
are skipped. Class comes from the tag file (reviewed class tags win), so re-run this after
retagging classes. Does not write tag files.
"""
import os,sys,json,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *

# Positive-direction offsets; both directions are counted from each offset.
NEI4=((0,1),(1,0))
NEI8=((0,1),(1,0),(1,1),(1,-1))

def count(a,tr,P,offsets):
    b=np.pad(a.astype(np.int64),1,constant_values=tr)
    H,W=b.shape
    for dy,dx in offsets:
        if dx>=0:
            p=b[:H-dy if dy else H, :W-dx if dx else W]
            q=b[dy or 0:, dx or 0:]
        else:
            p=b[:H-dy if dy else H, -dx:]
            q=b[dy or 0:, :W+dx]
        k=(p!=q)|(p!=tr)            # skip transparent-transparent
        u=p[k]*256+q[k];v=q[k]*256+p[k]
        for arr in(u,v):
            for key,n in zip(*np.unique(arr,return_counts=True)):P[int(key)//256][int(key)%256]+=int(n)

def pack(P):
    zs=sorted(set(P)|{b for a in P for b in P[a]})
    return zs,{str(a):{str(b):P[a][b] for b in sorted(P[a])} for a in zs}

def build(game):
    T=load_tags(game);F=load_frames(game);tr=GAMES[game]['transparent']
    out={'game':game,'transparent':tr,
         'neighbourhood':'4 (up, down, left, right) and 8 (includes diagonals). pairs is 4-neighbour; pairs8 is 8-neighbour.',
         'classes':{}}
    for c in('player','goalie'):
        P4=collections.defaultdict(collections.Counter);P8=collections.defaultdict(collections.Counter);n=0
        for f,e in T['frames'].items():
            if e['class']['value']!=c:continue
            fr=F[int(f)];count(fr,tr,P4,NEI4);count(fr,tr,P8,NEI8);n+=1
        zs4,pairs=pack(P4);zs8,pairs8=pack(P8)
        zs=sorted(set(zs4)|set(zs8))
        out['classes'][c]={'frames':n,'zones':zs,'pairs':pairs,'pairs8':pairs8}
    p=os.path.join(DATA,'adjacency_%s.json'%game.lower());save_json(p,out)
    for c,v in out['classes'].items():
        print(game,c,v['frames'],'frames',len(v['zones']),'values',
              sum(len(x) for x in v['pairs'].values()),'pairs4',
              sum(len(x) for x in v['pairs8'].values()),'pairs8')

if __name__=='__main__':
    for g in sys.argv[1:] or GAMES:build(g)
