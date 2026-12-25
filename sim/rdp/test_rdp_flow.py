import unittest

import rdp_flow


class SequentialTimes(list):
    indexed = 0

    def __getitem__(self, index):
        self.indexed += 1
        return super().__getitem__(index)


class RdpFlowTests(unittest.TestCase):
    def test_scaled_flow_reads_timestamps_sequentially(self):
        arrivals = SequentialTimes([0, 8, 12, 40])
        takes = SequentialTimes([4, 8, 16, 32])
        self.assertEqual(rdp_flow.run(arrivals, takes, 36, 0.5, 0.25), (21.0, 13.0))
        self.assertEqual(arrivals.indexed + takes.indexed, 0)

    def test_no_words_and_one_word_use_the_same_boundary_rules(self):
        self.assertEqual(rdp_flow.run([], [], 200, 1.0, 1.0), (0.0, 0.0))
        self.assertEqual(rdp_flow.run([22], [5], 11, 0.5, 2.0), (23.0, 11.0))


if __name__ == "__main__":
    unittest.main()
