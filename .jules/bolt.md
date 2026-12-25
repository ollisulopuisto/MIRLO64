## 2026-11-07 - RSP Timing Model Bottlenecks

**Learning:** The RSP timing model in `sim/rsp/rsp_time.c` is the primary simulation bottleneck — it's called per-instruction in the loop and uses bit-field ops, loops, and `memset` on every reset. Verilator simulates the actual RTL, but the `rsp_time.c` model is used by `rsp_task -t` and `tb_rsp CYCLES=1` for cycle-exact verification.

**Action:** Target the `decode()` function's bit-field operations, the `push()` function's cascading array shifts, and the `rsp_time_reset` memset. These are hot paths called on every instruction cycle.

## 2026-11-07 - Inlined decode() in rsp_time_slot (PR #10)

**Learning:** Inlining `decode()` into `rsp_time_slot()` eliminates 1-2 redundant decode invocations per stall cycle. The decode switch statement is expensive (64-case, multiple nested ifs), and during stalls the inner loop calls `rsp_time_ready()` which re-decodes both instructions each cycle. Caching decode results in locals and inlining the `pairs()`/`ready()` condition checks removes this overhead entirely.

**Action:** For future timing-model optimizations, always check whether the hot loop re-calls decode on every iteration — cache results in locals and inline the helper conditions.

## 2026-11-07 - Inlined rsp_time_issue() in rsp_time_slot (PR #10)

**Learning:** `rsp_time_slot()` already decodes both instructions into d0/d1, but then calls `rsp_time_issue()` → `slot()` which decodes them again — 2 redundant decodes per slot. Inlining the issue logic (merge d0/d1 into u, push, counters) using the cached decodes skips those 2 decodes entirely.

**Action:** `rsp_time_issue()` is public API (called by tb_rsp.cpp) so its signature stays; only `rsp_time_slot()` inlines it. Combined win: ~27% (24 → 16 ns/instr), cycle counts identical (disproof: seed-42 task gives 1031 cycles before and after).

## 2026-11-07 - Failed optimizations in rsp_time.c (no measurable win)

**Learning:** Three candidate optimizations were tried and rejected — all within run-to-run noise:

1. **`word()` bswap** (`sim/rsp/rsp_time.c`): replaced 4 byte loads + shifts with `memcpy` + `__builtin_bswap32`. Clang -O2 already generates optimal code for this pattern. Result: ~23.7 vs ~23.7 ns/instr (identical).

2. **`push()` ring buffer** (`sim/rsp/rsp_time.c`, `rsp_time.h`): replaced the 9-assignment cascade with a ring buffer index (`h_idx`). The index computation at read sites (`h_prev()`) cancels the push() savings. Result: ~24.0-25.1 vs ~23.8-24.5 ns/instr (overlapping).

3. **`dma_update()` branchless** (`sim/rsp/rsp_time.c`): replaced `if (s->dma_busy) t->dma_wait++;` with `t->dma_wait += busy;`. Within noise: 3062-3273 ms vs 3062-3125 ms for 200 rsp_task runs.

4. **`dma()` modulo→mask** (`sim/rsp/rsp.c`): replaced `(ram + i) % s->rdram_size` with `(ram + i) & (s->rdram_size - 1)`. `dma()` is called once per DMA setup (rarely), not per cycle. Within noise.

**Action:** The rsp_time.c hot paths are already well-optimized by Clang -O2. Remaining measurable gains would require algorithmic changes (e.g., jump table for decode switch) rather than micro-optimizations. No further valid targets found in sim/rsp/.

## 2026-11-07 - N64 CPU fetch inlining (PR #11)

**Learning:** `n64_cpu_step()` in `sim/n64/cpu.c` calls `n64_read()` → `phys()` → `n64_read_phys()` for every instruction fetch. For KSEG0 addresses (where nearly all game code runs), `phys()` is just a bitmask and `n64_read_phys()` is just an RDRAM bounds check + pointer read. Inlining this fast path directly in `n64_cpu_step()` skips 2 function calls per instruction fetch. The `pc & 3 == 0` alignment check already guarantees word alignment, so `*(uint32_t *)(rdram + (pc & 0x1FFFFFFF))` is bit-identical to `rd32()`.

**Action:** ~28% win (7.3 → 5.1 ns/step, no overlap in 20-run distribution). Falls through to original `n64_read()` for non-KSEG0 addresses and KSEG0 addresses outside RDRAM (ROM, registers). Correctness verified for KSEG0, KSEG1, and ROM fetch paths.

