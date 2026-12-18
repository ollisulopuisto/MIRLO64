#!/usr/bin/env python3
# Route-through candidates: single-input lcell_comb instances feeding a dffeas .d.
import re,sys,collections
with open(sys.argv[1],errors='ignore') as source:
    txt=source.read()
depth=int(sys.argv[2]) if len(sys.argv)>2 else 4
# Keep only the destination net set; visit matched cells one at a time.
dff_d={match.group(1).strip() for match in re.finditer(r'dffeas\s+\S+\s*\(.*?\.d\(([^)]*)\)',txt,re.S)}
cells=re.finditer(r'cyclonev_lcell_comb\s+(\S+)\s*\((.*?)\);\s*defparam.*?(?=\n\n)',txt,re.S)
cnt=collections.Counter(); tot=0; stems=collections.Counter()
for cell in cells:
    name,ports=cell.groups()
    ins=re.findall(r'\.(data[a-g]|cin|sharein)\(',ports)
    outs=re.findall(r'\.(combout|sumout|cout|shareout)\(([^)]*)\)',ports)
    if len(ins)==1 and outs and outs[0][0]=='combout' and outs[0][1].strip() in dff_d:
        parts=re.sub(r'(_I|~I)$','',name.lstrip('\\')).split('|')
        h='|'.join(x.split(':')[-1] for x in parts[:-1][:depth])
        stem=re.sub(r'\d+','#',re.sub(r'\[\d+\]','[]',parts[-1]))
        cnt[h]+=1; tot+=1; stems[(h,stem)]+=1
print("route-through (single-input, feeds a dff):",tot)
for h,c in cnt.most_common(25): print(f"{c:6d} {h}")
print("--- by stem")
for (h,s),c in stems.most_common(40): print(f"{c:6d} {h} :: {s}")
