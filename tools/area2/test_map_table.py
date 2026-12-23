"""Synthetic checks for the synthesis resource and delta report."""
import builtins
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('map_table.py')
HEADER = '; Analysis & Synthesis Resource Utilization by Entity ;\n1\n2\n3\n'


def row(name, aluts, regs):
    return f'; {name} ; {aluts} (5) ; {regs} (2) ; 0 ; 1 ; design ; left ; right ;\n'


class MapTableTests(unittest.TestCase):
    def test_first_table_and_delta_without_full_report_read(self):
        with tempfile.TemporaryDirectory() as d:
            primary = Path(d) / 'primary.rpt'
            other = Path(d) / 'other.rpt'
            primary.write_text('unrelated\n' + HEADER + row('cpu', 41, 29)
                               + row('dffpipe_internal', 60, 60) + row('small', 2, 3)
                               + '\n' + HEADER + row('wrong table', 99, 99))
            other.write_text(HEADER + row('cpu', 31, 20) + '\n' + HEADER + row('cpu', 99, 99))
            argv = [str(SCRIPT), str(primary), '30', str(other)]
            reads = []
            original_open = builtins.open

            class InputProbe:
                def __init__(self, stream):
                    self.stream = stream

                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    self.stream.close()

                def __iter__(self):
                    return iter(self.stream)

                def read(self, size=-1):
                    reads.append(size)
                    return self.stream.read(size)

            def observe(path, *args, **kwargs):
                stream = original_open(path, *args, **kwargs)
                return InputProbe(stream) if path in (str(primary), str(other)) else stream

            text = StringIO()
            with patch.object(sys, 'argv', argv), patch.object(builtins, 'open', observe), redirect_stdout(text):
                runpy.run_path(str(SCRIPT), run_name='__main__')
            self.assertEqual(text.getvalue(), f'{"cpu":44s} ALUT {41:6d} ({5:5d}) reg {29:6d} '
                             f'({2:5d}) DSP 1   dALUT {10:+5d} (self {0:+5d}) dreg {9:+5d}\n')
            self.assertNotIn(-1, reads, 'synthesis table extraction must skip whole-report reads')


if __name__ == '__main__':
    unittest.main()
