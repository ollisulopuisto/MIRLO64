"""Check instruction totals and decoding work for repetitive RSP logs."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import perf_kinds


class PerfLogTests(unittest.TestCase):
    def test_repeated_words_are_decoded_once_per_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'sample.perf'
            log.write_text('3 1 2 0 4a000000\n'
                           '5 2 3 0 4A000000\n'
                           '\n'
                           '2 0 0 1 09000000\n'
                           '4 0 0 1 4a000000\n'
                           '8 40801000\n'
                           '2 40801000\n'
                           '1 4a000001\n')
            with patch.object(perf_kinds, 'name', wraps=perf_kinds.name) as decode:
                totals = perf_kinds.read(log)
            self.assertEqual(totals, {
                'VMULF': [2, 8, 3, 5], 'VMULU': [1, 1, 0, 0],
                'MTC0 (starts a DMA)': [2, 10, 0, 0],
                '(while a DMA runs)': [2, 6, 0, 0],
            })
            self.assertEqual([call.args[0] for call in decode.call_args_list],
                             [0x4a000000, 0x40801000, 0x4a000001])


if __name__ == '__main__':
    unittest.main()
