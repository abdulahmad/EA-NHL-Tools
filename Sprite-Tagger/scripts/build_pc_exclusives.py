"""Build data/95pc.exclusives.json: the 95 PC frames that have no 94G equivalent.

The Sprite Tagger shows only these frames for the 95 PC set. The tag file
(data/95pc.tags.json) is not read or written: every 95 PC tag stays in it, the
other frames are only hidden.

Criterion (all from the platform census, docs/platform-census/frames_matrix.csv,
whose PC numbers are 0-based like the game):
  * the census G94_class of the PC frame is 'none' (its best 94G candidate scored
    below the ambiguous threshold, so there is no 94G match and no ambiguous match), and
  * no 94G frame names it as its PC match or ambiguous match (reverse check), and
  * the frame is not empty.
Frames with a 94G equivalent are mostly the same pose one number lower
(94G frame N = PC frame N-1); that rule is reported for context, it is not
used to drop frames on its own.

Env: NHL_CENSUS_CSV (default: the box path of frames_matrix.csv)
"""
import os,sys,csv,json,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import DATA,save_json

CENSUS=os.environ.get('NHL_CENSUS_CSV','/workspace/pc-sprite-gaps/tools/sprite-textures/docs/platform-census/frames_matrix.csv')

def main():
    rows=list(csv.DictReader(open(CENSUS)))
    pc={int(r['frame']):r for r in rows if r['set']=='PC'}
    g94={int(r['frame']):r for r in rows if r['set']=='G94'}
    rev={int(r['PC_best']) for r in g94.values() if r['PC_class'] in('match','ambiguous') and r['PC_best']!=''}
    empty={f for f,r in pc.items() if r['empty']=='True' or r['G94_class']==''}
    none={f for f,r in pc.items() if r['G94_class']=='none'}
    keep=sorted(none-rev-empty)
    has94={f for f,r in pc.items() if r['G94_class'] in('match','ambiguous')}
    nminus1=sum(1 for f in has94 if pc[f]['G94_best']!='' and int(pc[f]['G94_best'])==f+1)
    census_excl=sum(1 for f in keep if pc[f]['exclusive']=='True')
    weak=[f for f in keep if (f+1) in g94 and g94[f+1]['PC_best']!='' and int(g94[f+1]['PC_best'])==f]
    cats=collections.Counter((pc[f]['category'] or 'none').rstrip('?') for f in keep)
    out={'format':'nhl-sprite-frame-subset','version':1,'game':'95PC','frame_base':0,
         'about':'Frames of the 95 PC set the Sprite Tagger shows: the 95 PC exclusives (no 94G equivalent). The tag file keeps every frame; frames not listed here are only hidden.',
         'criterion':"census G94_class is 'none' for the PC frame (no 94G match and no ambiguous 94G match), no 94G frame names it as its PC match or ambiguous match, and the frame is not empty",
         'source':'tools/sprite-textures/docs/platform-census/frames_matrix.csv (PC numbers 0-based)',
         'stats':{'pc_frames':len(pc),'exclusive':len(keep),'with_94g_equivalent':len(has94),
                  'equivalent_at_94g_n_equals_pc_n_minus_1':nminus1,'empty':sorted(empty),
                  'census_exclusive_in_all_sets':census_excl,'no_94g_but_in_another_set':len(keep)-census_excl,
                  'weak_index_pair_kept':weak,'categories':dict(sorted(cats.items()))},
         'frames':keep}
    save_json(os.path.join(DATA,'95pc.exclusives.json'),out)
    print('95PC exclusives',len(keep),'of',len(pc),'| with 94G equivalent',len(has94),'(N-1 rule holds for',nminus1,') | empty',sorted(empty),
          '| census exclusive-in-all-sets',census_excl,'| weak N-1 pairs kept',weak,'|',dict(cats))

if __name__=='__main__':
    main()
