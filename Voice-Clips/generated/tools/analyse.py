import sys, glob, os, csv, json, numpy as np, soundfile as sf
from scipy.signal import welch
def db(x): return 20*np.log10(max(x,1e-9))
def analyse(path):
    x, sr = sf.read(path); x = x.astype(float)
    n = len(x); fr = int(sr*0.02)
    env = np.array([np.sqrt(np.mean(x[i:i+fr]**2)) for i in range(0, n-fr, fr)]) if n > fr else np.array([0])
    pk = np.max(np.abs(x)) if n else 0
    act = env > 10**(-35/20)*env.max() if env.max()>0 else env>0
    active_rms = np.sqrt(np.mean(x[:len(act)*fr][np.repeat(act, fr)]**2)) if act.any() else 0
    # noise floor: 10th percentile frame rms
    nf = np.percentile(env, 5)
    # speech end: last frame above -20 dB of max; tail: from there to last frame above -45 dB of max
    thr_s = env.max()*10**(-20/20); thr_t = env.max()*10**(-45/20)
    idx_s = np.where(env > thr_s)[0]; idx_t = np.where(env > max(thr_t, nf*1.5))[0]
    tail = (idx_t[-1]-idx_s[-1])*0.02 if len(idx_s) and len(idx_t) else 0
    lead = idx_s[0]*0.02 if len(idx_s) else 0
    f, P = welch(x, sr, nperseg=1024); c = np.cumsum(P)/np.sum(P)
    roll95 = f[np.searchsorted(c, 0.95)]; roll99 = f[np.searchsorted(c, 0.99)]
    # pitch: autocorrelation on voiced frames
    f0s=[]; w=int(sr*0.04)
    for i in range(0, n-w, w//2):
        s = x[i:i+w]
        if np.sqrt(np.mean(s**2)) < env.max()*0.3: continue
        s = s-s.mean(); ac = np.correlate(s, s, 'full')[w-1:]
        lo, hi = int(sr/350), int(sr/70)
        if hi >= len(ac): continue
        k = lo+np.argmax(ac[lo:hi])
        if ac[k] > 0.4*ac[0]: f0s.append(sr/k)
    # last-third vs first-two-thirds pitch
    return dict(dur=n/sr, sr=sr, peak_db=db(pk), rms_db=db(active_rms), noise_db=db(nf), tail=tail, lead=lead,
                roll95=roll95, roll99=roll99, f0_med=float(np.median(f0s)) if f0s else 0,
                f0_p10=float(np.percentile(f0s,10)) if f0s else 0, f0_p90=float(np.percentile(f0s,90)) if f0s else 0,
                f0_end=float(np.median(f0s[-3:])) if len(f0s)>=3 else 0)
if __name__ == "__main__":
    d = sys.argv[1]; rows=[]
    for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
        r = analyse(p); r["clip"] = os.path.basename(p)[:-4]; rows.append(r)
    out = sys.argv[2]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["clip"]+[k for k in rows[0] if k!="clip"]); w.writeheader()
        for r in rows: w.writerow({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
