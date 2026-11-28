import sys,json,re,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/coverage')
import matrix as M
OUT='/workspace/coverage/out/docs/'
import os; os.makedirs(OUT,exist_ok=True)
S=M.S
rows=[]
for k,r in S['PC'].iterrows():
    pc=k-1
    if r['empty']: rows.append(dict(pc_frame=pc,genesis_source='empty slot')); continue
    d=dict(pc_frame=pc,category=r.category,used_by_pc_spa=bool(r.used))
    if r.G94_class=='match': d.update(genesis_source='94G native',g94_frame=int(r.G94_best),g94_mirrored=bool(r.G94_mirror),match_score=r.G94_score)
    elif k in M.BK: d.update(genesis_source='backport',backport_tiles=f'pc_to_genesis_backport/pack/pc_{pc}_tiles.bin',backport_pieces=f'pc_to_genesis_backport/frames/pc_{pc}_sprites_org.bin',weak_94g_lookalike=int(r.G94_best) if r.G94_class=='ambiguous' and pd.notna(r.G94_best) else '',lookalike_score=r.G94_score if r.G94_class=='ambiguous' else '')
    elif k in M.RESPC: d.update(genesis_source='94G native, same slot (redraw)',g94_frame=pc+1,g94_mirrored=False)
    else: d['genesis_source']='MISSING'
    rows.append(d)
pd.DataFrame(rows).to_csv(OUT+'map_pc_frame_to_genesis.csv',index=False)
rows=[]
for k,r in S['G94'].iterrows():
    if r['empty']: rows.append(dict(g94_frame=k,pc_mode_source='empty slot')); continue
    st,src=M.pcmode('G94',k)
    d=dict(g94_frame=k,category=r.category,label=r.label,spa=r.spa,pc_class=r.PC_class,pc_best=int(r.PC_best)-1 if pd.notna(r.PC_best) else '',pc_mirrored=bool(r.PC_mirror) if pd.notna(r.PC_best) else '',pc_score=r.PC_score,
      pc_mode_status=st,pc_mode_source=src,pc_zone_render_of_94g_art=(f'rendered_final3l_pc_locs/94g/idx/g94_{k}_idx.png' if k in M.EX94 else f'rendered_uncertain94_pc_zones/idx/g94_{k}_idx.png') if (k in M.EX94 or k in M.UNC94) else '',ppv_bank='ppv_banks/X94G.PPV' if (k in M.EX94 or k in M.UNC94) else '',ppv_tag='%04d'%k if (k in M.EX94 or k in M.UNC94) else '')
    rows.append(d)
pd.DataFrame(rows).to_csv(OUT+'map_g94_frame_to_pc.csv',index=False)
# SNES
sn=pd.read_csv('/workspace/coverage/out/snes/frame_table.csv').set_index('s94_frame')
rows=[]
for k,r in S['S94'].iterrows():
    g,gs=M.genmode('S94',k); p,ps=M.pcmode('S94',k)
    d=dict(s94_frame=k,category=r.category,label=r.label,spa=r.spa,genesis_status=g,genesis_source=gs,pc_status=p,pc_source=ps)
    if k in sn.index: d.update(snes_genesis_tiles=sn.loc[k].tiles_file.replace('pack/','snes_to_pc/out/all/pack/'),snes_genesis_pieces=sn.loc[k].pieces_file.replace('frames/','snes_to_pc/out/all/frames/'),ppv_bank='ppv_banks/XSNS.PPV',ppv_tag='%04d'%k)
    rows.append(d)
pd.DataFrame(rows).to_csv(OUT+'map_s94_frame.csv',index=False)
# 93G
rows=[]
for k,r in S['G93'].iterrows():
    g,gs=M.genmode('G93',k); p,ps=M.pcmode('G93',k)
    d=dict(g93_frame=k,category=r.category,label=r.label,spa=r.spa,genesis_status=g,genesis_source=gs,pc_status=p,pc_source=ps)
    if k in M.EX93: d.update(ppv_bank='ppv_banks/X93G.PPV',ppv_tag='%04d'%k)
    rows.append(d)
pd.DataFrame(rows).to_csv(OUT+'map_g93_frame.csv',index=False)
# SPA -> frame lists per engine
sp={}
for n in M.pcspa: sp.setdefault(n,{})['PC_0based']=M.pcspa[n]
for g in ['G94','G93','S94']:
    for n in sorted(set(S[g].spa.dropna().str.split().explode())):
        sp.setdefault(n,{})[g+'_1based']=[int(f) for f in M.frames_of(g,n)]
json.dump(sp,open(OUT+'spa_frame_lists.json','w'),indent=0)
print({k:len(v) for k,v in sp.items() if k in ('SPAghighl','SPAfight','SPAgbutterfly')})
