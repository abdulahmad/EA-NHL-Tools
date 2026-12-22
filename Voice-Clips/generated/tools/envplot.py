import sys, soundfile as sf, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
out=sys.argv[1]; clips=sys.argv[2:]
fig,ax=plt.subplots(len(clips),2,figsize=(13,1.9*len(clips)))
for i,c in enumerate(clips):
    x,sr=sf.read(c); fr=int(sr*0.01)
    e=[20*np.log10(np.sqrt(np.mean(x[j:j+fr]**2))+1e-6) for j in range(0,len(x)-fr,fr)]
    ax[i,0].plot(np.arange(len(e))*0.01,e,color="black"); ax[i,0].set_ylim(-70,0); ax[i,0].set_title(c.split("/")[-2][:14]+"/"+c.split("/")[-1],fontsize=13)
    ax[i,1].specgram(x+1e-7,Fs=sr,NFFT=256,noverlap=192,cmap="gray_r"); ax[i,1].set_ylim(0,8000)
plt.tight_layout(); plt.savefig(out,dpi=72)
