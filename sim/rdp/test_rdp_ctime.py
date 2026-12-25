from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import rdp_ctime


def report(*files):
    output = io.StringIO()
    with TemporaryDirectory() as tmp:
        paths = []
        for i, rows in enumerate(files):
            path = Path(tmp) / f"frame{i}.csv"
            path.write_text(rows)
            paths.append(str(path))
        with patch("sys.argv", ["rdp_ctime.py", *paths]), redirect_stdout(output):
            rdp_ctime.main()
    return [row.split() for row in output.getvalue().splitlines()[1:]]


class CommandTimingTests(unittest.TestCase):
    def test_repeated_opcodes_reuse_counters_across_frames(self):
        with patch.object(rdp_ctime, "kind", wraps=rdp_ctime.kind) as kind:
            rows = report("0,24,12,6,10\n1,25,8,4,10\n" * 100,
                          "0,24,12,6,10\n1,25,8,4,10\n" * 200)
        self.assertEqual(rows, [
            ["texrect", "600", "6000", "6000", "3000", "1.00", "300"],
            ["total", "6000", "6000", "3000", "1.00"],
        ])
        self.assertEqual(kind.call_count, 2)

    def test_spellings_do_not_change_tie_order_or_large_opcode_handling(self):
        rows = report("0, 0X36 ,10,1,0\n1,0a,5,2,5\n2,+0A,5,2,5\n3,123456789,3,1,2\n")
        self.assertEqual(rows, [
            ["fillrect", "1", "10", "0", "1", "10.00", "1"],
            ["tri", "-T-", "2", "10", "10", "4", "1.00", "0"],
            ["other", "1", "3", "2", "1", "1.50", "1"],
            ["total", "23", "12", "6", "1.92"],
        ])


if __name__ == "__main__":
    unittest.main()
