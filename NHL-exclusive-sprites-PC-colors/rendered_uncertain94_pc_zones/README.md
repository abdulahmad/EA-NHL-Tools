# 94G frames whose 95 PC counterpart is a different pose, in 95 PC zones (73 frames)

The 94G frames (Genesis numbering, from 1) where 95 PC has its own redrawn look-alike in the same animation slot but not the same pose: gready 23, slambot 13, boards 16 (boardback/front/left/right), goalie high/stick/slam 16, wallleft+1 3, benchcheck 2 (`exclusive_frames.csv`, section `uncertain`). They had no art in PC sprite mode; now they do.

Same method as the 129 exclusives in `rendered_final3l_pc_locs/`: skaters by the final3l hybrid, goalies by the older J model, arm bands and sock stripes at 95 PC locations. `idx/g94_N_idx.png`: mode P, value = 95 PC index, 255 = clear. All 73 pass the 95 PC picture encode/decode round trip and use only indices that retail 95 PC frames use. `preview_bos_h/` shows them in BOS home colours; `new_pc_zones_skater.png` and `new_pc_zones_goalie.png` put the Genesis original (A) beside the PC zones (P).

The same pipeline was run on all 813 non-empty 94G frames (813/813 round trips); the 129 exclusives came out pixel-identical to `rendered_final3l_pc_locs/94g/`. The other 740 frames are matched by native 95 PC frames and are not committed. Hotspots: `ppv_banks/X94G.PPV`.
