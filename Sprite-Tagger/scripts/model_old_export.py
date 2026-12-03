"""Viewer data for the Model viewer: the Nov 2026 NHL 95 PC model (3D-Player-Model-EXPERIMENTAL, v5 fit, fit6r.json).
That model has a fitted pose for 18 sprites only (the 8 glide facings, the front/back standing controls and 8 fall frames);
the viewer shows it for those frames and says 'no model' for every other frame. Output: data/model_old_95pc.json
(points: right, forward, up*cos(25 deg), normal, class). Frame numbers are 0-based (sprite-textures counts from 1).
Every SPA with its real SPAtab name comes from data/anims_95pc.json."""
import os, sys, json, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = os.path.join(os.path.dirname(ROOT), '3D-Player-Model-EXPERIMENTAL')
sys.path.insert(0, os.path.join(OLD, 'scripts'))
import tmpl
F = json.load(open(os.path.join(OLD, 'nhl95pc', 'v5_mesh', 'fit6r.json')))
ph = math.radians(25); models = {}; dirs = {}
for k, n1 in enumerate(F['frames']):
    parts, _, _ = tmpl.build(np.array(F["xv"][k]), 0.7, F['stick'][k]); pts = []
    for q in parts:
        P = q['pts']; X = np.stack([P[:, 0], P[:, 2], P[:, 1] * math.cos(ph)], 1); c = X.mean(0)
        N = X - c; N /= np.maximum(1e-9, np.linalg.norm(N, axis=1, keepdims=True))
        cl = np.asarray(q['cls']) if np.ndim(q['cls']) else np.full(len(X), q['cls'])
        for a, b, c_ in zip(X, N, cl): pts.append([round(float(a[0]), 1), round(float(a[1]), 1), round(float(a[2]), 1), round(float(b[0]), 1), round(float(b[1]), 1), round(float(b[2]), 1), int(c_)])
    models[str(n1 - 1)] = pts; dirs[str(n1 - 1)] = F['dirs'][k]
a = json.load(open(os.path.join(ROOT, 'data', 'anims_95pc.json')))
spf = {}
for g in a['spf']:
    for f in range(g['start'], g['end'] + 1): spf[f] = g['name']
spas = []
for an in a['anims']:
    fs = sorted({f for d in an['dirs'].values() for f in d['f']})
    spas.append(dict(id=an['name'], name=an['alias'], spf=spf.get(fs[0]) if fs else None, modelled=sum(str(f) in models for f in fs), dirs=an['dirs']))
out = dict(format='nhl-model-old-95pc', about=__doc__, squash=0.45, dirs=['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'], classes=tmpl.CL, fit_facing=dirs, models=models, spas=spas)
s = json.dumps(out, separators=(',', ':')); open(os.path.join(ROOT, 'data', 'model_old_95pc.json'), 'w').write(s + '\n')
print(len(spas), 'spas', sum(1 for q in spas if q['modelled']), 'with model frames', len(models), 'models', len(s) // 1024, 'KB')
