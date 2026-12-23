#!/usr/bin/env python3
"""Every entry of the Pocket's menu must reach a register: core_top passes its bus word to the SoC, or keeps it (Screen Size)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCREEN_SIZE = 22        # core_top's own word


class InteractRoutingTest(unittest.TestCase):
    def test_every_menu_word_is_written_somewhere(self):
        top = (ROOT / 'target/pocket/core_top.sv').read_text()
        gate = re.search(r'\.apf_interact_wr\(interact_wr && \((.*?)\)\),', top).group(1)
        passes = re.sub(r"\d+'d", '', gate).replace('||', ' or ').replace('&&', ' and ')
        menu = json.loads((ROOT / 'pkg/pocket/Cores/tortuga.Mirlo64/interact.json').read_text())
        for entry in menu['interact']['variables']:
            word = (int(entry['address'], 0) - 0x10000100) // 4
            with self.subTest(entry=entry['name'], word=word):
                to_soc = eval(passes, {'__builtins__': {}}, {'interact_addr': word})
                self.assertEqual(to_soc, word != SCREEN_SIZE)

    def test_no_menu_entry_for_hardware_left_out(self):
        self.assertIn('"MIRLO_NO_ANALOGIZER=1"', (ROOT / 'projects/mirlo.qsf').read_text())
        for menu in ('pkg/pocket/Cores/tortuga.Mirlo64/interact.json', 'tools/gen_interact.py'):
            self.assertNotIn('Analogizer', (ROOT / menu).read_text())


if __name__ == '__main__':
    unittest.main()
