"""Check output totals and the amount of work in the verbose RDP report."""
import collections
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('rdp_stats.py')


def report(text):
    output = io.StringIO()
    with patch('sys.stdin', io.StringIO(text)), redirect_stdout(output):
        runpy.run_path(str(SCRIPT), run_name='__main__')
    return output.getvalue()


def counters(text):
    return {label: int(count) for count, label in (line.split(maxsplit=1) for line in text.splitlines())}


class CountingCounter(collections.Counter):
    updates = []
    max_states = 0

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        if isinstance(key, str):
            self.updates.append(key)
        else:
            CountingCounter.max_states = max(self.max_states, len(self))


class RdpStatsTests(unittest.TestCase):
    def setUp(self):
        CountingCounter.updates.clear()
        CountingCounter.max_states = 0

    def test_repeated_draws_do_not_rebuild_report_counters(self):
        with patch('collections.Counter', CountingCounter):
            output = report('  08: 08000000 00000000 00000000 00000000\n' * 400)
        self.assertEqual(counters(output), {
            'FORCE_BL 0': 400, 'blender 0000 zmode 0': 400,
            'combine 000000 00000000 (1cycle)': 400,
            'tri ': 400, 'tri in 1cycle': 400,
        })
        self.assertEqual(CountingCounter.updates.count('tri in 1cycle'), 1)

    def test_draw_uses_state_and_selected_tile_at_ingest(self):
        output = report('''Header from rdp_task
  0e: 0e020000 00000000
  3d: 3d100000 00001000
  33: 33000000 00000000
  2f: 2f109000 00004010
  35: 35500000 02000000
  0e: 0e020000 00000000
  24: 24000000 02000000
  35: 35780000 02000000
  0e: 0e020000 00000000
  24: 24000000 02000000
  3c: 3c200000 00000000
  36: 36000000 00000000
  2f: 2f300000 00000000
  36: 36000000 00000000
''')
        stats = counters(output)
        for key, n in {
            'load BLOCK of a RGBA16 image': 1, 'tri in 1cycle': 1, 'tri in 2cycle': 2,
            'texrect in 2cycle': 2, 'fillrect in 2cycle': 1, 'fillrect in fill': 1,
            'texture CI16 through the TLUT': 2, 'texture IA32 through the TLUT': 2,
            '2cycle, TEXEL1 used': 1, '2cycle, TEXEL1 not used': 4,
            'blender 0000 FORCE_BL zmode 0 Z_CMP': 5,
        }.items():
            self.assertEqual(stats[key], n, key)

    def test_counts_cross_the_batch_boundary(self):
        text = ''.join(f'  3c: 3c000000 {i:08x}\n  36: 36000000 00000000\n' for i in range(4100))
        text += '  3c: 3c000000 00000000\n  36: 36000000 00000000\n'
        with patch('collections.Counter', CountingCounter):
            output = report(text)
        stats = counters(output)
        self.assertEqual(stats['fillrect in 1cycle'], 4101)
        self.assertEqual(stats['combine 000000 00000000 (1cycle)'], 2)
        self.assertEqual(stats['combine 000000 00001003 (1cycle)'], 1)
        self.assertLessEqual(CountingCounter.max_states, 4096)


if __name__ == '__main__':
    unittest.main()
