"""The clock readings of the system manager log, GM GA-130 call and Nissan 08IT call artifacts are text.

No time zone was found in the sources. A column typed as a datetime is stored as a UTC time.
"""
import importlib
import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

COLUMNS = {
    ('gm_ga130', 'gm_ga130_call_history'):
        ('Call Time',),
    ('nissan_08it', 'nissan_08it_call_logs'):
        ('Call Time',),
    ('system_manager_logs', 'system_manager_log_events'):
        ('Log Time',),
    ('system_manager_logs', 'system_manager_log_powered_sessions'):
        ('First Sample Time', 'Last Sample Time'),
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
