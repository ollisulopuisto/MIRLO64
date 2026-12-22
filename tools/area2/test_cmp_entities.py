"""Synthetic first-table parity and bounded report reads."""
import builtins
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('cmp_entities.py')
HEADER = '; Fitter Resource Utilization by Entity ;\na\nb\nc\n'


def row(alm):
    return f'; |apf_top ; {alm} (2) ; 0 ; 0 ; 0 ; 0 ; 0 ; 21 (7) ; 0 ; 32 ; 8 ; 1 ;\n'


class CompareEntitiesTests(unittest.TestCase):
    def test_comparison_stops_after_first_entity_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f'{side}.rpt' for side in ('old', 'new')]
            for path, alm in zip(paths, (31, 41)):
                path.write_text('leading lines\n' + HEADER + row(alm) + '\n' + HEADER + row(999))
            output = io.StringIO()
            read_sizes = []
            original_open = builtins.open

            class Observer:
                def __init__(self, stream):
                    self.stream = stream

                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    self.stream.close()

                def __iter__(self):
                    return iter(self.stream)

                def read(self, size=-1):
                    read_sizes.append(size)
                    return self.stream.read(size)

            def observed_open(path, *args, **kwargs):
                stream = original_open(path, *args, **kwargs)
                return Observer(stream) if path in argv[1:] else stream

            argv = [str(SCRIPT), *map(str, paths)]
            with patch.object(sys, 'argv', argv), patch.object(builtins, 'open', observed_open), redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        header, detail = output.getvalue().splitlines()
        self.assertIn('ALMs old', header)
        self.assertEqual(detail, f'{"apf_top (whole design)":44s} {31:9.0f} {41:8.0f} {10:+6.0f} | '
                                 f'{21:8.0f} {21:6.0f} | {8:8d} {8:3d} | {1:7d} {1:3d}')
        self.assertNotIn(-1, read_sizes, 'report comparison must not read entire fit files')


if __name__ == '__main__':
    unittest.main()
