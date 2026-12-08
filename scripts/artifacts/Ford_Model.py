__artifacts_v2__ = {
    "get_Model": {
        "name": "Ford - Bluetooth Device Name",
        "description": "The device_name value from a Ford bluetooth_v1.ddb, reported as stored. "
                       "Whether it names the vehicle model is not established.",
        "author": "@JaysonU25",
        "version": "0.2",
        "creation_date": "2024-11-20",
        "last_update_date": "2026-10-04",
        "requirements": "none",
        "category": "Ford",
        "notes": "Reads the Value that follows the device_name Key in the file's KeyValuePairs. "
                 "The Device Name column holds that value. The value is also written to the "
                 "device information log. A repeated value is listed once.",
        "sample_data": {"ford_syncg4_logical": "1 row"},
        "paths": ('*/bluetooth_v1.ddb',),
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "truck",
    }
}

from scripts.ilapfuncs import artifact_processor, logdevinfo


@artifact_processor
def get_Model(context):
    data_list = []
    source_path = ''
    for file_found in context.get_files_found():
        file_found = str(file_found)
        source_path = file_found
        with open(file_found, 'r', encoding='cp437') as f:
            for line in f:
                if "device_name" not in line:
                    continue
                value_line = next(f, '')
                if "<Value>" not in value_line:
                    continue
                model = value_line.split("<Value>")[1].split("<")[0].strip()
                if model and (model,) not in data_list:
                    data_list.append((model,))
                    logdevinfo(f"device_name from bluetooth_v1.ddb: {model}")

    data_headers = ('Device Name',)
    return data_headers, data_list, context.get_relative_path(source_path)
