"""Synthetic SD-card ZIP fixtures; no FPGA tools or game files needed."""
from contextlib import redirect_stdout
import builtins
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import make_release as release


class BoundedReader:
    def __init__(self, file):
        self.file = file

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.file.close()

    def fileno(self):
        return self.file.fileno()

    def read(self, size=-1):
        if not 0 < size <= 1024 * 1024:
            raise AssertionError('release bitstream read must be bounded')
        return self.file.read(size)


class ReleaseTests(unittest.TestCase):
    def test_bitstream_reads_are_bounded_and_zip_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            package = root / 'pkg' / 'pocket'
            core = package / release.CORE
            core.mkdir(parents=True)
            metadata = {'core': {'metadata': {'version': 'old', 'date_release': 'old'}}}
            (core / 'core.json').write_text(json.dumps(metadata))
            (root / 'LICENSE').write_bytes(b'License\n')
            (root / 'NOTICE').write_bytes(b'Notice\n')
            rev = root / 'input.rev'
            data = (bytes(range(256)) * 8448) + b'partial chunk'
            rev.write_bytes(data)
            runtime = root / 'n64rt.sys'
            runtime.write_bytes(b'')
            out = root / 'output.zip'

            def bounded_open(path, mode):
                file = builtins.open(path, mode)
                return BoundedReader(file) if Path(path) == rev else file

            with patch.object(release, 'ROOT', str(root)), patch.object(release, 'PKG', str(package)), \
                 patch.object(release, 'open', bounded_open, create=True), \
                 patch.object(sys, 'argv', ['make_release.py', str(rev), str(runtime), str(out), 'nightly', '2026-01-02']), \
                 redirect_stdout(io.StringIO()):
                release.main()

            metadata['core']['metadata'].update(version='nightly', date_release='2026-01-02')
            expected = {
                'Assets/n64/common/n64rt.sys': b'',
                f'{release.CORE}/LICENSE.txt': b'License\n',
                f'{release.CORE}/NOTICE.txt': b'Notice\n',
                f'{release.CORE}/core.json': (json.dumps(metadata, indent=2) + '\n').encode(),
                f'{release.CORE}/mirlo.rev': data,
            }
            reference = io.BytesIO()
            with zipfile.ZipFile(reference, 'w') as z:
                for name in ('Assets/', 'Assets/n64/', 'Assets/n64/common/', 'Cores/', f'{release.CORE}/'):
                    info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                    info.external_attr = (0o40755 << 16) | 0x10
                    z.writestr(info, b'')
                for name, member in sorted(expected.items()):
                    info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                    info.external_attr = 0o644 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, member)
            self.assertEqual(out.read_bytes(), reference.getvalue())


if __name__ == '__main__':
    unittest.main()
