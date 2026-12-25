"""Ford Sync Gen3 Bluetooth phonebook, call history and paired-device records.

The head unit keeps these in two extension-less SQLite stores under BT/ on the user
data partition: btpbk (phonebook and call lists) and btpersist (paired devices and
their settings). The btpbk tables are numbered 1 to 12; btpersist rows carry a
DeviceID. Nothing in either store records that the two numberings are the same.
"""

import os
import sqlite3

from scripts.ilapfuncs import artifact_processor, open_sqlite_db_readonly


__artifacts_v2__ = {
    "ford_sync_bt_contacts": {
        "name": "Ford SYNC Gen3 - Bluetooth Phonebook",
        "description": "Contacts in the head unit's numbered PhoneBook tables, with the "
                       "names, the phone numbers the record carried, email and postal "
                       "address as stored. One row per contact per table number, shown as "
                       "Table Number.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-08-30",
        "last_update_date": "2026-10-04",
        "requirements": "none",
        "category": "Ford",
        "notes": "From the PhoneBook<N> tables of BT/btpbk, an extension-less SQLite store "
                 "on the user data partition. On the tested unit the tables were numbered 1 "
                 "to 12, and this artifact reads PhoneBook1 to PhoneBook12 only. That each "
                 "number corresponds to one paired handset is not established here. The "
                 "table number is reported as Table Number. A phonebook entry is a row in a "
                 "PhoneBook<N> table. How it got there is not established here, and it does "
                 "not establish that any number was dialled or that the handset owner was "
                 "present. TelType is not surfaced because nothing available here documents "
                 "its values. The store carries no write-ahead log or journal on the "
                 "tested unit. A Berla iVe export run with -t iva reads these rows from the "
                 "raw image the export carries, through the head unit's own QNX6 volumes, "
                 "so the values are the unit's rather than iVe's parse of them. On "
                 "adams_ford_syncgen3_iva that route gave 507 contacts, 126 calls and 2 "
                 "paired devices.",
        "paths": ('*/BT/btpbk*',),
        "sample_data": {
            "adams_ford_syncgen3_iva": "Ford Sync Gen3, via -t iva | 507 rows",
            "ford_syncg4_logical": "Ford Sync G4 | 0 rows, BT/btpbk not present",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "book-open",
    },
    "ford_sync_bt_calls": {
        "name": "Ford SYNC Gen3 - Bluetooth Call History",
        "description": "Rows of the head unit's numbered Combined tables, with the call "
                       "time assembled from the stored components, the direction, and the "
                       "name and number the record "
                       "carried.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-08-30",
        "last_update_date": "2026-12-24",
        "requirements": "none",
        "category": "Ford",
        "notes": "From the Combined<N> tables of BT/btpbk, which the unit maintains "
                 "alongside separate InCall<N>, DialCall<N> and MissCall<N> tables. "
                 "Combined is the table read. Direction is decoded from CallType, and "
                 "that mapping was derived from the data: on the tested unit, filtering "
                 "Combined by each CallType produced a (number, date, time) row set "
                 "identical to the correspondingly named table, for both populated table "
                 "numbers, giving 1 Received, 2 Dialled, 4 Missed. Any other value is "
                 "reported as stored. The time is stored as six separate text components "
                 "and no timezone is read from the store, so the Call Time is assembled "
                 "from those components and reported as text and not as a UTC time; it is "
                 "a clock reading and not an established instant. A missing hour, minute "
                 "or second is shown as 00, and a missing year, month or day leaves the "
                 "Call Time blank. No tested row lacked any of them. Table Number is the "
                 "number in the name of the Combined table the row came from. A call "
                 "record is a row in a Combined<N> table, and how it came to be written "
                 "is not established here; it does not establish who used the handset or "
                 "that the vehicle was moving.",
        "paths": ('*/BT/btpbk*',),
        "sample_data": {
            "adams_ford_syncgen3_iva": "Ford Sync Gen3, via -t iva | 126 rows",
            "ford_syncg4_logical": "Ford Sync G4 | 0 rows, BT/btpbk not present",
        },
        "output_types": "standard",
        "artifact_icon": "phone",
    },
    "ford_sync_bt_paired_devices": {
        "name": "Ford SYNC Gen3 - Bluetooth Paired Devices",
        "description": "Rows of the head unit's PairedDevInfo table, with the name, model, "
                       "manufacturer, network name, software version, Bluetooth address and "
                       "subscriber number stored in each.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-08-30",
        "last_update_date": "2026-10-04",
        "requirements": "none",
        "category": "Ford",
        "notes": "From PairedDevInfo in BT/btpersist, joined to DeviceOrder and "
                 "HFPdeviceOrder on DeviceID (shown as Device ID) for the primary-device "
                 "flags, which are reported as stored because nothing available here "
                 "documents their values. Whether a row here means the pairing was still "
                 "active is not established. On the tested unit this table held fewer "
                 "handsets than the devlog files: the devlog_*.txt files in the same BT "
                 "directory, which the Bluetooth Devices artifact reads, covered five "
                 "handsets while this table held two. Read both. On "
                 "adams_ford_syncgen3_iva the two DeviceID values were 1 and 2 and the "
                 "populated PhoneBook and Combined tables of BT/btpbk were numbers 1 and "
                 "2. No column in either store links a DeviceID to a table number, so "
                 "that the two numberings are the same is not established. Class "
                 "of device, vendor id and product id are reported as stored.",
        "paths": ('*/BT/btpersist*',),
        "sample_data": {
            "adams_ford_syncgen3_iva": "Ford Sync Gen3, via -t iva | 2 rows",
            "ford_syncg4_logical": "Ford Sync G4 | 0 rows, BT/btpersist not present",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "bluetooth",
    },
}



# Table numbers read: PhoneBook1 to PhoneBook12 and Combined1 to Combined12.
DEVICE_SLOTS = range(1, 13)

# Proven on the tested unit, not assumed: for both populated handsets the
# (TelNum, Date, Time) row set of Combined<N> filtered to each CallType was identical
# to the row set of the correspondingly named table the unit maintains alongside it.
CALL_TYPES = {
    1: 'Received',   # matched InCall<N>
    2: 'Dialled',    # matched DialCall<N>
    4: 'Missed',     # matched MissCall<N>
}


def _tables(db):
    return {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def _stamp(row):
    """Build 'YYYY-MM-DD HH:MM:SS' from the six text components the unit stores.

    Returns '' when the year, month or day is missing, rather than inventing a partial time.
    No timezone is recorded anywhere in the store, so nothing is converted.
    """
    yyyy, mm, dd, hh, mi, ss = (str(v or '').strip() for v in row)
    if not (yyyy and mm and dd):
        return ''
    return f"{yyyy}-{mm.zfill(2)}-{dd.zfill(2)} {hh.zfill(2)}:{mi.zfill(2)}:{ss.zfill(2)}"


def _btpbk_files(context):
    for file_found in context.get_files_found():
        file_found = str(file_found)
        if os.path.isdir(file_found):
            continue
        if os.path.basename(file_found).lower().startswith('btpbk'):
            yield file_found


def _btpersist_files(context):
    for file_found in context.get_files_found():
        file_found = str(file_found)
        if os.path.isdir(file_found):
            continue
        if os.path.basename(file_found).lower().startswith('btpersist'):
            yield file_found


@artifact_processor
def ford_sync_bt_contacts(context):
    data_list = []
    source_paths = []
    for file_found in _btpbk_files(context):
        try:
            db = open_sqlite_db_readonly(file_found)
        except sqlite3.Error:
            continue
        present = _tables(db)
        read_any = False
        for slot in DEVICE_SLOTS:
            table = f'PhoneBook{slot}'
            if table not in present:
                continue
            try:
                rows = db.execute(
                    f'SELECT RecId, FirstName, LastName, SortName, Email, '
                    f'TelNum0, TelNum1, TelNum2, TelNum3, TelNum4, TelNum5, '
                    f'TelNum6, TelNum7, TelNum8, StreetAdr0, Locality0, Region0, '
                    f'POCode0, Country0 FROM "{table}"').fetchall()
            except sqlite3.Error:
                continue
            read_any = True
            for r in rows:
                numbers = [str(n).strip() for n in r[5:14] if str(n or '').strip()]
                address = ', '.join(str(v).strip() for v in r[14:19]
                                    if str(v or '').strip())
                data_list.append((
                    slot, r[2] or '', r[1] or '', r[3] or '',
                    numbers[0] if numbers else '',
                    ', '.join(numbers[1:]), len(numbers), r[4] or '', address,
                    context.get_relative_path(file_found)))
        db.close()
        if read_any:
            source_paths.append(file_found)

    data_headers = ('Table Number', 'Last Name', 'First Name', 'Sort Name',
                    'Phone Number', 'Other Numbers', 'Number Count', 'Email',
                    'Address', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def ford_sync_bt_calls(context):
    data_list = []
    source_paths = []
    for file_found in _btpbk_files(context):
        try:
            db = open_sqlite_db_readonly(file_found)
        except sqlite3.Error:
            continue
        present = _tables(db)
        read_any = False
        for slot in DEVICE_SLOTS:
            table = f'Combined{slot}'
            if table not in present:
                continue
            try:
                rows = db.execute(
                    f'SELECT Date_YYYY, Date_MM, Date_DD, Time_hh, Time_min, Time_sec, '
                    f'CallType, SortName, TelNum, TelType, RecId '
                    f'FROM "{table}"').fetchall()
            except sqlite3.Error:
                continue
            read_any = True
            for r in rows:
                direction = CALL_TYPES.get(r[6], f'{r[6]} (as stored)')
                data_list.append((
                    _stamp(r[0:6]), direction, r[7] or '', r[8] or '',
                    r[9], slot, r[10],
                    context.get_relative_path(file_found)))
        db.close()
        if read_any:
            source_paths.append(file_found)

    data_headers = ('Call Time', 'Direction', 'Name',
                    'Phone Number', 'Number Type (as stored)', 'Table Number',
                    'Record ID', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def ford_sync_bt_paired_devices(context):
    data_list = []
    source_paths = []
    for file_found in _btpersist_files(context):
        try:
            db = open_sqlite_db_readonly(file_found)
        except sqlite3.Error:
            continue
        present = _tables(db)
        if 'PairedDevInfo' not in present:
            db.close()
            continue

        primary = {}
        if 'DeviceOrder' in present:
            try:
                primary = {r[0]: r[1] for r in
                           db.execute('SELECT DeviceID, primaryDevice FROM DeviceOrder')}
            except sqlite3.Error:
                primary = {}
        hfp_primary = {}
        if 'HFPdeviceOrder' in present:
            try:
                hfp_primary = {r[0]: r[1] for r in db.execute(
                    'SELECT HFPdeviceID, HFPprimaryDevice FROM HFPdeviceOrder')}
            except sqlite3.Error:
                hfp_primary = {}

        try:
            rows = db.execute(
                'SELECT DeviceID, DeviceName, DeviceModel, ManufacturerName, '
                'NetworkName, DeviceSoftwareVersion, DeviceAddress, subscriberNum, '
                'ClassOfDevice, VendorId, ProductId FROM PairedDevInfo').fetchall()
        except sqlite3.Error:
            db.close()
            continue
        db.close()
        source_paths.append(file_found)
        for r in rows:
            data_list.append((
                r[0], r[1] or '', r[2] or '', r[3] or '', r[4] or '',
                r[5] or '', r[6] or '', r[7] or '', r[8] or '',
                primary.get(r[0], ''), hfp_primary.get(r[0], ''),
                r[9], r[10], context.get_relative_path(file_found)))

    data_headers = ('Device ID', 'Device Name', 'Model', 'Manufacturer',
                    'Network Name', 'Device Software Version', 'Bluetooth Address',
                    'Subscriber Number', 'Class of Device (as stored)',
                    'Primary Device (as stored)', 'HFP Primary (as stored)',
                    'Vendor ID (as stored)', 'Product ID (as stored)', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)
