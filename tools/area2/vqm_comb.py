#!/usr/bin/env python3
# vqm_comb.py file.vqm hier-substring [n]: lcell_comb output-name stems inside a hierarchy
import re,sys,collections
f=sys.argv[1]; sub=sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 40
c=collections.Counter()
cell=re.compile(r'^cyclonev_lcell_comb\s+\\?(\S+)')
instance=re.compile(r'~\d+$')
index=re.compile(r'\[\d+\]')
number=re.compile(r'\d+')
with open(f,errors='ignore') as stream:
    for line in stream:
        if not line.startswith('cyclonev_lcell_comb'): continue
        match=cell.match(line)
        if not match: continue
        name=match.group(1)
        if name.endswith('_I'): name=name[:-2]
        if sub not in name: continue
        sig=name.rpartition('|')[2]
        sig=number.sub('#',index.sub('[]',instance.sub('',sig)))
        c[sig]+=1
for s,k in c.most_common(n): print(f"{k:5d} {s}")