## 2026-11-07 - N64 data bus fast-path inlining (PR #13)

**Learning:** After PR #11 inlined KSEG0 instruction fetches in `n64_cpu_step()`, data loads/stores still go through `n64_read()` → `phys()` → `n64_read_phys()` for every access. For KSEG0 RDRAM addresses (the vast majority of data accesses), `phys()` is just `va & 0x1FFFFFFF` and `n64_read_phys()` is just an RDRAM bounds check + pointer read. Inlining this fast path directly in `n64_read()`/`n64_write()` skips 2 function calls and a branch chain per data access.

**Action:** ~16-27% win (read: 4.4 → 3.7 ns/op; write: 5.0 → 3.7 ns/op, no overlap in steady-state distributions). Falls through to original `phys()`/`n64_read_phys()`/`n64_write_phys()` for non-KSEG0 addresses and KSEG0 addresses outside RDRAM (ROM, registers). Correctness verified for KSEG0/KSEG1 RDRAM (word, half, byte), write-read consistency, ROM (TLB_MISS), and past-RDRAM (-1).

## 2026-11-07 - Wild goose chase: failed optimizations outside rsp_time.c

**Learning:** Three more candidates tried and rejected — all within run-to-run noise:

1. **`dither_n64()` unroll** (`lang/c/rdp/rdp.c`): replaced the per-channel pointer-array loop with unrolled per-channel code. Result: ~2953-3180 ms vs ~2992-3181 ms for 100 rdp_task runs (overlapping).

2. **`draw_pixel` inline** (`lang/c/rdp/rdp.c`): added `static inline` to enable loop-invariant hoisting in the per-span pixel loop. Result: ~3044-3224 ms vs ~3031-3246 ms for 100 rdp_task runs (overlapping).

3. **`phys()` TLB last-hit cache** (`sim/n64/bus.c`, `n64.h`): added `tlb_last` field and started the TLB scan from the last matching entry. The modulo/branch overhead cancelled any benefit. Result: ~4.5-5.0 ns/read vs ~3.3-3.6 ns/read baseline (actually slower).

**Action:** Clang -O2 already generates near-optimal code for these patterns. The only wins come from eliminating entire function call layers (RSP decode inlining, N64 CPU fetch inlining, N64 data bus fast path), not from micro-optimizing what's already there.

## 2026-11-07 - N64 CPU instruction decode fast paths (PR #16)

**Learning:** After PR #11 inlined KSEG0 instruction fetches and PR #13 inlined KSEG0 data loads/stores in `sim/n64/bus.c`, the remaining hot path in `n64_cpu_step()` is the 64-case `switch (op)` decode with nested switches — every instruction pays the full switch lookup. Adding explicit `if` fast paths before the switch for the 8 most common op codes (ADDI, LW, SW, BEQ, ADDU, NOP, LUI, ORI) lets them skip the switch entirely via `goto done` to the shared epilogue (`r[0] = 0`). Uncommon instructions fall through to the original switch with only a few extra comparisons.

**Action:** ~10% win (195 → 220 Msteps/s, no overlap in 15-run distribution). Falls through to the original switch for all other op codes including COP0/COP1/COP2, 64-bit ops, and complex loads/stores. Correctness verified for all fast-path instructions plus GPR0 zeroing, branch taken/not-taken, and switch-path fallback (SUBU).

## 2026-11-07 - Per-process startup cost: RSP reciprocal ROM build

**Learning:** For the short tasks the host tools run (`rsp_task`, `rdp_task`, `tb_rsp`, `tb_dpc`, `tb_rdp`), the hot spot was not the interpreter but `make_roms()` in `sim/rsp/rsp.c` (first `rsp_reset`): the inverse-square-root table was built by a linear search from 2^17 (~15M steps, ~16 ms per process). `sim/rsp/make_div_rom.py` mirrors it and took ~3 s in CI. Bisection in C and `math.isqrt` in Python give byte-identical tables.

**Action:** Profile whole short runs with `perf record` before optimizing per-instruction code: one-time setup can dominate. The Python script generates `rtl/rsp/rsp_div_rom.hex` for the RTL (`$readmemh`) and must match the C model's tables, so change both together.
## 2026-12-15 - Batch big-endian geometry ROM header formatting

