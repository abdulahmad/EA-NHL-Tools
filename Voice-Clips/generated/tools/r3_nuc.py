"""Stressed-vowel length proxy: duration (ms) of the contiguous stretch around the loudest nucleus that stays within 4 dB of it; and its share of the voiced span."""
import sys, os, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__)); import r2_stats as R
def nuc(path, rel=4.0):
    x, sr = sf.read(path); x = x if x.ndim == 1 else x[:, 0]; h = int(0.005 * sr); n = len(x) // h
    e = 20 * np.log10(np.sqrt(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1)) + 1e-9); e = np.convolve(e, np.ones(3) / 3, "same"); i = int(np.argmax(e)); a = i; b = i
    while a > 0 and e[a - 1] > e[i] - rel: a -= 1
    while b < n - 1 and e[b + 1] > e[i] - rel: b += 1
    loud = np.where(e > e.max() - 25)[0]; span = (loud[-1] - loud[0] + 1) * 0.005
    return (b - a + 1) * 5.0, (b - a + 1) * 0.005 / span, (i - loud[0]) / max(1, loud[-1] - loud[0])
def summ(files):
    r = np.array([nuc(f) for f in files]); return "plateau %.0f ms  share %.2f  peakpos %.2f" % (np.median(r[:, 0]), np.median(r[:, 1]), np.median(r[:, 2]))
if __name__ == "__main__":
    role = sys.argv[1]
    for kind in sys.argv[3:]:
        print(kind, "orig", summ(R.ref_files(role, kind)))
        fs = [f for f in glob.glob(sys.argv[2] + "/*.wav") if f.endswith(f"_{kind}.wav")]; print(kind, "ours", summ(fs))
