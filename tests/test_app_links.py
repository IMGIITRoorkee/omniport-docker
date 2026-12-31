"""
Tests for the file that lets Android open notice links in the app
"""

import json
import pathlib
import unittest

CONF = pathlib.Path(__file__).resolve().parent.parent / 'nginx' / 'conf.d'


class AppLinksTestCase(unittest.TestCase):

    def test_the_noticeboard_app_may_open_links(self):
        statements = json.loads(
            (CONF / 'includes' / 'assetlinks.json').read_text()
        )
        targets = [
            statement['target'] for statement in statements
            if 'delegate_permission/common.handle_all_urls'
            in statement['relation']
        ]

        self.assertEqual(
            [target['package_name'] for target in targets],
            ['com.img.noticeboard'],
        )
        for fingerprint in targets[0]['sha256_cert_fingerprints']:
            self.assertRegex(fingerprint, r'^([0-9A-F]{2}:){31}[0-9A-F]{2}$')

    def test_the_site_serves_the_file(self):
        main = (CONF / 'stencils' / 'main.conf').read_text()

        self.assertIn('include conf.d/includes/app_links.conf;', main)


if __name__ == '__main__':
    unittest.main()
