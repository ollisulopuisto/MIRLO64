#!/usr/bin/env python3
# vqm_stats.py file.vqm [depth] [top-registers]: report dffeas by hierarchy
# and stem, and lcell_comb by hierarchy.
import re,sys,collections
f=sys.argv[1]; depth=int(sys.argv[2]) if len(sys.argv)>2 else 5
regs=collections.Counter(); comb=collections.Counter()
pat=re.compile(r'^(cyclonev_lcell_comb|dffeas)\s+\\?(\S+)\s*\(')
with open(f,errors='ignore') as stream:
    for line in stream:
        match=pat.match(line)
        if not match: continue
        kind,name=match.groups()
        parts=name.split('|')
        h='|'.join(x.split(':')[-1] for x in parts[:-1][:depth])
        if kind=='dffeas':
            sig=re.sub(r'(_I|~I)$','',parts[-1])
            stem=re.sub(r'\[\d+\]','[]',re.sub(r'~\d+$','',sig))
            stem=re.sub(r'\d+','#',stem)
            regs[(h,stem)]+=1
        else:
            comb[h]+=1
print("== registers by (hier, stem)")
for (h,s),c in regs.most_common(int(sys.argv[3]) if len(sys.argv)>3 else 60): print(f"{c:6d} {h} :: {s}")
print("== lcell_comb by hier")
for h,c in comb.most_common(40): print(f"{c:6d} {h}")
