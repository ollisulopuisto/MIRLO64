#!/usr/bin/env python3
"""sync_upstream.sh on throw-away repositories: what happens to main and patched-v0.1 when upstream moves."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('sync_upstream.sh').resolve()


class SyncUpstreamTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.up, self.fork, self.work = (self.root / n for n in ('up', 'fork.git', 'work'))
        self.git(self.root, 'init', '-q', '-b', 'main', str(self.up))
        self.commit(self.up, 'rtl/core.v', 'one\n')
        self.git(self.root, 'clone', '-q', '--bare', str(self.up), str(self.fork))
        self.git(self.root, 'clone', '-q', str(self.fork), str(self.work))
        self.git(self.work, 'remote', 'add', 'upstream', str(self.up))
        self.git(self.work, 'checkout', '-q', '-b', 'patched-v0.1')
        self.commit(self.work, 'tools/fork.txt', 'fork\n')
        self.git(self.work, 'push', '-q', 'origin', 'patched-v0.1')

    def git(self, cwd, *args):
        env = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.com',
               'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com'}
        return subprocess.run(['git', *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, repo, name, text):
        path = repo / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
        self.git(repo, 'add', name)
        self.git(repo, 'commit', '-q', '-m', name)

    def fork_main_gets_work_of_its_own(self):
        self.git(self.work, 'checkout', '-q', 'main')
        self.commit(self.work, 'lang/own.c', 'own\n')
        self.git(self.work, 'push', '-q', 'origin', 'main')
        self.git(self.work, 'checkout', '-q', 'patched-v0.1')

    def sync(self):
        env = {**os.environ, 'PUSH': '1', 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.com',
               'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com'}
        env.pop('GITHUB_OUTPUT', None)
        return subprocess.run(['bash', str(SCRIPT)], cwd=self.work, env=env, capture_output=True, text=True)

    def has(self, branch, name):
        return subprocess.run(['git', 'cat-file', '-e', '%s:%s' % (branch, name)], cwd=self.fork,
                              capture_output=True).returncode == 0

    def test_a_main_with_own_commits_still_gets_upstream(self):
        self.fork_main_gets_work_of_its_own()
        self.commit(self.up, 'rtl/new.v', 'new\n')
        r = self.sync()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for branch in ('main', 'patched-v0.1'):
            self.assertTrue(self.has(branch, 'rtl/new.v'), branch)
            self.assertTrue(self.has(branch, 'lang/own.c'), branch)
        self.assertTrue(self.has('patched-v0.1', 'tools/fork.txt'))
        self.assertIn('FIT NEEDED', r.stdout)

    def test_nothing_to_do_is_a_success(self):
        self.fork_main_gets_work_of_its_own()
        self.assertEqual(self.sync().returncode, 0)
        before = self.git(self.fork, 'rev-parse', 'main', 'patched-v0.1')
        r = self.sync()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(before, self.git(self.fork, 'rev-parse', 'main', 'patched-v0.1'))

    def test_a_plain_main_is_fast_forwarded(self):
        self.commit(self.up, 'rtl/new.v', 'new\n')
        self.assertEqual(self.sync().returncode, 0)
        self.assertEqual(self.git(self.fork, 'rev-parse', 'main'), self.git(self.up, 'rev-parse', 'main'))

    def test_a_conflict_fails_and_names_the_file(self):
        self.git(self.work, 'checkout', '-q', 'main')
        self.commit(self.work, 'rtl/core.v', 'fork\n')
        self.git(self.work, 'push', '-q', 'origin', 'main')
        self.git(self.work, 'checkout', '-q', 'patched-v0.1')
        self.commit(self.up, 'rtl/core.v', 'two\n')
        before = self.git(self.fork, 'rev-parse', 'main', 'patched-v0.1')
        r = self.sync()
        self.assertEqual(r.returncode, 1)
        self.assertIn('rtl/core.v', r.stdout)
        self.assertEqual(before, self.git(self.fork, 'rev-parse', 'main', 'patched-v0.1'))

    def test_a_refused_push_fails(self):
        hook = self.fork / 'hooks/pre-receive'
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        self.commit(self.up, 'rtl/new.v', 'new\n')
        self.assertNotEqual(self.sync().returncode, 0)


if __name__ == '__main__':
    unittest.main()
