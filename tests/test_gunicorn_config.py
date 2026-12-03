"""
Tests for django/gunicorn_config.py
"""

import os
import pathlib
import runpy
import unittest
from unittest import mock

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMPOSE = ROOT / 'docker-compose.yml'
CONFIG = ROOT / 'django' / 'gunicorn_config.py'

SPARE_CONNECTIONS = 20  # for Daphne, Celery and an operator's psql


def compose_services():
    return yaml.safe_load(COMPOSE.read_text())['services']


def max_connections():
    options = compose_services()['database'].get('command', [])
    return next(
        (
            int(option.split('=', 1)[1])
            for option in options
            if option.startswith('max_connections=')
        ),
        100,  # PostgreSQL's default
    )


def site_ids():
    services = compose_services()
    return [
        variable.split('=', 1)[1]
        for service in services.values()
        for variable in service.get('environment', [])
        if str(variable).startswith('SITE_ID=')
    ]


def load_config(site_id, cpus):
    with mock.patch.dict(os.environ, {'SITE_ID': site_id}, clear=True):
        with mock.patch('multiprocessing.cpu_count', return_value=cpus):
            config = runpy.run_path(str(CONFIG))
            config['environ'] = dict(os.environ)
    return config


class GunicornConfigTestCase(unittest.TestCase):

    def test_workers_leave_database_connections_spare_on_large_hosts(self):
        total = sum(
            load_config(site_id, cpus=72).get('workers', 1)
            for site_id in site_ids()
        )

        self.assertTrue(site_ids())
        self.assertLessEqual(total, max_connections() - SPARE_CONNECTIONS)

    def test_small_hosts_scale_workers_with_cpu_count(self):
        for site_id in site_ids():
            self.assertEqual(load_config(site_id, cpus=2).get('workers'), 5)

    def test_intranet_gets_more_workers_than_internet(self):
        self.assertEqual(load_config('1', cpus=72).get('workers'), 128)
        self.assertEqual(load_config('2', cpus=72).get('workers'), 16)

    def test_each_worker_runs_a_single_blas_thread(self):
        environ = load_config('1', cpus=72)['environ']

        self.assertEqual(environ.get('OPENBLAS_NUM_THREADS'), '1')

    def test_source_reloading_is_off(self):
        self.assertFalse(load_config('1', cpus=72).get('reload', False))


if __name__ == '__main__':
    unittest.main()
