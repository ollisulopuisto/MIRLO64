import struct
import unittest
from unittest.mock import patch

import rom_ucode_scan as scan


class RegionsTest(unittest.TestCase):
    def test_scalar_run_is_not_decoded_again_for_vector_positions(self):
        words = [0x24021234, 0x8C220010, 0x10000003, 0x00000000] * 2048
        data = struct.pack(f">{len(words)}I", *words)
        with patch.object(scan, "classify", wraps=scan.classify) as classify:
            self.assertEqual(scan.regions(data), [])
        self.assertLessEqual(classify.call_count, len(words) + 1)

    def test_discovery_keeps_cop2_and_vector_loads_and_stores(self):
        bad = 0xFFFFFFFF
        packet = [0x4A000000, 0x4A000010, 0xC8000000, 0xC8002000,
                  0xE8000000, 0xE8002000, 0x08000001, 0x8C220010] * 16
        data = struct.pack(f">{len(packet) + 4}I", bad, *packet, bad, bad, bad) + b"\xff"
        self.assertEqual(scan.regions(data), [(4, tuple(packet))])


if __name__ == "__main__":
    unittest.main()
