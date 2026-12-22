import os, sys, subprocess, bisect, collections
elf, prof = sys.argv[1], sys.argv[2]
syms = []
# CROSS=<prefix> picks the binutils (riscv-none-elf- by default; mips-linux-gnu- for a MIPS elf)
for l in subprocess.run([os.environ.get("CROSS", "riscv-none-elf-") + "nm", "-n", "-S", elf], capture_output=True, text=True).stdout.splitlines():
    p = l.split()
    if len(p) == 4 and p[2] in "tTwW": syms.append((int(p[0],16), int(p[1],16), p[3]))
addrs = [s[0] for s in syms]
agg = collections.Counter(); tot = 0
# PC histograms from the simulator are ordered, so consecutive entries often
# share a symbol. Keep bisect for gaps, new ranges and unsorted profiles.
start = end = 0
with open(prof) as profile:
    for l in profile:
        pc, n = l.split(); pc = int(pc,16); n = int(n); tot += n
        if not start <= pc < end:
            i = bisect.bisect_right(addrs, pc) - 1
            if i < 0:
                agg["?%x" % pc] += n
                continue
            addr, size, candidate = syms[i]
            limit = addr + max(size, 1)
            if pc >= limit:
                agg["?%x" % pc] += n
                continue
            # A later start wins even if symbol sizes overlap.
            start, end, name = addr, min(limit, addrs[i+1]) if i+1 < len(addrs) else limit, candidate
        agg[name] += n
for name, n in agg.most_common(int(sys.argv[3]) if len(sys.argv) > 3 else 20):
    print("%10d %5.1f%%  %s" % (n, 100.0*n/tot, name))
print("total", tot)
