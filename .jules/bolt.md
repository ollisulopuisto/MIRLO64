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
