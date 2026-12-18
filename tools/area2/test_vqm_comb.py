"""Synthetic VQM tests for the hierarchy-filtered combinational report."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import re
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name('vqm_comb.py')


class CombReportTests(unittest.TestCase):
    def test_hierarchy_filter_precedes_regex_name_normalization(self):
        fixture = r'''cyclonev_lcell_comb \top:a|wanted|signal1[2]~0_I (
cyclonev_lcell_comb \top:a|wanted|signal6[3]~1 (
cyclonev_lcell_comb \top:a|wanted|sum34 (
cyclonev_lcell_comb \top:b|unselected|unrelated100[3]_I (
cyclonev_lcell_comb \top:b|unselected|unrelated555~2_I (
cyclonev_lcell_comb \top:a|wanted|other5_I (
dffeas \top:a|wanted|rejected99 (
'''
        normalize, compile_pattern = re.sub, re.compile
        unrelated = []
        output = io.StringIO()

        def record(name):
            if 'unrelated' in name:
                unrelated.append(name)

        def observed(pattern, replacement, name, *args, **kwargs):
            record(name)
            return normalize(pattern, replacement, name, *args, **kwargs)

        class ObservedPattern:
            def __init__(self, pattern):
                self.pattern = pattern

            def sub(self, replacement, name):
                record(name)
                return self.pattern.sub(replacement, name)

        def observed_compile(pattern, *args, **kwargs):
            result = compile_pattern(pattern, *args, **kwargs)
            return ObservedPattern(result) if pattern in (r'~\d+$', r'\[\d+\]', r'\d+') else result

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'fixture.vqm'
            path.write_text(fixture)
            with patch.object(sys, 'argv', [str(SCRIPT), str(path), '|wanted|', '2']), \
                 patch.object(re, 'sub', observed), patch.object(re, 'compile', observed_compile), \
                 redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue(), '    2 signal#[]\n    1 sum#\n')
        self.assertEqual(unrelated, [], 'only names selected by the hierarchy need regex normalization')

    def test_filter_sees_name_after_the_single_trailing_suffix_is_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'fixture.vqm'
            path.write_text('cyclonev_lcell_comb alpha7_I (\ncyclonev_lcell_comb beta2_I_I (\n')
            output = io.StringIO()
            with patch.object(sys, 'argv', [str(SCRIPT), str(path), '_I']), redirect_stdout(output):
                runpy.run_path(str(SCRIPT), run_name='__main__')
        self.assertEqual(output.getvalue(), '    1 beta#_I\n')


if __name__ == '__main__':
    unittest.main()
