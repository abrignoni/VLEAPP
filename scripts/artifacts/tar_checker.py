__artifacts_v2__ = {
    "chryslerTarGps": {
        "name": "PAS Debug Log (Chrysler archive) - GPS Locations",
        "description": "Latitude, longitude and heading from lines carrying \"lat:\", "
                       "\"lon:\" and \"heading:\" in a pas_debug log inside a Chrysler "
                       "[H-M]_*.tar.gz archive.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Latitude/Longitude exposed for the KML map. The log is read in memory "
                 "from the tar.gz. pas_debug.log.1 is read when present; pas_debug.log is "
                 "read only when it is not. Timestamp is the log line's clock reading. No "
                 "zone or offset is read from the line, so the time is reported as text "
                 "and not as an instant. The log's date is read as month/day/year and "
                 "written as year-month-day. A single digit month, day or hour is padded "
                 "with a zero. The offset from UTC is not established.",
        "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": ['html', 'tsv', 'timeline', 'lava', 'kml'], "artifact_icon": "map-pin",
    },
    "chryslerTarSpeed": {
        "name": "PAS Debug Log (Chrysler archive) - Road Speed Limits",
        "description": "Speed limit values (no road name is reported) from a pas_debug log inside "
                       "a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established. Lines containing \"Speed limit invalid\" "
                 "are left out.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "alert-triangle",
    },
    "chryslerTarApInfo": {
        "name": "PAS Debug Log (Chrysler archive) - Access Point List",
        "description": "Wi-Fi SSID and signal lines, each shown with the BSSID and time of "
                       "the most recent \"Extracted BSSID\" line before it, from a pas_debug "
                       "log inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "BSSID Line Timestamp is the clock reading of the most recent "
                 "\"Extracted BSSID\" line before the SSID line, not of the SSID line "
                 "itself. No zone or offset is read from the line, so the time is "
                 "reported as text and not as an instant. The log's date is read as "
                 "month/day/year and written as year-month-day. A single digit month, day "
                 "or hour is padded with a zero. The offset from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "wifi",
    },
    "chryslerTarVSpeed": {
        "name": "PAS Debug Log (Chrysler archive) - Vehicle Speed",
        "description": "Vehicle speed (kmph) from a pas_debug log inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "navigation",
    },
    "chryslerTarTransm": {
        "name": "PAS Debug Log (Chrysler archive) - Transmission Status",
        "description": "Transmission status from a pas_debug log inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "settings",
    },
    "chryslerTarBrake": {
        "name": "PAS Debug Log (Chrysler archive) - Brake Status",
        "description": "eBrakePedalStatus values, shown as Brake Pedal Pressed for 1 and Brake "
                       "Pedal Released for 0 with no source recorded for that mapping, each "
                       "with the coordinates last logged before it, from a pas_debug log "
                       "inside a "
                       "Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. Other "
                 "eBrakePedalStatus values are not listed and a repeated row is listed "
                 "once. Timestamp is the log line's clock reading. No zone or offset is "
                 "read from the line, so the time is reported as text and not as an "
                 "instant. The log's date is read as month/day/year and written as "
                 "year-month-day. A single digit month, day or hour is padded with a "
                 "zero. The offset from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "octagon",
    },
    "chryslerTarEngineTemp": {
        "name": "PAS Debug Log (Chrysler archive) - Engine Temperature",
        "description": "The first two characters of the logged engine coolant temperature "
                       "value, each with the coordinates last logged before it, from a "
                       "pas_debug log "
                       "inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. Only the first two "
                 "characters of the value after \"iTemp C:\" are kept, so a three digit "
                 "or signed value is not shown in full. Timestamp is the log line's clock "
                 "reading. No zone or offset is read from the line, so the time is "
                 "reported as text and not as an instant. The log's date is read as "
                 "month/day/year and written as year-month-day. A single digit month, day "
                 "or hour is padded with a zero. The offset from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "thermometer",
    },
    "chryslerTarInteriorTemp": {
        "name": "PAS Debug Log (Chrysler archive) - Interior Temperature",
        "description": "Vehicle interior temperature value as logged (unit not established), "
                       "each with the coordinates last logged before it, from a pas_debug log "
                       "inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. The value is the "
                 "text after \"after scaling:\"; no unit is read from the line. Timestamp "
                 "is the log line's clock reading. No zone or offset is read from the "
                 "line, so the time is reported as text and not as an instant. The log's "
                 "date is read as month/day/year and written as year-month-day. A single "
                 "digit month, day or hour is padded with a zero. The offset from UTC is "
                 "not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "thermometer",
    },
    "chryslerTarTirePressure": {
        "name": "PAS Debug Log (Chrysler archive) - Tire Pressure",
        "description": "Tire pressure readings for the position tokens the parser recognises "
                       "(REAR_LEFT, REAR_REAR, FRONT_LEFT, FRONT_REAR as logged), each with "
                       "the coordinates last logged before it, from a pas_debug log "
                       "inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. The Tire Position "
                 "Token column shows the token as logged; which tire REAR_REAR or "
                 "FRONT_REAR names is not established. A line with any other position "
                 "token produces no row. Timestamp is the log line's clock reading. No "
                 "zone or offset is read from the line, so the time is reported as text "
                 "and not as an instant. The log's date is read as month/day/year and "
                 "written as year-month-day. A single digit month, day or hour is padded "
                 "with a zero. The offset from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "disc",
    },
    "chryslerTarGearState": {
        "name": "PAS Debug Log (Chrysler archive) - Gear State",
        "description": "eGearState values (shown as Park for 1, Neutral for 2, Drive for 3 and "
                       "Reverse for 4; no source for that mapping is recorded and other values "
                       "are not listed), each with the coordinates last logged before it, from a "
                       "pas_debug log inside "
                       "a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. Timestamp is the "
                 "log line's clock reading. No zone or offset is read from the line, so "
                 "the time is reported as text and not as an instant. The log's date is "
                 "read as month/day/year and written as year-month-day. A single digit "
                 "month, day or hour is padded with a zero. The offset from UTC is not "
                 "established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "sliders",
    },
    "chryslerTarOutTemp": {
        "name": "PAS Debug Log (Chrysler archive) - Outside Temperature",
        "description": "Outside air temperature from a pas_debug log inside a Chrysler "
                       "[H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "thermometer",
    },
    "chryslerTarDoor": {
        "name": "PAS Debug Log (Chrysler archive) - Door Status",
        "description": "Driver door and trunk lift gate ajar status (0 shown as Closed, 1 "
                       "as Open; no source for that mapping is recorded, and other doors "
                       "are not reported), each with the coordinates last logged before it, "
                       "from a pas_debug log "
                       "inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Last Logged Latitude and Last Logged Longitude are the last coordinates "
                 "the parser read before the event line, from either a 'Received Lat' "
                 "line or a 'lat: ... lon: ... heading:' line. They are blank when no "
                 "'Received Lat' line came before the event, or when the event's "
                 "timestamp, less its last three characters, differs from that of the "
                 "last one. They stay blank until the next coordinate line. The pairing "
                 "is by line order and is not a link the log records. A row is produced "
                 "only for _AJAR_ lines naming TRUNK_LIFT_GATE or containing DRIVE. "
                 "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "log-out",
    },
    "chryslerTarOdometer": {
        "name": "PAS Debug Log (Chrysler archive) - Odometer",
        "description": "Odometer values (each shown with the time of the most recent "
                       "CAppLinkService line before it, not the time of the odometer line itself) "
                       "from a pas_debug log inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "CAppLinkService Line Timestamp is the clock reading of the most recent "
                 "CAppLinkService line before the odometer line, not of the odometer line "
                 "itself, and is blank when there is none. No zone or offset is read from "
                 "the line, so the time is reported as text and not as an instant. The "
                 "log's date is read as month/day/year and written as year-month-day. A "
                 "single digit month, day or hour is padded with a zero. The offset from "
                 "UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "activity",
    },
    "chryslerTarCurRoad": {
        "name": "PAS Debug Log (Chrysler archive) - Current Road",
        "description": "Current road from a pas_debug log inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Timestamp is the log line's clock reading. No zone or offset is read "
                 "from the line, so the time is reported as text and not as an instant. "
                 "The log's date is read as month/day/year and written as year-month-day. "
                 "A single digit month, day or hour is padded with a zero. The offset "
                 "from UTC is not established.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": "standard", "artifact_icon": "map",
    },
    "chryslerTarVehicle": {
        "name": "PAS Debug Log (Chrysler archive) - Vehicle Info",
        "description": "Vehicle identity (make/model/year/VIN/platform) from a pas_debug log "
                       "inside a Chrysler [H-M]_*.tar.gz.",
        "author": "@JaysonU25", "version": "0.2", "creation_date": "2024-11-20",
        "last_update_date": "2026-06-29", "requirements": "none", "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Make, model, model year, VIN and "
                 "platform version values, also written "
                 "to the device information log. Make, "
                 "model and year show the last value "
                 "seen; Platform Version is the Version "
                 "Number from a USBUPDT_MID line.", "paths": ('*/[H-M]_*.tar.gz',),
        "output_types": ['html', 'tsv', 'lava'], "artifact_icon": "truck",
    },
}

