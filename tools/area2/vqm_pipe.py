#!/usr/bin/env python3
# registers whose D is another register's Q (or a RAM/DSP output): pure pipeline stages; by hierarchy and stem
import re,sys,collections
with open(sys.argv[1],errors='ignore') as source:
    txt=source.read()
depth=int(sys.argv[2]) if len(sys.argv)>2 else 4
n=int(sys.argv[3]) if len(sys.argv)>3 else 50
reg_pattern=re.compile(r'dffeas\s+(\S+)\s*\((.*?)\);',re.S)
d_port=re.compile(r'\.d\(([^)]*)\)')
driver_pattern=re.compile(r'(cyclonev_lcell_comb|dffeas|cyclonev_ram_block|cyclonev_mac|cyclonev_mlab_cell)\s+(\S+)\s*\((.*?)\);',re.S)
output_port=re.compile(r'\.(q|combout|sumout|cout|shareout|portadataout|portbdataout|dataout|resulta|resultb|result|eab_dataout)\(([^)]*)\)')
# Discover D inputs first; all registers fed by the same net share its name.
registers=[]; inputs={}; allreg=0
for m in reg_pattern.finditer(txt):
    name,body=m.groups(); allreg+=1
    d=d_port.search(body)
    if not d: continue
    net=d.group(1).strip()
    registers.append((name,inputs.setdefault(net,net)))
# Preserve scan order so a later driver of the same net still wins.
drv={}
for m in driver_pattern.finditer(txt):
    kind,name,body=m.groups()
    for o in output_port.finditer(body):
        net=inputs.get(o.group(2).strip())
        if net is not None: drv[net]=kind
del inputs
cnt=collections.Counter(); stems=collections.Counter(); tot=0
for name,net in registers:
    k=drv.get(net,'pin/other')
    if k=='cyclonev_lcell_comb': continue
    tot+=1
    parts=re.sub(r'(_I|~I)$','',name.lstrip('\\')).split('|')
    h='|'.join(x.split(':')[-1] for x in parts[:-1][:depth])
    stem=re.sub(r'\d+','#',re.sub(r'\[\d+\]','[]',parts[-1]))
    cnt[(h,k)]+=1; stems[(h,stem,k)]+=1
print("registers",allreg,"not fed by a LUT:",tot)
for (h,k),c in cnt.most_common(30): print(f"{c:6d} {k:22s} {h}")
print('---')
for (h,s,k),c in stems.most_common(n): print(f"{c:6d} {k[9:20]:12s} {h} :: {s}")
