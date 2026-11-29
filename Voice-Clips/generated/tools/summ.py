import pandas as pd
pd.set_option("display.width",250)
for r in ["rink-announcer-95pc","ron-barr-95pc","ron-barr-segacd"]:
    d=pd.read_csv(f"analysis/{r}.csv"); d["kind"]=d["clip"].str.split("_").str[-1]
    if r=="ron-barr-segacd": d["kind"]=d["clip"].str.startswith("RON").map({True:"PARA",False:"WELC"})
    print("==",r); print(d.groupby("kind")[["dur","peak_db","rms_db","noise_db","tail","lead","roll95","roll99","f0_med","f0_p10","f0_p90","f0_end"]].median().round(2).to_string())
    print(d[["peak_db","rms_db"]].describe().round(2).loc[["min","50%","max"]].to_string())