import os
import tarfile

from scripts.ilapfuncs import artifact_processor, logdevinfo

_GEAR = {'1': 'Gear is in Park', '2': 'Gear is in Neutral', '3': 'Gear is in Drive',
         '4': 'Gear is in Reverse'}
# Position tokens matched in the line, shown as logged. No source establishes
# which tire REAR_REAR or FRONT_REAR names.
_TIRE = ('REAR_LEFT', 'REAR_REAR', 'FRONT_LEFT', 'FRONT_REAR')


def timeorder(line):
    month, day, yeartime = line.split('/', 3)[0], line.split('/', 3)[1], line.split('/', 3)[2]
    year, time = yeartime.split(' ')[0], yeartime.split(' ')[1]
    try:
        # Single digits are padded, so that the text sorts by time.
        hour, minute, second = time.split(':', 2)
        return f'{year}-{int(month):02d}-{int(day):02d} {int(hour):02d}:{minute}:{second}'
    except ValueError:
        return f'{year}-{month}-{day} {time}'


def _ts(value):
    """The log line's own clock reading as text.

    No zone is read from the line. Typed as a datetime, the reading would be shown and stored as UTC.
    """
    return (value or '').strip()


def _read_log(file_found):
    with tarfile.open(file_found, 'r') as tar:
        member = None
        for name in ('pas_debug.log.1', 'pas_debug.log'):
            try:
                member = tar.extractfile(name)
            except KeyError:
                member = None
            if member:
                break
        return member.read().decode('cp437', errors='backslashreplace') if member else ''


