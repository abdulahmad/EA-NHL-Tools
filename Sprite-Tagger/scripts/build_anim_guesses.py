"""Pre-populate data/anim_map.json with auto-guessed links, all stored as state 'suggested' (never approved).

Guesses join each game to 94G (the hub); once approved, links to the other games are inferred transitively.
  * SPA and SPF: same name in both games (95 PC SPA names are the NHL9X Studio / HOCKEY.EXE names, stored as
    `alias` in anims_95pc.json). Confidence comes from the census: the share of the node's frames whose census
    pixel match (data/frame_matches.json) falls inside the 94G node. high >= 0.5, medium > 0, low = name only.
  * Frames: census pixel matches (data/frame_matches.json, class 'match'): high score >= 0.9, medium >= 0.8, else low.
Each guess: {a, b, kind, state:'suggested', src:'guess', conf, score, why, at}. Existing entries win: a pair that
already has an approved, rejected or human entry is skipped, and earlier guesses are replaced on each run."""
import os,sys,json,datetime,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import DATA
J=lambda f:json.load(open(os.path.join(DATA,f)))
AN={'93G':'anims_93g.json','94G':'anims_94g.json','94S':'anims_94s.json','95PC':'anims_95pc.json'}
def key(g,k,i):return '%s|%s|%s'%(g,k,i)
def pair(a,b):return (a,b) if a<b else (b,a)
def main():
    M=J('anim_map.json');FM=J('frame_matches.json')['games'];now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    keep=[L for L in M['links'] if not (L.get('state')=='suggested' and L.get('src')=='guess')]
    taken={pair(L['a'],L['b']) for L in keep}
    A={g:J(f) for g,f in AN.items()}
    def frames_of_spa(a):return {f for d in a['dirs'].values() for f in d['f']}
    def spf_frames(s):return set(range(s['start'],(s['end'] if s['end'] is not None else s['start'])+1))
    out=[];C=collections.Counter()
    def add(a,b,kind,conf,score,why):
        p=pair(a,b)
        if p in taken:return
        taken.add(p);out.append({'a':p[0],'b':p[1],'kind':kind,'state':'suggested','src':'guess','conf':conf,'score':round(score,3),'why':why,'at':now});C[(kind,conf)]+=1
    H=A['94G'];hspa={a['name']:a for a in H['anims']};hspf={s['name']:s for s in H['spf']}
    def conf_of(share):return 'high' if share>=0.5 else 'medium' if share>0 else 'low'
    for g in ('93G','94S','95PC'):
        fm=FM[g]['94G']
        def share(fs,target):
            fs=[f for f in fs if str(f) in fm]
            return (sum(1 for f in fs if fm[str(f)][0] in target)/len(fs)) if fs else 0.0
        for a in A[g]['anims']:
            n=a.get('alias') or a['name']
            if n in hspa:
                s=share(frames_of_spa(a),frames_of_spa(hspa[n]))
                add(key(g,'spa',a['name']),key('94G','spa',n),'spa',conf_of(s),s,'same SPA name %s; census: %d%% of its frames match frames of 94G %s'%(n,round(100*s),n))
        for sp in A[g]['spf']:
            if sp['name'] in hspf:
                s=share(spf_frames(sp),spf_frames(hspf[sp['name']]))
                add(key(g,'spf',sp['name']),key('94G','spf',sp['name']),'spf',conf_of(s),s,'same SPF name; census: %d%% of its frames match frames of 94G %s'%(round(100*s),sp['name']))
        for f,(h,score,mir) in fm.items():
            conf='high' if score>=0.9 else 'medium' if score>=0.8 else 'low'
            add(key(g,'frame',f),key('94G','frame',h),'frame',conf,score,'census pixel match %.2f%s (frame_matches.json)'%(score,', mirrored' if mir else ''))
    M['links']=keep+out
    open(os.path.join(DATA,'anim_map.json'),'w').write(json.dumps(M,indent=1,ensure_ascii=False)+'\n')
    for k in sorted(C):print(k,C[k])
    print('total guesses',len(out),'kept entries',len(keep))
if __name__=='__main__':main()
