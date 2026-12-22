"""Matched-phrase analysis: render the exact words of an original (measurement reference only) with a given parameter set, align the render to the original with DTW on MFCC,
and compare per time-bin: duration ratio, pitch contour, loudness envelope; plus aligned spectral tilt / formants.  Bins are over our render's speech span (8 bins)."""
import sys, os, json, numpy as np, soundfile as sf, parselmouth
sys.path.insert(0, os.path.dirname(__file__)); import r2_stats as R, vmetrics
NB = 8
def prep(x, sr):
    h = int(0.01 * sr); n = len(x) // h; e = 20 * np.log10(np.sqrt(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1)) + 1e-9); idx = np.where(e > e.max() - 32)[0]; return e, idx[0], idx[-1]
def feats(path):
    x, sr = sf.read(path); x = (x if x.ndim == 1 else x[:, 0]).astype(float); e, a, b = prep(x, sr); M = R.mfcc_frames(x, sr)[:, 1:13]; n = min(len(M), len(e)); M = M[:n]; e = e[:n]
    f = vmetrics.pitch(x, sr)[:n]; f = np.pad(f, (0, max(0, n - len(f))))[:n]; b = min(b, n - 1)
    sl = slice(a, b + 1); M = M[sl]; M = (M - M.mean(0)) / (M.std(0) + 1e-6); fv = f[sl]; st = np.full(len(fv), np.nan); v = fv > 0
    if v.sum() > 3: st[v] = 12 * np.log2(fv[v] / np.median(fv[v]))
    return dict(M=M, e=e[sl], st=st, f=fv, sr=sr, n=b - a + 1, x=x, a=a)
def dtw(A, B):
    n, m = len(A), len(B); C = np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)); D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0; P = np.zeros((n + 1, m + 1, 2), int)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = (D[i - 1, j - 1] + 2 * C[i - 1, j - 1], (i - 1, j - 1))
            if i > 1 and j > 0 and D[i - 2, j - 1] + 2 * C[i - 1, j - 1] + C[i - 2, j - 1] < best[0]: best = (D[i - 2, j - 1] + 2 * C[i - 1, j - 1] + C[i - 2, j - 1], (i - 2, j - 1))
            if j > 1 and D[i - 1, j - 2] + 2 * C[i - 1, j - 1] + C[i - 1, j - 2] < best[0]: best = (D[i - 1, j - 2] + 2 * C[i - 1, j - 1] + C[i - 1, j - 2], (i - 1, j - 2))
            D[i, j], P[i, j] = best
    i, j = n, m; path = []
    while (i, j) != (0, 0):
        path.append((i - 1, j - 1)); i, j = P[i, j]
        if i < 0 or j < 0: break
    path.reverse(); return path, D[n, m] / (n + m)
def compare(orig_path, ours_path):
    o = feats(orig_path); u = feats(ours_path); path, cost = dtw(u["M"], o["M"])    # i over ours, j over orig
    ours_to_orig = {}; 
    for i, j in path: ours_to_orig.setdefault(i, []).append(j)
    n = u["n"]; res = dict(cost=float(cost), dur_ratio=float(o["n"] / u["n"]))
    st_o = np.array([np.nanmedian(o["st"][ours_to_orig[i]]) if i in ours_to_orig and np.isfinite(o["st"][ours_to_orig[i]]).any() else np.nan for i in range(n)])
    e_o = np.array([np.median(o["e"][ours_to_orig[i]]) if i in ours_to_orig else np.nan for i in range(n)])
    stretch = []; dst = []; tgt = []; de = []; edges = np.linspace(0, n, NB + 1).astype(int)
    for b in range(NB):
        lo, hi = edges[b], max(edges[b] + 1, edges[b + 1]); js = [j for i in range(lo, hi) if i in ours_to_orig for j in ours_to_orig[i]]
        stretch.append((max(js) - min(js) + 1) / (hi - lo) if js else np.nan)
        d = u["st"][lo:hi] - st_o[lo:hi]; dst.append(np.nanmedian(d) if np.isfinite(d).any() else np.nan); t = st_o[lo:hi]; tgt.append(np.nanmedian(t) if np.isfinite(t).any() else np.nan)
        loud = u["e"][lo:hi] > u["e"].max() - 25; de.append(np.nanmedian((e_o[lo:hi] - u["e"][lo:hi])[loud]) if loud.any() else np.nan)
    res.update(stretch=stretch, dst=dst, tgt=tgt, de=de)
    both = np.isfinite(u["st"]) & np.isfinite(st_o); res["f0_rmse_st"] = float(np.sqrt(np.mean((u["st"][both] - st_o[both]) ** 2))) if both.sum() > 3 else np.nan
    loud = u["e"] > u["e"].max() - 25; ee = (u["e"] - np.nanmedian(u["e"][loud])) - (e_o - np.nanmedian(e_o[loud])); res["env_rmse_db"] = float(np.sqrt(np.nanmean(ee[loud] ** 2)))
    res["final_stretch"] = float(np.nanmean(stretch[-2:])); res["ours_dur"] = n * 0.01; res["orig_dur"] = o["n"] * 0.01
    return res