def _parse(context):
    sect = {k: [] for k in ('dev', 'speed', 'apinfo', 'vspeed', 'transm', 'outtemp', 'odometer',
                            'curroad', 'brake', 'engine', 'interior', 'tp', 'gear', 'door')}
    make, model, yearc, vins, platforms = '', '', '', [], []
    source_path = ''
    for file_found in context.get_files_found():
        file_found = str(file_found)
        if not file_found.endswith('.tar.gz') or os.stat(file_found).st_size == 0:
            continue
        source_path = file_found
        basename = os.path.basename(file_found)
        try:
            content = _read_log(file_found)
        except (KeyError, tarfile.TarError):
            continue
        bssid, ts_apinfo, ts_link = '', '', ''
        timestamp_loc, latitude, longitude = '', '', ''
        for line in content.splitlines():
            try:
                if ': lat: ' in line and 'lon:' in line and 'heading: ' in line:
                    segs = line.split(': lat: ')
                    if len(segs) > 1:
                        parts = segs[1].split(',')
                        latitude = parts[0].strip()
                        longitude = parts[1].split('lon:')[1].strip()
                        heading = parts[2].split('heading: ')[1].strip()
                        sect['dev'].append((_ts(timeorder(line)), latitude, longitude, heading,
                                            basename))
                if '= Speed Limit:' in line and 'Speed limit invalid' not in line:
                    sect['speed'].append((_ts(timeorder(line)), line.split('=')[1].strip(),
                                          basename))
                if 'WIFI_MID' in line:
                    if 'Extracted BSSID' in line:
                        bssid = line.split('=')[-1].strip()
                        ts_apinfo = _ts(timeorder(line))
                    if 'SSID:' in line:
                        ssid = line.split(';')[0].split(':')[-1].strip()
                        signal = line.split(';')[-1].split(',')[-1].split(':')[-1].strip()
                        sect['apinfo'].append((ts_apinfo, bssid, ssid, signal, basename))
                if '] currentRoad' in line and 'nv_navigation' in line:
                    road = line.split('] [')[-1].split('] currentRoad')[0]
                    sect['curroad'].append((_ts(timeorder(line)), road, basename))
                if '[SAL_SWITCH_DISPLAY] Received speed:' in line:
                    speeds = line.split('[SAL_SWITCH_DISPLAY] Received speed:')[1].strip()
                    sect['vspeed'].append((_ts(timeorder(line)), speeds.split(' kmph')[0]))
                if 'Received Lat' in line:
                    timestamp_loc = timeorder(line)
                    loc = line.split('Received Lat ')[1].split(' ')
                    latitude, longitude = loc[0].strip(), loc[2].strip()
                if 'eBrakePedalStatus: ' in line and len(line.split('eBrakePedalStatus: ')) > 1:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    val = line.split('eBrakePedalStatus: ')[1].strip()
                    brake = 'Brake Pedal Pressed' if val == '1' else (
                        'Brake Pedal Released' if val == '0' else '')
                    row = (_ts(ts_str), brake, latitude, longitude)
                    if brake and row not in sect['brake']:
                        sect['brake'].append(row)
                if 'GENERAL_ENGINE_COOLANT_TEMPERATURE_EVENTHandler' in line \
                        and len(line.split('=iTemp C: ')) > 1:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    etemp = line.split('=iTemp C: ')[1].strip()[0:2]
                    row = (_ts(ts_str), etemp, latitude, longitude)
                    if etemp and row not in sect['engine']:
                        sect['engine'].append(row)
                if 'GENERAL_VEHICLE_INTERIOR_TEMPERATURE_EVENTHandler' in line \
                        and len(line.split('after scaling: ')) > 1:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    itemp = line.split('after scaling: ')[1].strip()
                    row = (_ts(ts_str), itemp, latitude, longitude)
                    if itemp and row not in sect['interior']:
                        sect['interior'].append(row)
                if 'TPM_A2_Callback' in line and len(line.split('=Published TIRE_PRESSURE')) > 1:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    tire, pressure = '', ''
                    for key in _TIRE:
                        if key in line:
                            tire, pressure = key, line.strip().split(' ')[-1]
                            break
                    row = (_ts(ts_str), tire, pressure, latitude, longitude)
                    if pressure and row not in sect['tp']:
                        sect['tp'].append(row)
                if 'eGearState = ' in line and len(line.split('eGearState = ')) > 1:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    gear = _GEAR.get(line.split('eGearState = ')[1].strip(), '')
                    row = (_ts(ts_str), gear, latitude, longitude)
                    if gear and row not in sect['gear']:
                        sect['gear'].append(row)
                if '_AJAR_' in line and 'error' not in line and 'Error' not in line:
                    ts_str = timeorder(line)
                    if ts_str[0:-3] != timestamp_loc[0:-3]:
                        latitude = longitude = ''
                    door = ''
                    if 'TRUNK_LIFT_GATE' in line:
                        val = line.split(' ')[-1].strip()
                        door = 'Trunk Lift Gate Closed' if val == '0' else (
                            'Trunk Lift Gate Open' if val == '1' else '')
                    elif 'DRIVE' in line:
                        val = line.split(' ')[-1].strip()[1]
                        door = 'Driver Door Closed' if val == '0' else (
                            'Driver Door Open' if val == '1' else '')
                    row = (_ts(ts_str), door, latitude, longitude)
                    if door and row not in sect['door']:
                        sect['door'].append(row)
                if 'QT_HMI' in line:
                    last = line.strip().split(' ')[-1].replace('"', '').strip()
                    if 'TransmissionStatus' in line:
                        sect['transm'].append((_ts(timeorder(line)), last, basename))
                    if 'General_Temperature_Unit_INT' in line:
                        sect['outtemp'].append((_ts(timeorder(line)), f'Temp. Unit: {last}',
                                                basename))
                    if 'OutsideAirTemperature_E_FLT' in line:
                        sect['outtemp'].append((_ts(timeorder(line)), last, basename))
                if 'USBUPDT_MID' in line and '=Line read is Version Number =' in line:
                    ver = line.strip().split('=')[-1].strip()
                    if ver and ver not in platforms:
                        platforms.append(ver)
                if 'CAppLinkService' in line:
                    ts_link = _ts(timeorder(line))
                if 'odometer' in line:
                    sect['odometer'].append((ts_link, line.strip().split(':')[-1].strip(),
                                             basename))
                if '"vin":' in line:
                    vin = line.split('vin')[1].split(',')[0].split('"')[2]
                    if vin and vin not in vins:
                        vins.append(vin)
                if 'VIN got from GGC' in line:
                    vin = line.strip().split('=')[-1].strip()
                    if vin and vin not in vins:
                        vins.append(vin)
                if '"make"' in line:
                    make = line.strip().split(':')[-1].strip().replace('"', '')
                if 'Model_Id::' in line:
                    tail = line.split('Model_Id::')[1].split(' ')
                    model = f'{tail[0]} {tail[1]}'
                if '=Vehicle Model Year = ' in line:
                    yearc = line.split('=Vehicle Model Year = ')[1].strip()
            except (IndexError, ValueError, TypeError):
                continue

    vehicle = []
    if make:
        vehicle.append(('Make', make))
    if model:
        vehicle.append(('Model', model))
    if yearc:
        vehicle.append(('Model Year', yearc))
    for vin in vins:
        vehicle.append(('VIN', vin))
    for pver in platforms:
        vehicle.append(('Platform Version', pver))
    sect['vehicle'] = vehicle
    return sect, source_path


