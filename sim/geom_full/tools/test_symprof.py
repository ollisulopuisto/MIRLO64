"""Geometry profile symbol lookup with sorted and out-of-order PCs."""
import bisect
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('symprof.py')
SYMBOLS = '''00000100 00000004 t skipped_alias
00000100 00000004 T function
00000110 00000000 W marker
00000120 00000008 t tail
'''


class SymbolProfileTests(unittest.TestCase):
    def test_symbol_range_reused_without_changing_gap_or_alias_counts(self):
        text = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / 'pcs.txt'
            profile.write_text('ff 1\n100 2\n101 3\n103 4\n104 5\n10f 6\n110 7\n111 8\n120 9\n121 10\n103 11\n')
            with patch.object(sys, 'argv', [str(SCRIPT), 'unused.elf', str(profile)]), \
                 patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout=SYMBOLS)), \
                 patch.object(bisect, 'bisect_right', wraps=bisect.bisect_right) as lookup, redirect_stdout(text):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        counts = dict(line.split()[::-2] for line in text.getvalue().splitlines()[:-1])
        self.assertEqual(counts, {'?ff': '1', 'function': '20', '?104': '5', '?10f': '6',
                                  'marker': '7', '?111': '8', 'tail': '19'})
        self.assertTrue(text.getvalue().endswith('total 66\n'))
        self.assertLess(lookup.call_count, 11, 'adjacent PCs inside one lookup interval should reuse it')


if __name__ == '__main__':
    unittest.main()
