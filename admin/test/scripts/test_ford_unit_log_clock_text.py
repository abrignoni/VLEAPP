"""The SmartDeviceLink stamp and the diagnostics uploaded string are text, with no zone.

Neither value names a time zone. All values here are made up.
"""
import importlib
import os
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

DEVICES = importlib.import_module('scripts.artifacts.ford_btdevices_history')
DIAGNOSTICS = importlib.import_module('scripts.artifacts.ford_diagnostics')

LOG = ('INFO  [05 Mar 2020 01:02:03,456][x] Device appeared: Device name: Phone\n'
       'Device serial: S1\nDevice uuid: U1\nDevice type: BLUETOOTH\n')


class FakeContext:

    def __init__(self, files):
        self.files = files

    def get_files_found(self):
        return self.files

    @staticmethod
    def get_relative_path(value):
        return value


class UnitClocksAreText(unittest.TestCase):

    def test_device_stamp_keeps_its_digits_and_fraction(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'smartdevicelink.log')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(LOG)
            headers, rows, _ = DEVICES.get_bt_device_hist.__wrapped__(FakeContext([path]))
        self.assertEqual('Time', headers[0])
        self.assertEqual(['2020-03-05 01:02:03.456'], [row[0] for row in rows])

    def test_a_stamp_that_does_not_parse_is_kept(self):
        self.assertEqual('not a time', DEVICES._ts('not a time'))  # pylint: disable=protected-access

    def test_uploaded_string_becomes_year_first_text(self):
        parse = DIAGNOSTICS._parse_ctime_string  # pylint: disable=protected-access
        self.assertEqual('2020-03-05 01:02:03', parse('Thu Mar  5 01:02:03 2020'))
        self.assertEqual('', parse(0))
        self.assertEqual('', parse('other'))


if __name__ == '__main__':
    unittest.main()
