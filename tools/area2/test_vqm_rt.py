"""Synthetic fixtures for route-through reporting (no Quartus needed)."""
import contextlib
import io
from pathlib import Path
import re
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('vqm_rt.py')


class RouteThroughTests(unittest.TestCase):
    def test_preserves_groups_without_collecting_all_cell_matches(self):
        fixture = r'''cyclonev_lcell_comb \top:core|unit:a|route12[0]~I (
    .dataa(w0), .combout(n1)
);
defparam a.lut_mask = "AAAA";

cyclonev_lcell_comb \top:core|unit:a|route42[1]_I (
    .dataa(w0), .combout(n2)
);
defparam b.lut_mask = "AAAA";

cyclonev_lcell_comb \top:core|unit:b|unused9 (
    .datab(w1), .combout(unused)
);
defparam c.lut_mask = "CCCC";

cyclonev_lcell_comb \top:core|unit:b|two_input8 (
    .dataa(w0), .datab(w1), .combout(n3)
);
defparam d.lut_mask = "8888";

dffeas ff1 (.d( n1 ), .q(q1));
dffeas ff2 (.d(n2), .q(q2));
dffeas ff3 (.d(n3), .q(q3));
'''
        output = io.StringIO()
        batch_scans = []
        original = re.findall

        def track(pattern, string, *args, **kwargs):
            if string == fixture:
                batch_scans.append(pattern)
            return original(pattern, string, *args, **kwargs)

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'route.vqm'
            path.write_text(fixture)
            with patch.object(sys, 'argv', [str(SCRIPT), str(path), '2']), \
                 patch.object(re, 'findall', track), contextlib.redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue().splitlines(), [
            'route-through (single-input, feeds a dff): 2',
            '     2 core|a',
            '--- by stem',
            '     2 core|a :: route#[]',
        ])
        self.assertEqual(batch_scans, [], 'full netlist match lists allocate unused storage')


if __name__ == '__main__':
    unittest.main()
