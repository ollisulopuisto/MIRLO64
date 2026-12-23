"""Synthetic report tests for the compact fitter resource table."""
from contextlib import redirect_stdout
import builtins
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('entity_table.py')


def row(name, alms, regs, m10k=0, dsp=0):
    return '; ' + ' ; '.join((name, alms, '0', '0', '0', '0', '0', regs,
                            '0', '32', str(m10k), str(dsp))) + ' ;\n'


class FitterEntityTests(unittest.TestCase):
    def test_reads_last_table_without_collecting_the_report(self):
        header = '; Fitter Resource Utilization by Entity ;\nheader 1\nheader 2\nheader 3\n'
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'mirlo.fit.rpt'
            path.write_text('ignored\n' + header + '; earlier invalid row ;\n\n' + header
                            + row('top', '41.5 (12.5)', '21 (7)', 8, 1)
                            + row('tiny', '2', '0') + row('dsp leaf', '2', '6', dsp=2)
                            + '\n' + row('outside table', '100', '0'))
            output = io.StringIO()
            read_sizes = []
            real_open = builtins.open

            class ObserveReads:
                def __init__(self, file):
                    self.file = file

                def __iter__(self):
                    return iter(self.file)

                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    self.file.close()

                def read(self, size=-1):
                    read_sizes.append(size)
                    return self.file.read(size)

            def opened(file, *args, **kwargs):
                stream = real_open(file, *args, **kwargs)
                return ObserveReads(stream) if file == str(path) else stream

            with patch.object(sys, 'argv', [str(SCRIPT), str(path)]), \
                 patch.object(builtins, 'open', opened), redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue(),
                         'top                                            ALM     41.5 (   12.5)  reg     21 (     7)  M10K   8 DSP  1\n'
                         'dsp leaf                                       ALM      2.0 (    0.0)  reg      6 (     0)  M10K   0 DSP  2\n')
        self.assertNotIn(-1, read_sizes, 'the summary must not read the entire fit report into memory')


if __name__ == '__main__':
    unittest.main()
