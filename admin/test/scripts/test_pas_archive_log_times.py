"""PAS debug logs in archives: a log time with no zone is text, not a datetime.

The log lines here are made up. They follow the forms the modules search for.
"""
import io
import os
import sys
import tarfile
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, REPO_ROOT)

from scripts.artifacts import pasDeGeoTarGz, tar_checker  # noqa: E402  pylint: disable=wrong-import-position

PAS_LINES = (
    'x: lat: 1.0, lon: 2.0, heading: 3',
    'x= Speed Limit: 30',
    'WIFI_MID Extracted BSSID = 00:00:00:00:00:00',
    'WIFI_MID SSID: made up; a, Signal: 1',
    'nv_navigation [a] [Made Up Road] currentRoad',
    '[SAL_SWITCH_DISPLAY] Received speed: 10 kmph',
    'x Received Lat 1.0 Lon 2.0 ',
    'x eBrakePedalStatus: 1',
    'GENERAL_ENGINE_COOLANT_TEMPERATURE_EVENTHandler =iTemp C: 80',
    'GENERAL_VEHICLE_INTERIOR_TEMPERATURE_EVENTHandler after scaling: 20',
    'TPM_A2_Callback =Published TIRE_PRESSURE FRONT_LEFT 200',
    'x eGearState = 3',
    'x TRUNK_LIFT_GATE_AJAR_ 1',
    'QT_HMI TransmissionStatus "1"',
    'QT_HMI OutsideAirTemperature_E_FLT "7"',
    'CAppLinkService',
    'odometer: 1000',
)
STAMPS = {
    '11/06/2022 01:30:15.250': '2022-11-06 01:30:15.250',
    '1/6/2022 1:30:15': '2022-01-06 01:30:15',
}
# The two artifacts with no time column.
UNTIMED = {'pasDeGeoTarGzVehicle', 'chryslerTarVehicle'}


class FakeContext:

    def __init__(self, files):
        self.files = files

    def get_files_found(self):
        return self.files

    @staticmethod
    def get_relative_path(value):
        return os.path.basename(str(value))


class PasArchiveLogTimes(unittest.TestCase):

    def test_every_time_is_the_text_of_the_log(self):
        content = '\n'.join(f'{stamp} {line}' for stamp in STAMPS for line in PAS_LINES)
        content = content.encode('cp437')
        with tempfile.TemporaryDirectory() as folder:
            archive = os.path.join(folder, 'H_made_up.tar.gz')
            with tarfile.open(archive, 'w:gz') as tar:
                member = tarfile.TarInfo('pas_debug.log.1')
                member.size = len(content)
                tar.addfile(member, io.BytesIO(content))
            for module in (pasDeGeoTarGz, tar_checker):
                for name in module.__artifacts_v2__:
                    if name in UNTIMED:
                        continue
                    with self.subTest(name):
                        headers, rows, _ = getattr(module, name).__wrapped__(
                            FakeContext([archive]))
                        self.assertIsInstance(headers[0], str)
                        self.assertTrue(headers[0].endswith('Timestamp'))
                        self.assertEqual([row[0] for row in rows], list(STAMPS.values()))

    def test_a_stamp_in_another_form_is_kept(self):
        for module in (pasDeGeoTarGz, tar_checker):
            self.assertEqual(module.timeorder('a/b/2022 noon x'), '2022-a-b noon')


if __name__ == '__main__':
    unittest.main()
