__artifacts_v2__ = {
    "get_phone_book_devices": {
        "name": "Chrysler - PhoneBook Devices",
        "description": "Rows of the T_BTDevice table in a PhoneBookDeviceList file (bz2-compressed "
                       "SQLite): the DeviceAddress, LastConnected and LastDisconnected columns.",
        "author": "@JaysonU25",
        "version": "0.2",
        "creation_date": "2024-11-20",
        "last_update_date": "2026-12-08",
        "requirements": "none",
        "category": "Stellantis (Chrysler, RAM, Alfa Romeo)",
        "notes": "Integer and float values, and text made only of digits, in Last Connected "
                 "and Last Disconnected are read as Unix time in UTC. The unit (seconds or a "
                 "sub-second unit) is taken from the size of the number, and fractions of a second "
                 "in a numeric value are dropped. A value of 0 is shown as 0 in the HTML and TSV "
                 "reports; LAVA shows it as the instant 1970-01-01 00:00:00 UTC, in the configured "
                 "time zone. Text that parses as an ISO date or date and time is converted to "
                 "UTC, with a zone-less value taken as UTC; date-only text is read as midnight "
                 "UTC. Other text is shown as stored in the HTML and TSV reports, and LAVA shows numeric-looking text in these columns as "
                 "a time. The epoch and zone of the stored values are not sourced. Device Mac "
                 "Address is the DeviceAddress column.",
        "paths": ('*/*PhoneBookDeviceList.bz*',),
        "output_types": "standard",
        "artifact_icon": "phone",
    }
}

import bz2
import sqlite3
from datetime import datetime, timezone

from scripts.ilapfuncs import artifact_processor, convert_unix_ts_to_utc


def _ts(value):
    if value is None or value == '':
        return ''
    if isinstance(value, (int, float)):
        return convert_unix_ts_to_utc(value)
    text = str(value).strip()
    if text.isdigit():
        return convert_unix_ts_to_utc(int(text))
    try:
        dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    except ValueError:
        return value


@artifact_processor
def get_phone_book_devices(context):
    data_list = []
    sources = []
    for file_found in context.get_files_found():
        file_found = str(file_found)
        sources.append(file_found)
        with bz2.BZ2File(file_found) as f:
            db = sqlite3.connect(':memory:')
            db.deserialize(f.read())
            cursor = db.cursor()
            cursor.execute('SELECT DeviceAddress, LastConnected, LastDisconnected FROM T_BTDevice')
            for row in cursor.fetchall():
                data_list.append((_ts(row[1]), _ts(row[2]), row[0]))
            db.close()

    data_headers = (('Last Connected', 'datetime'), ('Last Disconnected', 'datetime'),
                    'Device Mac Address')
    return data_headers, data_list, '\n'.join(sources)
