import struct
SST=0x2C648
def parse(rom, sid):
    """cart song stream -> (notes [(s,e,p,v,ch)], other events [(frame,st,a,b)])"""
    p=struct.unpack('>I',rom[SST+sid*4:SST+sid*4+4])[0]
    t=rom[p]; i=p+1; on={}; notes=[]; other=[]
    while True:
        st,a,b,d=rom[i],rom[i+1],rom[i+2],rom[i+3]
        if st==0: break
        k=st&0x70
        if k==0x10 and b>0: on[(st&15,a)]=(t,b)
        elif k==0x00 or (k==0x10 and b==0):
            if (st&15,a) in on: s,v=on.pop((st&15,a)); notes.append((s,t,a,v,st&15))
        elif st!=0xFF: other.append((t,st,a,b))
        t+=d; i+=4
    return notes, other, t
