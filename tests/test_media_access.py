"""
Tests for which media files are served without a login
"""

import pathlib
import re
import unittest

ASSETS = (
    pathlib.Path(__file__).resolve().parent.parent
    / 'nginx' / 'conf.d' / 'includes' / 'assets.conf'
)


class MediaAccessTestCase(unittest.TestCase):

    def test_only_public_files_are_open(self):
        locations = dict(re.findall(
            r'^location (/(?:media|personal)\S*) \{(.*?)^\}',
            ASSETS.read_text(), re.MULTILINE | re.DOTALL,
        ))
        needs_login = {
            path: 'auth_request /_media_auth;' in block
            for path, block in locations.items()
        }

        self.assertEqual(needs_login, {
            '/media': True,
            '/media/noticeboard/': False,
            '/media/maintainer_site/': False,
            '/media/kernel/display_pictures/': False,
            '/personal': True,
        })


if __name__ == '__main__':
    unittest.main()
