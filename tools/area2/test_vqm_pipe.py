"""Synthetic VQM report test, including net driver ordering."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('vqm_pipe.py')


class PipelineReportTests(unittest.TestCase):
    def test_driver_index_only_retains_register_inputs(self):
        netlist = r'''cyclonev_lcell_comb gate1 (.combout(winner));
cyclonev_ram_block ram2 (.portadataout( winner ));
cyclonev_lcell_comb unused (.combout(unused_net));
cyclonev_lcell_comb late (.combout(lut_net));
dffeas \top:core|unit:a|stage1[0]_I (.d(winner), .q(unused_q));
dffeas \top:core|unit:a|stage2[3]_I (.d( winner ), .q(another_unused_q));
dffeas \top:core|unit:b|skip4 (.d(lut_net), .q(unused_q2));
dffeas \top:core|unit:c|pin9 (.d(unconnected), .q(unused_q3));
dffeas ff_without_d (.q(another_unused_q2));
'''
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / 'test.vqm'
            source.write_text(netlist)
            with patch.object(sys, 'argv', [str(SCRIPT), str(source), '2']), redirect_stdout(output):
                result = runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue().splitlines(), [
            'registers 5 not fed by a LUT: 3',
            f'{2:6d} {"cyclonev_ram_block":22s} core|a',
            f'{1:6d} {"pin/other":22s} core|c',
            '---',
            f'{2:6d} {"ram_block":12s} core|a :: stage#[]',
            f'{1:6d} {"":12s} core|c :: pin#',
        ])
        self.assertEqual(set(result['drv']), {'winner', 'lut_net'},
                         'driver index should omit nets unused by register inputs')


if __name__ == '__main__':
    unittest.main()