@artifact_processor
def chryslerTarGps(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Latitude', 'Longitude', 'Heading', 'Log Filename')
    return headers, sect['dev'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarSpeed(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Speed Limit', 'Log Filename')
    return headers, sect['speed'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarApInfo(context):
    sect, source_path = _parse(context)
    headers = ('BSSID Line Timestamp', 'BSSID', 'SSID', 'Signal Strength',
               'Log Filename')
    return headers, sect['apinfo'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarVSpeed(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Vehicle Speed KMPH')
    return headers, sect['vspeed'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarTransm(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Transmission Status', 'Log Filename')
    return headers, sect['transm'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarBrake(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Brake Status', 'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['brake'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarEngineTemp(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'iTemp C (first two characters)',
               'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['engine'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarInteriorTemp(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Interior Temp (after scaling, as logged)',
               'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['interior'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarTirePressure(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Tire Position Token', 'Tire Pressure',
               'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['tp'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarGearState(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Gear State', 'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['gear'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarOutTemp(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Temperature', 'Log Filename')
    return headers, sect['outtemp'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarDoor(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Door Status', 'Last Logged Latitude',
               'Last Logged Longitude')
    return headers, sect['door'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarOdometer(context):
    sect, source_path = _parse(context)
    headers = ('CAppLinkService Line Timestamp', 'Odometer', 'Log Filename')
    return headers, sect['odometer'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarCurRoad(context):
    sect, source_path = _parse(context)
    headers = ('Timestamp', 'Current Road', 'Log Filename')
    return headers, sect['curroad'], context.get_relative_path(source_path)


@artifact_processor
def chryslerTarVehicle(context):
    sect, source_path = _parse(context)
    for field, value in sect['vehicle']:
        logdevinfo(f"{field} from pas_debug tar.gz: {value}")
    return ('Field', 'Value'), sect['vehicle'], context.get_relative_path(source_path)
