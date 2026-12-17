"""Synthetic fixtures for the VQM text report (no Quartus needed)."""
import contextlib
import io
from pathlib import Path
import re
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('vqm_stats.py')


class VqmStatsTests(unittest.TestCase):
    def test_only_reported_register_names_are_normalized(self):
        fixture = '\n'.join((
            r'dffeas \top:core|unit:a|data12[1]~1_I (',
            r'dffeas \top:core|unit:a|data37[9]~2~I (',
            r'dffeas \top:core|unit:b|misc4[10] (',
            r'cyclonev_lcell_comb \top:core|unit:a|combinational_probe123[4]~0 (',
            r'cyclonev_lcell_comb \top:core|unit:a|combinational_probe456[3]~1 (',
            r'cyclonev_lcell_comb local123 (',
            r'cyclonev_ram_block \top:core|ram_probe789 (',
            r'cyclonev_mac \top:core|mac_probe789 (',
            r'cyclonev_mlab_cell \top:core|mlab_probe789 (',
        )) + '\n'
        output = io.StringIO()
        irrelevant_normalizations = []
        old_sub = re.sub

        def track(pattern, replacement, name, *args, **kwargs):
            if any(marker in name for marker in ('combinational_probe', 'ram_probe', 'mac_probe', 'mlab_probe')):
                irrelevant_normalizations.append(name)
            return old_sub(pattern, replacement, name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'fixture.vqm'
            path.write_text(fixture)
            with patch.object(sys, 'argv', [str(SCRIPT), str(path), '2']), \
                 patch.object(re, 'sub', track), contextlib.redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue().splitlines(), [
            '== registers by (hier, stem)',
            '     2 core|a :: data#[]',
            '     1 core|b :: misc#[]',
            '== lcell_comb by hier',
            '     2 core|a',
            '     1 ',
        ])
        self.assertEqual(irrelevant_normalizations, [], 'names absent from the report should not be normalized')


if __name__ == '__main__':
    unittest.main()
