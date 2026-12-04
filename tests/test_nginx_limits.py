"""
Tests for the connection and rate limits of the NGINX image
"""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent

# rebuild, domains, timeouts, upload size and HTTPS, as the build script asks
ANSWERS = 'y\nomniport.intranet\nomniport.internet\n\n\n\nn\n'


@unittest.skipUnless(
    subprocess.run(['sed', '--version'], capture_output=True).returncode == 0,
    'the build script needs GNU sed',
)
class NginxBuildScriptTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls.directory.name)
        shutil.copytree(ROOT / 'nginx', root / 'nginx')
        docker = root / 'docker'
        docker.write_text('#!/bin/sh\n')
        docker.chmod(0o755)
        subprocess.run(
            ['bash', str(ROOT / 'scripts' / 'build' / 'nginx.sh')],
            cwd=root,
            env={**os.environ, 'PATH': f'{root}:{os.environ["PATH"]}'},
            input=ANSWERS,
            text=True,
            check=True,
            capture_output=True,
        )
        cls.conf = root / 'nginx' / 'conf.d'

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def assert_limits(self, number, rate, burst):
        main = next(self.conf.glob(f'{number}-*.conf')).read_text()
        application = (
            self.conf / 'includes' / f'{number}-application.conf'
        ).read_text()

        self.assertIn(f'rate={rate}r/s;', main)

        # Every throttled location, however many there are, uses this burst
        limits = [
            line.strip() for line in application.splitlines()
            if line.strip().startswith('limit_req ')
        ]
        self.assertGreaterEqual(len(limits), 2)
        for limit in limits:
            self.assertTrue(
                limit.endswith(f' burst={burst} nodelay;'),
                limit,
            )

    def test_intranet_limits(self):
        self.assert_limits('01', rate=50, burst=100)

    def test_internet_limits_are_unchanged(self):
        self.assert_limits('02', rate=16, burst=24)


if __name__ == '__main__':
    unittest.main()
