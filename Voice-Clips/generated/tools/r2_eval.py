"""r2_eval.py role dir  -> distances of rendered clips in dir (named <clip>.wav, kind from metrics.json) to the original style averages"""
import sys, os, json, glob, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import r2_stats as R
ORIG = json.load(open("/workspace/voice-review/metrics/r2_orig_feats.json"))
def evaluate(role, d, verbose=True):
    meta = json.load(open(f"{d}/metrics.json")); kinds = {}
    for fn, v in meta.items():
        p = f"{d}/{fn}.wav"
        if os.path.exists(p):
            r = R.feat(p)
            if r: kinds.setdefault(v["kind"] if role != "scouting-host" else "PCM", []).append(r)
    allf = sum(kinds.values(), []); out = {"all": R.dists(allf, ORIG[f"{role}|None"])}
    for k, fs in kinds.items():
        out[k] = R.dists(fs, ORIG[f"{role}|{k if role != 'scouting-host' else None}"])
        out[k]["n"] = len(fs)
    if verbose:
        for k, d_ in out.items():
            print(f"{role[:6]} {k:4s} n={d_.get('n','-')}  mfcc={d_['mfcc']:.2f} ltas={d_['ltas_db']:.2f}dB formants(F1-3)={[round(x) for x in d_['formant_hz']]} hnr={d_['hnr']:+.1f} crest={d_['crest']:+.1f} dyn={d_['dyn']:+.1f} decay={d_['decay']:+.1f} noise={d_['noise']:+.1f} lastrun={d_['lastrun']:+.2f} peakpos={d_['peakpos']:+.2f} contour={d_['contour_mae_st']:.2f}st rms={d_['rms']:+.1f}")
    return out
if __name__ == "__main__": evaluate(sys.argv[1], sys.argv[2])
