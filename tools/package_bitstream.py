#!/usr/bin/env python3
"""Turn a Quartus .rbf into the openFPGA `bitstream.rbf_r` the Pocket needs.

Every byte must be bit-reversed (bit7<->bit0, bit6<->bit1, ...) per Analogue's
packaging docs. Skipping this produces a core that fails on hardware with
"RS: Bridge not responding" even for byte-for-byte unmodified RTL, because the
fault is in packaging rather than in the design -- it builds fine and is a
plausible size, it just never boots.

Usage: package_bitstream.py <in.rbf> <out.rev> [<archive_dir> <tag>]

If an archive dir and tag are given, a copy is kept there as
`mirlo-<tag>.rev` so a 20-minute build can be A/B tested later without
recompiling. Bitstreams are not committed to the repository: releases carry
them (tools/make_release.py).
"""
import hashlib
from itertools import chain
import os
import shutil
import sys

REV = bytes(int(f"{b:08b}"[::-1], 2) for b in range(256))


def main():
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]

    digest = hashlib.md5()
    total = 0
    with open(src, "rb") as source:
        first = source.read(1024 * 1024)
        if not first:
            sys.exit(f"{src} is empty -- the compile did not produce a bitstream")
        # Keep the old read-before-write behavior for an existing alias.
        if os.path.exists(dst) and os.path.samefile(src, dst):
            chunks = (first + source.read(),)
        else:
            chunks = chain((first,), iter(lambda: source.read(1024 * 1024), b""))
        with open(dst, "wb") as output:
            for chunk in chunks:
                reversed_chunk = chunk.translate(REV)
                output.write(reversed_chunk)
                digest.update(reversed_chunk)
                total += len(reversed_chunk)

    print(f"{src} -> {dst}")
    print(f"  {total} bytes, md5(reversed)={digest.hexdigest()[:8]}")

    if len(sys.argv) == 5:
        archive_dir, tag = sys.argv[3], sys.argv[4]
        os.makedirs(archive_dir, exist_ok=True)
        keep = os.path.join(archive_dir, f"mirlo-{tag}.rev")
        shutil.copy2(dst, keep)
        print(f"  archived: {keep}")


if __name__ == "__main__":
    main()
