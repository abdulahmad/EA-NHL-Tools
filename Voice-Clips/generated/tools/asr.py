import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from math import gcd
_m=None
def model():
    global _m
    if _m is None:
        from faster_whisper import WhisperModel
        _m=WhisperModel("small.en",device="cpu",compute_type="int8")
    return _m
def transcribe(path, prompt=None):
    x,sr=sf.read(path); x=x.astype(np.float32)
    g=gcd(sr,16000); x=resample_poly(x,16000//g,sr//g).astype(np.float32)
    x=np.concatenate([np.zeros(4000,np.float32),x,np.zeros(8000,np.float32)])
    s,_=model().transcribe(x,beam_size=5,language="en",initial_prompt=prompt,vad_filter=False)
    return " ".join(t.text.strip() for t in s)
