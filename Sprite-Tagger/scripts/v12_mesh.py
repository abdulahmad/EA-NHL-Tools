"""Refit the five mesh constants the last round changed without scoring.

The live scorer is fit_joints95.framed_metrics (wrong-colour and silhouette
IoU, 3 px offset search). It is applied to the 18 stored frames. Goalie
frames stay out of that mean. A constant set is kept only when it beats the
run-1 constants on that same scorer: lower wrong-colour and higher IoU.
Otherwise the run-1 numbers stay in tmpl.py.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts'))

OUT = os.path.join(ROOT, 'docs', 'model_pipeline', 'iterations', 'v12-from-final3l', 'metrics')

RUN1 = dict(GLOVE_ALONG=1.3, YOKE_BACK=(0.70, 0.62, 0.55),
            THIGH_SCALE=(1.02, 0.92), SHIN_SCALE=(1.00, 0.82), STICK_TOE=1.0)
V11 = dict(GLOVE_ALONG=0.55, YOKE_BACK=(0.48, 0.42, 0.36),
           THIGH_SCALE=(0.86, 0.76), SHIN_SCALE=(1.18, 1.02), STICK_TOE=0.82)
AXES = [
    ('GLOVE_ALONG', [1.3, 1.0, 0.7, 0.55]),
    ('YOKE_BACK', [(0.70, 0.62, 0.55), (0.60, 0.53, 0.47), (0.48, 0.42, 0.36)]),
    ('THIGH_SCALE', [(1.02, 0.92), (0.94, 0.84), (0.86, 0.76)]),
    ('SHIN_SCALE', [(1.00, 0.82), (1.09, 0.92), (1.18, 1.02)]),
    ('STICK_TOE', [1.0, 0.90, 0.82]),
]


def _apply(consts):
    import tmpl
    tmpl.GLOVE_ALONG = consts['GLOVE_ALONG']
    tmpl.YOKE_BACK = tuple(consts['YOKE_BACK'])
    tmpl.THIGH_SCALE = tuple(consts['THIGH_SCALE'])
    tmpl.SHIN_SCALE = tuple(consts['SHIN_SCALE'])
    tmpl.STICK_TOE = consts['STICK_TOE']


def _score_job(job):
    consts, xv, stick, frame, facing = job
    _apply(consts)
    import fit_joints95 as FJ
    m, _off, _eb = FJ.framed_metrics(np.array(xv, float), stick, int(frame), int(facing))
    return dict(frame=int(frame), wrong=m['wrong'], iou=m['iou'])


def score_set(consts, poses, workers=4):
    jobs = [(consts, p['xv'], p['stick'], p['frame'], p['dir']) for p in poses]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(_score_job, jobs))
    order = {p['frame']: i for i, p in enumerate(poses)}
    rows.sort(key=lambda r: order[r['frame']])
    return dict(wrong=float(np.mean([r['wrong'] for r in rows])),
                iou=float(np.mean([r['iou'] for r in rows])),
                n=len(rows), frames=rows)


def better(a, b):
    """a beats b when wrong-colour falls and IoU rises."""
    return a['wrong'] < b['wrong'] - 1e-6 and a['iou'] > b['iou'] + 1e-6


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = json.load(open(os.path.join(ROOT, 'data', 'fit_joints95.json')))
    base_poses = []
    new_poses = []
    for i, r in enumerate(doc['frames']):
        base_poses.append(dict(frame=r['frame'], dir=r['dir'],
                               xv=doc['baseline_xv'][i], stick=doc['baseline_stick'][i]))
        new_poses.append(dict(frame=r['frame'], dir=r['dir'],
                              xv=doc['xv'][i], stick=doc['stick'][i]))
    print('scoring run-1 constants on the run-1 poses', flush=True)
    run1_base = score_set(RUN1, base_poses)
    print('  %.4f / %.4f' % (run1_base['wrong'], run1_base['iou']), flush=True)
    print('scoring run-1 constants on the stored new poses', flush=True)
    run1_new = score_set(RUN1, new_poses)
    print('  %.4f / %.4f' % (run1_new['wrong'], run1_new['iou']), flush=True)
    print('scoring the unscored v11 constants on both pose sets', flush=True)
    v11_base = score_set(V11, base_poses)
    v11_new = score_set(V11, new_poses)
    print('  base %.4f / %.4f   new %.4f / %.4f' % (
        v11_base['wrong'], v11_base['iou'], v11_new['wrong'], v11_new['iou']), flush=True)

    current = dict(RUN1)
    current_score = run1_base
    tried = [dict(consts=dict(RUN1), **{k: run1_base[k] for k in ('wrong', 'iou')})]
    for axis, values in AXES:
        best_c, best_s = current, current_score
        for value in values:
            trial = dict(current)
            trial[axis] = value
            if trial == current:
                got = current_score
            else:
                print(' try', axis, value, flush=True)
                got = score_set(trial, base_poses)
                print('  %.4f / %.4f' % (got['wrong'], got['iou']), flush=True)
            tried.append(dict(consts=trial, wrong=got['wrong'], iou=got['iou'], axis=axis))
            if better(got, best_s):
                best_c, best_s = trial, got
        current, current_score = best_c, best_s
        print(' kept', axis, current[axis], '%.4f / %.4f' % (current_score['wrong'], current_score['iou']), flush=True)

    winner = current
    winner_base = current_score
    beats_run1 = better(winner_base, run1_base)
    if beats_run1:
        print('winner beats the remeasured run 1; scoring it on the stored new poses', flush=True)
        winner_new = score_set(winner, new_poses)
        _apply(winner)
        kept = 'refit'
    else:
        winner = dict(RUN1)
        winner_base = run1_base
        winner_new = run1_new
        _apply(RUN1)
        kept = 'run1'
        print('refit does not beat run 1; constants stay at the run-1 numbers', flush=True)

    # Goalie crouch, outside the 18-frame mean. The stored goalie pose, two leans.
    import tmpl
    import fit_joints95 as FJ
    g = np.array(doc.get('goalie_x') or doc['baseline_xv'][0], float)
    lean_i = FJ.NI['lean']
    goalie_rows = []
    # 407 is north, 419 is south, of the goalie stance. Not in the 18.
    for extra in (0, 12, -12, 20):
        gx = g.copy()
        gx[lean_i] = float(g[lean_i]) + extra
        rows = []
        for frame, facing in ((407, 0), (419, 4)):
            m, _o, _e = FJ.framed_metrics(gx, None, frame, facing)
            rows.append(dict(frame=frame, wrong=m['wrong'], iou=m['iou']))
        goalie_rows.append(dict(lean_delta=extra, lean=float(gx[lean_i]),
                                wrong=float(np.mean([r['wrong'] for r in rows])),
                                iou=float(np.mean([r['iou'] for r in rows])),
                                frames=rows))
        print('goalie lean%+d  %.4f / %.4f' % (extra, goalie_rows[-1]['wrong'], goalie_rows[-1]['iou']), flush=True)
    goalie_best = min(goalie_rows, key=lambda r: (r['wrong'], -r['iou']))
    goalie_kept = goalie_best['lean_delta'] == 0 or not better(goalie_best, goalie_rows[0])
    # better() requires both. If the crouch does not beat lean 0, leave goalie_x.
    if goalie_kept or goalie_best['lean_delta'] == 0:
        goalie_decision = 'goalie_x unchanged; a crouch did not beat the stored lean on both wrong-colour and IoU'
    else:
        goalie_decision = 'not written into fit_joints95.json; reported only'

    def brief(s):
        return dict(wrong=s['wrong'], iou=s['iou'], n=s['n'])

    def one(rows, frame):
        for r in rows:
            if r['frame'] == frame:
                return dict(wrong=r['wrong'], iou=r['iou'])
        return None

    report = dict(
        scorer='fit_joints95.framed_metrics, search 3 px, 18 frames, goalies excluded',
        stored_run1=dict(wrong=0.287315630703456, iou=0.7857299642240402),
        stored_v11=dict(wrong=0.5695826649597678, iou=0.563440783986411),
        stored_frame_290=dict(run1=dict(wrong=0.24571428571428572, iou=0.7719298245614035),
                              new=dict(wrong=0.6971428571428572, iou=0.40789473684210525)),
        remeasured_run1_constants_on_run1_poses=brief(run1_base),
        remeasured_run1_constants_on_stored_new_poses=brief(run1_new),
        remeasured_v11_constants_on_run1_poses=brief(v11_base),
        remeasured_v11_constants_on_stored_new_poses=brief(v11_new),
        refit_on_run1_poses=brief(winner_base),
        refit_on_stored_new_poses=brief(winner_new),
        refit_beats_remeasured_run1=bool(beats_run1),
        constants_kept=kept,
        constants=winner,
        frame_290_remeasured=dict(run1=one(run1_base['frames'], 290),
                                  stored_new_pose=one(run1_new['frames'], 290),
                                  v11_constants=one(v11_base['frames'], 290),
                                  refit=one(winner_base['frames'], 290)),
        goalie=goalie_rows,
        goalie_decision=goalie_decision,
        note='The live scorer does not reproduce the stored 0.287/0.786. Those numbers stay the historical run 1. Better, in this round, means better than the remeasured run-1 constants on the same 18 poses.',
    )
    # JSON cannot hold the tuple-keyed trial dump cleanly; convert.
    def conv(c):
        return {k: (list(v) if isinstance(v, tuple) else v) for k, v in c.items()}
    report['constants'] = conv(winner)
    report['trials'] = [dict(wrong=t['wrong'], iou=t['iou'], axis=t.get('axis'), consts=conv(t['consts'])) for t in tried]
    json.dump(report, open(os.path.join(OUT, 'mesh.json'), 'w'), indent=1)
    print('KEPT', kept)
    print('run1 remeasured %.4f / %.4f' % (run1_base['wrong'], run1_base['iou']))
    print('v11  remeasured base %.4f / %.4f  new %.4f / %.4f' % (
        v11_base['wrong'], v11_base['iou'], v11_new['wrong'], v11_new['iou']))
    print('refit %.4f / %.4f  beats %s' % (winner_base['wrong'], winner_base['iou'], beats_run1))
    print('frame 290', report['frame_290_remeasured'])
    # Write the constants back into tmpl.py so the file matches the decision.
    path = os.path.join(REPO, '3D-Player-Model-EXPERIMENTAL', 'scripts', 'tmpl.py')
    text = open(path).read()
    repl = {
        'GLOVE_ALONG = 1.3': 'GLOVE_ALONG = %s' % winner['GLOVE_ALONG'],
        'YOKE_BACK = (0.70, 0.62, 0.55)': 'YOKE_BACK = (%s, %s, %s)' % tuple(winner['YOKE_BACK']),
        'THIGH_SCALE = (1.02, 0.92)': 'THIGH_SCALE = (%s, %s)' % tuple(winner['THIGH_SCALE']),
        'SHIN_SCALE = (1.00, 0.82)': 'SHIN_SCALE = (%s, %s)' % tuple(winner['SHIN_SCALE']),
        'STICK_TOE = 1.0': 'STICK_TOE = %s' % winner['STICK_TOE'],
    }
    for old, new in repl.items():
        if old not in text:
            raise SystemExit('missing %s' % old)
        text = text.replace(old, new, 1)
    open(path, 'w').write(text)
    print('wrote', path)


if __name__ == '__main__':
    main()
