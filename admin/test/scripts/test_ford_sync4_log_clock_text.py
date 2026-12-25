"""The clock readings of the Ford SYNC 4 logs and upload errors are text, not UTC times.

The log marks its times with a Z, but the clock of the tested unit did not run on UTC. A
column typed as a datetime is stored as a UTC time. All values here are made up.
"""
import importlib
import os
import sqlite3
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

PLATFORM = importlib.import_module('scripts.artifacts.ford_sync4_platform_log')
POSITIONING = importlib.import_module('scripts.artifacts.ford_positioning_logs')
DIAGNOSTICS = importlib.import_module('scripts.artifacts.ford_diagnostics')

NAV_LINE = ('<134>1 2020-03-05T01:02:03.456789Z sync.vn app 1 comp [meta sequenceId="1"]'
            '[fdp@1 tid="7"] hmi.analytics: ---[ search ]---( started )---\n')


class FakeContext:

    def __init__(self, files=()):
        self.files = list(files)

    def get_files_found(self):
        return self.files

    @staticmethod
    def get_relative_path(value):
        return value


class LogClocksAreText(unittest.TestCase):

    def test_no_platform_log_column_is_typed_as_a_datetime(self):
        names = list(PLATFORM.__artifacts_v2__)
        self.assertEqual(12, len(names))
        for name in names:
            with self.subTest(name):
                headers = getattr(PLATFORM, name).__wrapped__(FakeContext())[0]
                self.assertTrue(all(isinstance(header, str) for header in headers))
                self.assertIn(headers[0], ('Log Time', 'First Log Time', 'Timestamp'))

    def test_navigation_event_keeps_its_digits_without_the_z(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'fdplog.vn.txt')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(NAV_LINE)
            headers, rows, _ = POSITIONING.ford_nav_search_events.__wrapped__(
                FakeContext([path]))
        self.assertEqual('Timestamp', headers[0])
        self.assertEqual(['2020-03-05 01:02:03.456789'], [row[0] for row in rows])

    def test_upload_error_number_becomes_text_beside_the_number(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'diagnostics_slave.sqlite')
            db = sqlite3.connect(path)
            db.execute('CREATE TABLE upload_errors (timestamp, start_time, boot_count, '
                       'error_code, error_text, duration_sec, transmitter_id, wakelock, '
                       'event_id)')
            db.executemany('INSERT INTO upload_errors (timestamp) VALUES (?)',
                           [(None,), (1583370123,)])
            db.commit()
            db.close()
            headers, rows, _ = DIAGNOSTICS.ford_diag_upload_errors.__wrapped__(
                FakeContext([path]))
        self.assertEqual(('Timestamp', 'Timestamp (as stored)'), headers[:2])
        self.assertEqual([('', None), ('2020-03-05 01:02:03', 1583370123)],
                         [row[:2] for row in rows])


if __name__ == '__main__':
    unittest.main()
