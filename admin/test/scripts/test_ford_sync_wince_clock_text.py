"""The clock readings of the Ford SYNC WinCE artifacts are text.

The readings carry no time zone. A column typed as a datetime is stored as a UTC time.
"""
import importlib
import os
import struct
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

COLUMNS = {
    ('ford_sync_wince', 'ford_sync_wince_call_history'):
        ('Call Time',),
    ('ford_sync_wince', 'ford_sync_wince_text_messages'):
        ('Message Time',),
    ('ford_sync_wince', 'ford_sync_wince_log_phone_connections'):
        ('Last Log Save Clock Above',),
    ('ford_sync_wince', 'ford_sync_wince_log_gps_positions'):
        ('Last Log Save Clock Above',),
    ('ford_sync_wince', 'ford_sync_wince_log_odometer'):
        ('Last Log Save Clock Above',),
    ('ford_sync_wince', 'ford_sync_wince_log_clock_readings'):
        ('Log Save Clock',),
    ('ford_sync_wince_events', 'ford_sync_wince_log_events'):
        ('Derived Clock',
         'Derived Clock From Clock Line Before',
         'Derived Clock From Clock Line After',
         'Nearest Clock Line'),
    ('ford_sync_wince_events', 'ford_sync_wince_log_phone_lines'):
        ('Derived Clock',
         'Derived Clock From Clock Line Before',
         'Derived Clock From Clock Line After',
         'Nearest Clock Line'),
    ('ford_sync_wince_events', 'ford_sync_wince_log_paired_device_lines'):
        ('Earliest Derived Clock', 'Latest Derived Clock'),
    ('ford_sync_wince_events', 'ford_sync_wince_log_device_activity_lines'):
        ('Derived Clock',
         'Derived Clock From Clock Line Before',
         'Derived Clock From Clock Line After',
         'Nearest Clock Line'),
    ('ford_sync_wince_events', 'ford_sync_wince_log_power_lines'):
        ('Derived Clock',
         'Derived Clock From Clock Line Before',
         'Derived Clock From Clock Line After',
         'Nearest Clock Line'),
    ('ford_sync_wince_events', 'ford_sync_wince_log_clock_lines'):
        ('Clock On Line',),
    ('ford_sync_wince_events', 'ford_sync_wince_flash_call_history'):
        ('Call Time',),
    ('ford_sync_wince_events', 'ford_sync_wince_partition_call_history'):
        ('Call Time',),
    ('ford_sync_wince_gen2', 'ford_sync_wince_gen2_text_messages'):
        ('Message Time',),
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

    def test_message_time_keeps_its_milliseconds(self):
        module = importlib.import_module('scripts.artifacts.ford_sync_wince')
        for millis, expected in ((0, '2020-01-02 03:04:05'), (7, '2020-01-02 03:04:05.007')):
            raw = struct.pack('<8H', 2020, 1, 4, 2, 3, 4, 5, millis)
            self.assertEqual(module._system_time(raw), expected)  # pylint: disable=protected-access


if __name__ == '__main__':
    unittest.main()
