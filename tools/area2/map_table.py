#!/usr/bin/env python3
# map_table.py mirlo.map.rpt [thr] [other.map.rpt]: ALUTs / regs by entity from the Analysis & Synthesis report (optionally with a delta vs another)
import sys,re
from itertools import islice


def load(f):
    out={}; order=[]
    with open(f,errors='ignore') as report:
        lines=iter(report)
        for line in lines:
            if line.startswith('; Analysis & Synthesis Resource Utilization by Entity'):
                break
        else:
            raise ValueError('No analysis and synthesis resource utilization by entity table')
        for line in islice(lines,3,None):
            if not line.startswith(';'): break
            c=[x.strip() for x in line.rstrip('\n').split(';')[1:-1]]
            def tv(s):
                m=re.match(r'(\d+) \((\d+)\)',s); return (int(m.group(1)),int(m.group(2))) if m else (int(s),0)
            key=c[0]+'#'+c[-3]
            out[key]=(tv(c[1]),tv(c[2]),int(c[3]),c[4]); order.append(key)
    return out,order
a,order=load(sys.argv[1]); thr=int(sys.argv[2]) if len(sys.argv)>2 else 30
b=load(sys.argv[3])[0] if len(sys.argv)>3 else None
for k in order:
    n=k.split('#')[0]; (al,als),(rg,rgs),bits,dsp=a[k]
    if al<thr and rg<thr: continue
    if 'altsyncram' in n or 'dffpipe' in n: continue
    s=f"{n[:44]:44s} ALUT {al:6d} ({als:5d}) reg {rg:6d} ({rgs:5d}) DSP {dsp}"
    if b and k in b: s+=f"   dALUT {al-b[k][0][0]:+5d} (self {als-b[k][0][1]:+5d}) dreg {rg-b[k][1][0]:+5d}"
    print(s)