The geometry build already supplies big-endian bytes. Format four-byte groups
with `bytes.hex` and emit the lines together instead of unpacking and formatting
each integer in Python. Two synthetic ROMs at the linker limits (16 and 64 KiB)
took 12.112 to 8.676 ms median over 40 alternating pairs, with byte-identical C
headers. No firmware execution or overall build timing claim.

## 2026-12-22 - Reuse symbol ranges in geometry profile reports

Neighboring PCs in a simulator histogram commonly share one symbol. Reuse
its interval until a PC leaves it, then use the original binary search. On
synthetic 4,608 and 98,304-PC profiles, command medians went from 16.6 to
14.6 and 78.5 to 51.0 ms; output was identical. Simulator runtime is unchanged.

## 2026-12-20 - Read only the latest fitter entity table into memory

Scan the report line by line and keep only the latest entity table before
parsing. On a synthetic 33.7 MB fit report, median peak RSS was 94,058 to
12,620 KiB and time was 110.0 to 82.1 ms with identical output. Quartus
compilation is unchanged.

## 2026-12-20 - Stop synthesis report scans at the first resource table

The synthesis map comparison can stop after the first resource table in each
input. With two synthetic 27.4 MB reports, comparison time fell from 195.7 to
33.3 ms and peak RSS from 108,528 to 12,732 KiB, with byte-identical output.
The gain depends on table position and does not speed up the synthesizer.

## 2026-11-02 - Hoisting Closures and Replacing Dict Hashing in Python Spec Models

**Learning:** In high-volume test verification harnesses (like `pad_test.py`), defining helper functions inside hot loops creates tens of thousands of function closure objects and stack frame setup overhead. Additionally, indexing 5-bit integer fields through Python dicts (`.get()`) incurs hash calculation and collision check overhead compared to direct indexing into precomputed flat lists (`CODE_BIT_LUT`, `OUT_LUT`).
**Action:** When validating thousands of hardware states against reference specs in Python test scripts, hoist helper functions outside test dispatch loops and precompute flat array lookups for bounded integer ranges (e.g., 0..31).

## 2026-11-05 - Selective Stderr/Stdout Line-Buffering in Shared C Test Harnesses

**Learning:** When C test helper binaries (like `pad_host.c`) are shared between high-throughput batch test runners (`pad_test.py` processing 21k+ lines at once) and interactive per-assertion runners (`ctrl_test.py`), unconditionally enabling `setlinebuf(stdout)` causes a significant throughput penalty in batch tests due to tens of thousands of individual write syscalls. Conversely, default block-buffering deadlocks interactive line-by-line callers over pipes.
**Action:** Guard line-buffering in C test harnesses behind a command-line flag (`-u`), allowing interactive test scripts to maintain persistent subprocess communication without process spawn overhead while batch runners retain high-throughput block buffering.

## 2026-11-11 - Precomputing Bounded Bitmask LUTs vs High-Entropy Keyspace Arrays

**Learning:** When evaluating bitwise hardware state mappings in Python (e.g. `pad_test.py`), precomputing full 16-bit tables (65,536 elements) introduces significant module-level initialization overhead (~280ms) that can negate loop savings on sub-second test runs. However, isolating the low-entropy subfield (such as 4-bit D-pad masks with 16 states) reduces the lookup table setup to <0.1ms while completely eliminating repeated boolean comparisons, branch evaluations, and vector construction across 21k+ hot-path evaluations.
**Action:** When replacing boolean arithmetic or bit manipulation with LUTs in ephemeral test scripts, project the input down to the minimal subfield (e.g. `k_mask & DPAD_MASK`, 16 entries) instead of constructing large keyspace lookup arrays.

## 2026-12-17 - Stream Pocket bitstream packaging

Reverse each 1 MiB block and update the printed checksum while writing,
without reopening the output for a second scan. On a synthetic 16 MiB RBF,
median peak RSS was 46,814 to 18,154 KiB and wall time 43.15 to 33.22 ms
across six paired processes. Each output matched byte for byte. In-place
conversion keeps the prior read-before-write behavior.

## 2026-12-17 - Skip unreported VQM instance stats

Only register stems and combinational hierarchy totals appear in the terminal
report. Avoid normalizing combinational names or processing unreported instance
kinds. A synthetic 180,000-instance file took 809 to 327 ms median across eight
paired CLI runs, with identical stdout. This does not change Quartus runtime.

