import sys
rom=open(sys.argv[1],'rb').read()
base=0x2C248
for log in sys.argv[2:]:
    addr=[0,0]; seq={}; found={}
    for line in open(log):
        t,p,v=line.split()
        if p in 'RE': continue
        p=int(p);v=int(v)
        part=p>>1
        if p&1==0: addr[part]=v; continue
        r=addr[part]
        if r==0x2a: continue
        if 0x30<=r<=0xb6:
            ch=(r&3)+3*part
            if r>=0x30 and r<0x34: seq[ch]=[]
            if ch in seq: seq[ch].append((r,v))
            if r>=0xb4 and ch in seq:
                vals=bytes(x for _,x in seq.pop(ch))
                if len(vals)==30:
                    i=rom.find(vals,base)
                    n=(i-base)//32 if i>=0 else None
                    found.setdefault(n,set()).add(ch)
    print(log,{k:sorted(v) for k,v in found.items()})
