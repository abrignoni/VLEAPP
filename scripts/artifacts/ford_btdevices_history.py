__artifacts_v2__ = {
    "get_bt_device_hist": {
        "name": "Ford - Device History In SmartDeviceLink Log",
        "description": "Device appeared and disappeared lines (name, serial, uuid, device type) "
                       "from a Ford smartdevicelink.log.",
        "author": "@JaysonU25",
        "version": "0.2",
        "creation_date": "2024-11-20",
        "last_update_date": "2026-12-24",
        "requirements": "none",
        "category": "Ford",
        "notes": "Time is the log's [DD Mon YYYY HH:MM:SS...] stamp. The stamp names no "
                 "zone, so it is reported as text, year first, with no offset applied and "
                 "not as a UTC time. The tested image holds these logs but no device line "
                 "in them, so no row was produced. The unit's reset history covers the "
                 "boots of nine of these logs. On eight the first stamp is within a "
                 "minute of the reset end time, and on the other it is about four hours "
                 "earlier. That history shows the clock moving back by about four hours "
                 "twice. In the last boots, which the platform log covers, it ran about "
                 "four hours behind GPS UTC for most of the time, so no single offset can "
                 "be applied. A stamp that cannot be parsed is kept as text with its date "
                 "parts put year first. Device Type holds the Device type text from the "
                 "log. Event holds \"Device Connected\" or \"Device Disconnected\", set "
                 "by this artifact from whether the line reads \"appeared\" or "
                 "\"disappeared\".",
        "paths": ('*/*smartdevicelink.log',),
        "output_types": "standard",
        "artifact_icon": "bluetooth",
    }
}

from datetime import datetime

from scripts.ilapfuncs import artifact_processor


def get_time(line):
    desired_part = line.split("]")[0]
    date = desired_part.split("[")[1].split(" ")
    day, month, year = date[0], date[1], date[2]
    time = date[3]
    return f"{year}-{month}-{day} {time}"


def _ts(value):
    value = (value or '').strip()
    if not value:
        return value
    # The fraction follows a comma or a point and is put back as written.
    whole, mark, fraction = value.replace(',', '.').partition('.')
    for fmt in ('%Y-%b-%d %H:%M:%S', '%Y-%B-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S'):
        try:
            return datetime.strptime(whole, fmt).strftime('%Y-%m-%d %H:%M:%S') + mark + fraction
        except ValueError:
            continue
    return value


@artifact_processor
def get_bt_device_hist(context):
    data_list = []
    source_path = ''
    for file_found in context.get_files_found():
        file_found = str(file_found)
        source_path = file_found
        with open(file_found, encoding='utf-8', errors='backslashreplace') as f:
            for line in f:
                if "appeared: Device name: " not in line:
                    continue
                splits = line.split("appeared: Device name: ")
                timestamp = get_time(line)
                name = splits[1].strip()
                incoming = "Device Disconnected" if splits[0][-3:] == "dis" else "Device Connected"
                serial = next(f, '').split("Device serial: ")[-1].strip()
                uuid = next(f, '').split("Device uuid: ")[-1].strip()
                connection_type = next(f, '').split("Device type: ")[-1].strip()
                row = (_ts(timestamp), serial, name, uuid, connection_type, incoming)
                if name and serial and uuid and connection_type and row not in data_list:
                    data_list.append(row)

    data_headers = ('Time', 'Serial', 'Name', 'uuid', 'Device Type',
                    'Event')
    return data_headers, data_list, context.get_relative_path(source_path)
