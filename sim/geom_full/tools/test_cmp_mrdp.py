"""Offline command and framebuffer comparison regression tests."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import runpy
import struct
import sys
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('cmp_mrdp.py')


class CompareFramesTests(unittest.TestCase):
    def compare(self, host, rtl):
        slices = []

        class Frame(bytes):
            def __getitem__(self, index):
                if isinstance(index, slice):
                    slices.append(index)
                return super().__getitem__(index)

        class FrameInput(BytesIO):
            def read(self, *args):
                return Frame(super().read(*args))

        files = {'host_x.txt': StringIO('5\n9\n'), 'rtl_x.bin': BytesIO(struct.pack('<2I', 5, 9)),
                 'hostfb_x.bin': FrameInput(host), 'rtlfb_x.bin': FrameInput(rtl)}
        text = StringIO()
        original_open = open

        def opened(path, *args, **kwargs):
            return files[path] if path in files else original_open(path, *args, **kwargs)

        with patch.object(sys, 'argv', [str(SCRIPT), 'x']), patch('builtins.open', opened), redirect_stdout(text):
            with self.assertRaises(SystemExit) as exit:
                runpy.run_path(str(SCRIPT), run_name='__main__')
        return exit.exception.code, text.getvalue(), slices

    def test_matching_frames_avoid_per_pixel_slices(self):
        raw = bytes(range(136))
        code, output, slices = self.compare(raw, raw)
        self.assertEqual((code, output), (0, 'x: host 2 words, rtl 2 words, first diff None, 0 fb pixels differ\n'))
        self.assertEqual(slices, [], 'matching frames should not make per-pixel slices')

    def test_pixel_counts_and_odd_trailing_buffer_keep_existing_semantics(self):
        for host, rtl, diff in ((b'abcdz', b'xbcdzy', 2), (b'abcdz', b'abcdx', 1),
                                (b'abcd', b'abcdefgh', 0), (b'', b'', 0), (b'abcd', b'axyd', 2)):
            with self.subTest(host=host, rtl=rtl):
                code, output, _ = self.compare(host, rtl)
                self.assertEqual(code, 1)
                self.assertIn(f'{diff} fb pixels differ', output)


if __name__ == '__main__':
    unittest.main()