## 2026-12-18 - Stream release ZIP members

Write ordinary input files to ZIP members in 1 MiB blocks instead of holding
entire inputs in memory. Keep metadata overrides and snapshot reads for aliases
of the destination. A synthetic 32 MiB bitstream plus runtime used 77,950 to
32,504 KiB median peak RSS, with byte-identical ZIPs across six process pairs.

## 2026-12-17 - Iterate VQM route-through matches

Consume cell matches one at a time and build the destination-net set without
an intermediate match list. A synthetic 30 MB netlist used 117,232 to 68,658
KiB median peak RSS with identical stdout. The source text is still retained;
this is not a streaming file parser and does not affect Quartus runtime.

## 2026-12-18 - Filter VQM combinational names before normalization

Use a compiled line pattern and check the hierarchy substring before applying
stem substitutions. A synthetic 25 MB report took 474 to 158 ms with a narrow
filter and 722 to 279 ms without one, with byte-identical stdout. This is
standalone report time, not fitter runtime.

## 2026-12-19 - Index VQM pipeline drivers only for register inputs

Keep drivers only for nets used as register D inputs. Reuse the compiled
patterns and share names for repeated inputs. Two synthetic netlists with
opposite logic/register ratios produced identical reports: median peak RSS
fell about 40% and 12%, and elapsed time about 14% and 12%, respectively.

## 2026-12-20 - Stop the fitter comparison at the first entity table

Scan each input through its first entity table instead of reading and splitting
both reports in full. For two synthetic 31.4 MB reports the comparison took
196.5 to 32.9 ms median and used 122,382 to 12,320 KiB peak RSS. Eight paired
runs produced identical stdout. The fitter itself is unchanged.

## 2026-12-22 - Compare matching geometry frames in one byte check

Skip the Python pixel loop for identical framebuffers. A synthetic 268x240
frame comparison and 2,048 command words took 16.7 to 11.4 ms median with
process startup across 20 paired runs. Mismatch counts and exit codes are
unchanged; this does not speed up the simulator itself.

## 2026-12-23 - Reuse decoded RSP trace counter buckets

A simulator instruction log often repeats the same words in tight loops.
Reuse their existing counter buckets with a per-file cache capped at 4,096
words. Parsing and aggregation still run for every executed instruction.
On a 262,144-line synthetic trace, one report fell from 234 to 96 ms median
with identical stdout. A deliberately all-unique trace was about 5% slower.
This speeds up the report command, not RSP execution or release builds.

## 2026-12-24 - Batch recurring draw states in RDP statistics

Count primitives by opcode, other modes, combiner and selected tile format
before formatting report keys. Flush after 4,096 distinct states so the new
working counter stays bounded, even across long inputs. A 264,005-line
synthetic mixed verbose trace took 683.7 to 316.8 ms median with identical
stdout, and a deliberately all-distinct state stream took 182.7 to 189.6 ms.
Measurements are on Linux x86-64, Python 3.10.12, ten paired processes. This
speeds up the statistics command, not the simulator or Pocket core.

## 2026-12-24 - Skip scalar redecoding in ROM microcode scans

The RSP scanner still classifies all words to find plausible runs, but only
COP2, LWC2 and SWC2 can yield vector positions in those runs. Check the primary
opcode before decoding a second time. Three synthetic ~3 MiB ROMs ran 20–33%
faster (ten alternating CLI pairs each, CPython 3.10.12 on Linux x86-64) with
identical reports and exit codes. This speeds up the scanner, not emulation.

## 2026-12-25 - Reuse RDP timing buckets across rows and files

The timing report caches the counter list for a repeated two-character opcode
in one report. The cache holds at most 256 entries, and other spellings still
use the original hex parser and classifier. Three synthetic 240,000-row input
sets ran 17–36% faster, with identical reports over 12 alternating CLI pairs
per set (CPython 3.10.12, Linux x86-64). This speeds up the timing report, not
the simulation or the RDP.

## 2026-12-25 - Stream timestamp triples in the RDP flow report

Walk arrivals, command starts and command stops together instead of indexing
three list entries per word. The last command still stops at the end of the
RDP run. On synthetic 120,000-word logs, 1, 4 and 12 scenarios took 11%, 25%
and 35% less CLI time in ten alternating pairs each (CPython 3.10.12 on Linux
x86-64). Reports matched. This speeds up the scenario report, not simulation.
