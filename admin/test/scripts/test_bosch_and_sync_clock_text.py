"""The clock readings of the GM Bosch, Ford SYNC 4 power log and Bluetooth call artifacts are text.

The sources give no time zone. A column typed as a datetime is stored as a UTC time.
"""
import importlib
import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

COLUMNS = {
    ('ford_sync4_power_logs', 'ford_sync4_reset_history'):
        ('Reset End Time', 'Previous Shutdown Time'),
    ('ford_sync4_power_logs', 'ford_sync4_stability_events'):
        ('Log Time',),
    ('ford_sync_bluetooth', 'ford_sync_bt_calls'):
        ('Call Time',),
    ('gm_bosch_hmi', 'gm_bosch_hmi_bt_devices'):
        ('Paired Time', 'Last Connected Time'),
    ('gm_bosch_hmi', 'gm_bosch_hmi_call_history'):
        ('Call Time',),
    ('gm_bosch_hmi', 'gm_bosch_hmi_media_devices'):
        ('Last Connected Time',),
    ('gm_bosch_hmi', 'gm_bosch_hmi_nav_recent_destinations'):
        ('Timestamp',),
    ('gm_bosch_hmi', 'gm_bosch_hmi_nav_address_entries'):
        ('Access Time',),
    ('gm_bosch_hmi', 'gm_bosch_hmi_voice_recordings'):
        ('Timestamp',),
}


class FakeContext:

    @staticmethod
    def get_files_found():
        return []

    @staticmethod
    def get_relative_path(value):
        return value


class ClockReadingsAreText(unittest.TestCase):

    def test_no_clock_reading_is_typed_as_a_datetime(self):
        for (module, name), columns in COLUMNS.items():
            with self.subTest(name):
                function = getattr(importlib.import_module(f'scripts.artifacts.{module}'), name)
                headers = function.__wrapped__(FakeContext())[0]
                for column in columns:
                    self.assertIn(column, headers)


if __name__ == '__main__':
    unittest.main()
