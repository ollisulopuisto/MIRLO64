"""Exercise Pocket bitstream packaging without a Quartus build."""
from contextlib import redirect_stdout
import builtins
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import package_bitstream


class PackageBitstreamTests(unittest.TestCase):
    def test_streamed_conversion_reports_digest_and_preserves_archive_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, output, archive = (root / name for name in ('input.rbf', 'out.rev', 'archive'))
            data = bytes(range(256)) * 4096 + b'\x96\x07\x80'
            source.write_bytes(data)
            stdout = io.StringIO()

            def guarded_open(path, mode):
                if Path(path) == source and mode == 'rb':
                    class Reader:
                        def __enter__(self):
                            self.stream = builtins.open(path, mode)
                            return self

                        def __exit__(self, *exc):
                            self.stream.close()

                        def read(self, size=-1):
                            self_test.assertGreater(size, 0, 'whole-file bitstream read')
                            return self.stream.read(size)

                    return Reader()
                return builtins.open(path, mode)

            self_test = self
            with patch.object(sys, 'argv', ['package_bitstream.py', str(source), str(output),
                                            str(archive), 'test']), \
                 patch.object(package_bitstream, 'open', guarded_open, create=True), redirect_stdout(stdout):
                package_bitstream.main()
            table = bytes(sum(((n >> bit) & 1) << (7 - bit) for bit in range(8)) for n in range(256))
            expected = data.translate(table)
            self.assertEqual(output.read_bytes(), expected)
            self.assertEqual((archive / 'mirlo-test.rev').read_bytes(), expected)
            digest = hashlib.md5(expected).hexdigest()[:8]
            self.assertIn(f'{len(data)} bytes, md5(reversed)={digest}', stdout.getvalue())

    def test_same_path_can_still_be_converted_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'in-place.rbf'
            path.write_bytes(b'\x96\x07\x80')
            with patch.object(sys, 'argv', ['package_bitstream.py', str(path), str(path)]), \
                 redirect_stdout(io.StringIO()):
                package_bitstream.main()
            self.assertEqual(path.read_bytes(), b'\x69\xe0\x01')


if __name__ == '__main__':
    unittest.main()
