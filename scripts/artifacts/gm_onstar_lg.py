"""GM OnStar telematics module built by LG, generations 9 and 10.

Named for the module, not a vehicle brand: the same module is fitted across GM brands,
and the samples behind this file are Chevrolet, GMC and Buick vehicles. The two
generations keep different files under the same var/ tree:

    Generation 9   var/sysinfo/BT.dat         five fixed Bluetooth device slots
                   var/BTfeature/phoneNN.pb   one self-describing phonebook per slot
                   var/sysinfo/gps.dat        ten binary GPS fix slots, rewritten in place
                   obn/storage/gps            20-byte position records, one per second
                   obn/storage/flight         the turn-by-turn navigation text log
                   obn/storage/ViamotoRoute.mem   a downloaded route: destination and maneuvers
    Generation 10  var/sysinfo/*.dat          text files of [section] and key=value lines
    Both           var/log/poweroff.log       one line: a clock reading and two numbers
                   var/ver.txt                the software version

Generation 9 also has a binary var/sysinfo/phone.dat, read only in the one layout the
embedded phone artifact names, and binary vifdata.dat and occ.dat files, which are raw
structures with no framing this module can check and are not read.
"""

import bisect
import math
import os
import re
import sqlite3
import struct
from datetime import datetime, timedelta, timezone

from scripts.ilapfuncs import (artifact_processor, device_info, logfunc,
                               open_sqlite_db_readonly)

__artifacts_v2__ = {
    "gm_onstar_lg_bt_devices": {
        "name": "GM OnStar LG Gen9 - Bluetooth Devices",
        "description": "The Bluetooth device slots the telematics module stores, with the "
                       "device number, name and Bluetooth address held in each occupied slot.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/sysinfo/BT.dat. Tested on four generation 9 units: a 2012 Chevrolet "
                 "Cruze LT, a 2012 GMC Acadia, a 2014 GMC Sierra 1500 SLE and a 2011 Buick "
                 "Enclave, read from the file sets extracted from each unit's flash image. The "
                 "file is 323 bytes: an 8-byte header, five 60-byte slots and a '<SysInfo' "
                 "tag, and a file without that shape is logged and not read. A slot with no "
                 "name and device number 0 is left out. The address is stored in three parts "
                 "and is assembled here as non-significant, upper and lower part. That "
                 "assembly is checked by the data: for all eight phonebook files on the two "
                 "units that had them, the address in the phonebook file's own header equalled "
                 "the address assembled for the slot with the same device number. Three units "
                 "held four occupied slots each and one held none. The eight bytes at the end "
                 "of each slot are not decoded. An extraction can hold several copies of one "
                 "file, marked (Deleted) or (CopyN) in the name. Files with identical content "
                 "are read once and Identical Files gives how many there were. A slot records "
                 "that the module held a pairing entry for the device. It does not establish "
                 "who carried it. Generation 10 units have no BT.dat. The flash image itself "
                 "can be the input, as a raw image: the files are then read from the image's "
                 "EFS partitions, where a partition can sit without the var or obn folder in "
                 "front of its paths, and from the deleted files the reader recovers, matched "
                 "under $Deleted. Source File then starts with the volume and names the "
                 "$Deleted folder for a deleted file. A row found in both a live and a deleted "
                 "file is listed once, under the file read first, which can be the deleted "
                 "one. Rows from the flash image against rows from the extracted file set: "
                 "xtrmp_item020 4 rows against 4; xtrmp_item027 4 rows against 4; "
                 "xtrmp_item031 4 rows against 4.",
        "paths": ('*/sysinfo/BT.dat*', '*/$Deleted/*/BT.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 4 "
                             "rows",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 4 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, BT.dat held no occupied slot",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 4 rows",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "no BT.dat on generation 10",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, no BT.dat on "
                             "generation 10",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "bluetooth",
    },
    "gm_onstar_lg_phonebook": {
        "name": "GM OnStar LG Gen9 - Phonebook",
        "description": "Contacts in the phonebook file the telematics module keeps for each "
                       "Bluetooth device number, with the last name, first name and the home, "
                       "work, mobile and other numbers stored for each contact.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/BTfeature/phoneNN.pb, where NN is the device number of a slot in "
                 "BT.dat. Tested on four generation 9 units: a 2012 Chevrolet Cruze LT, a 2012 "
                 "GMC Acadia, a 2014 GMC Sierra 1500 SLE and a 2011 Buick Enclave, read from "
                 "the file sets extracted from each unit's flash image. Two of them held "
                 "phonebook files, four each. The file starts with the signature GMPB and the "
                 "handset's address, then lists its own fields by id and name, then holds "
                 "records of (field id, length, value) entries. All eight tested files parsed "
                 "to their exact end under that layout, and a file that does not is logged and "
                 "not read. The field names are the file's own. Every tested file also "
                 "declared a seventh field, Call History Time Stamp, and no record used it, so "
                 "it has no column. A contact with two values for one field has them joined "
                 "with a semicolon. Handset Address is the address in the file header. An "
                 "extraction can hold several copies of one file, marked (Deleted) or (CopyN) "
                 "in the name. Files with identical content are read once and Identical Files "
                 "gives how many there were. A record establishes that the module held the "
                 "contact for that device. It does not establish that any number was dialled. "
                 "The flash image itself can be the input, as a raw image: the files are then "
                 "read from the image's EFS partitions, where the phonebooks are under BTpb, "
                 "and from the deleted files the reader recovers, matched under $Deleted. "
                 "Source File then starts with the volume and names the $Deleted folder for a "
                 "deleted file. A row found in both a live and a deleted file is listed once, "
                 "under the file read first, which can be the deleted one. Rows from the flash "
                 "image against rows from the extracted file set: xtrmp_item020 244 rows "
                 "against 244; xtrmp_item027 1,119 rows against 1,119.",
        "paths": ('*/var/BTfeature/phone*.pb*', '*/BTpb/phone*.pb*',
                  '*/$Deleted/*/phone*.pb.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 244 "
                             "rows",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 1119 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, no phoneNN.pb file in the extracted set",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, no "
                             "phoneNN.pb file in the extracted set",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "no phoneNN.pb file in the extracted set",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, no phoneNN.pb file in "
                             "the extracted set",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "book-open",
    },
    "gm_onstar_lg_gps_reports": {
        "name": "GM OnStar LG Gen10 - GPS Reports",
        "description": "GPS reports the telematics module stored, with the UTC time, latitude "
                       "and longitude of each report and the elevation, speed, course, "
                       "dilution of precision and satellite count stored with it.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.4",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-11-10",
        "requirements": "none",
        "category": "GM",
        "notes": "From the GPSRegularReport sections of the state files under var/sysinfo and of "
                 "the module's raw flash image, DiskImages/NORimage.bin, when the extraction "
                 "carries it. Tested on two generation 10 units: a 2016 Chevrolet Cruze and a "
                 "2017 Buick Encore. A state file is text of [section] and key=value lines that "
                 "opens with a [*] section. The text ends at a 0x1A byte, and four more bytes "
                 "follow it in the live files read here. The extraction also holds 65,535-byte "
                 "copies of these files in which several such documents, of that file or of "
                 "another, follow one another; every document in every .dat file is read, each "
                 "from its [*] line to its end byte. A report found more than once is reported "
                 "once, with Times Found, and Source File, Section and Offset say where it was "
                 "first read: for a document, Section is its GPSRegularReport header and Offset "
                 "the byte offset of its [*] line. The live gps.dat read from the flash image "
                 "held ten reports on both units. Reading the embedded documents in the files "
                 "gave 111 distinct reports on the Cruze and 64 on the Encore, and reading the "
                 "flash image as well, fragments included, gave 1,141 and 541. The image holds "
                 "the same documents with no file system around them, including ones the file "
                 "system has released. Reports are also read from fragments: a run of key=value "
                 "lines outside every document that holds lat, lon and gps_tow, where no [*] "
                 "opening comes before it in the same run of text, and sometimes no "
                 "GPSRegularReport header either. Why the opening is missing is not established "
                 "here. Read From says Document or Fragment. For a fragment, Section is the "
                 "header on the line before it when that line is a GPSRegularReport header and "
                 "is blank otherwise, and Offset is the byte offset of its first key line. A "
                 "fragment holds only the keys found in its run, so a column can be blank on its "
                 "row. One document report on the Cruze is also short of keys and has a blank "
                 "Timestamp, Speed Over Ground and Satellites Used. A fragment with the same "
                 "time, position, GPS week and time of week as a report already listed adds to "
                 "that row's Times Found and adds no row. On the Cruze, 6 fragments in the flash "
                 "image and 6 in the files gave 2 reports found in no document, one with its "
                 "header and one without. An independent parse of the Cruze listed 1,140 "
                 "distinct point times (1,194 point lines), the same 1,140 timestamps read here "
                 "(one further row here has a blank Timestamp), and the 2 fragment reports are "
                 "among them at positions within 0.00001 degree of that parse's. Without "
                 "fragments 2 of its times were missing here. No fragment was found on the "
                 "Encore, so there Read From held Document on all 541 rows. Timestamp is built "
                 "from the report's utc_year to utc_sec keys, with the fraction of a second "
                 "dropped, and is UTC: on all 1,681 reports that have a Timestamp, the report's "
                 "own GPS week and time of week, converted to a date, was between 18 and 19 "
                 "seconds ahead of that reading, and 18 seconds is the GPS to UTC offset in "
                 "force since 2017. The one report with a blank Timestamp could not be compared. "
                 "Latitude and Longitude are the stored eight-byte values divided by 10,000,000. "
                 "That scale is derived by comparison: on the Encore an independent parse of the "
                 "same unit listed 541 points, the same 541 timestamps read here, and every "
                 "position agreed to within 0.000001 degree. Elevation is the stored text. Speed "
                 "Over Ground, Course Over Ground and HDOP are the stored four bytes read as a "
                 "little-endian float. No unit or scale is applied because none is established "
                 "here. Reports whose latitude and longitude are both zero are left out. The "
                 "other keys of each report (variances, velocity vectors, fix flags) are not "
                 "surfaced. Rows are sorted newest first. A report records where the module's "
                 "receiver placed itself at that time. It does not establish who was in the "
                 "vehicle. A generation 9 gps.dat, where present, is a binary file with no text "
                 "documents in it and gives no rows here; the Gen9 GPS Fixes artifact reads it, "
                 "and the GPS Track artifact reads obn/storage/gps. The flash image itself can "
                 "be the input, as a raw image: the "
                 "files are then read from the image's EFS partitions (a partition can sit "
                 "without the var or obn folder in front of its paths, which was not seen on "
                 "these two units), and from the deleted files the reader recovers, matched "
                 "under $Deleted. Source File then starts with the volume and names the $Deleted "
                 "folder for a deleted file. A row found in both a live and a deleted file is "
                 "listed once, under the file read first, which can be the deleted one. The "
                 "image is then not scanned as a whole, only its live and deleted files are "
                 "read. Rows from the flash image against rows from the extracted file set: "
                 "xtrmp_item081 1,126 rows (1,120 with a deleted file as Source File) against "
                 "1,141, 1 not in the file set and 16 of the file set not among them, the 5 "
                 "fragments in its deleted files all matching reports already listed; "
                 "xtrmp_item115 541 rows (538 with a deleted file as Source File) against 541. "
                 "In both raw image runs each report was first read from a document at the start "
                 "of its own file, so there Offset held 0 on all rows.",
        "paths": ('*/sysinfo/*.dat*', '*/DiskImages/NORimage.bin',
                  '*/$Deleted/*/*.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, no gps.dat on generation 9",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 0 rows, no "
                             "gps.dat on generation 9",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, no gps.dat on generation 9",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, no "
                             "gps.dat on generation 9",
            "xtrmp_item081_acq": "2016 Chevrolet Cruze, OnStar Gen10, acquisition folder with "
                             "flash image | 1141 rows",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 541 rows",
        },
        "output_types": "all",
        "artifact_icon": "map-pin",
    },
    "gm_onstar_lg_power_off_log": {
        "name": "GM OnStar LG - Power Off Log",
        "description": "Power-off records the telematics module wrote, one per poweroff.log "
                       "file, with the clock reading in the record and the two numbers that "
                       "follow it.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/log/poweroff.log, a one-line file holding a date and time, a comma "
                 "and two numbers. Tested on four generation 9 units: a 2012 Chevrolet Cruze "
                 "LT, a 2012 GMC Acadia, a 2014 GMC Sierra 1500 SLE and a 2011 Buick Enclave, "
                 "read from the file sets extracted from each unit's flash image. Tested on "
                 "two generation 10 units: a 2016 Chevrolet Cruze and a 2017 Buick Encore. "
                 "Across the six units all rows but one came from copies the acquisition "
                 "marked (Deleted), between 5 and 185 distinct ones per unit. The record does "
                 "not state a time zone. On the two generation 10 units the latest reading was "
                 "within three seconds of a GPS report whose time is UTC, so the clock is "
                 "consistent with UTC there; for generation 9 that is not established. "
                 "Readings of 1970-01-01 00:00:00 occur on three units and do not give a date. "
                 "The two numbers are shown as stored: the first was 1 on every tested row and "
                 "the second was 0 or 1, and nothing available here documents them. An "
                 "extraction can hold several copies of one file, marked (Deleted) or (CopyN) "
                 "in the name. Files with identical content are read once and Identical Files "
                 "gives how many there were. On one unit an independent parse reported the "
                 "same 185 times. A row records that the module wrote a power-off record with "
                 "that reading. What triggered it is not established. The flash image itself "
                 "can be the input, as a raw image: the files are then read from the image's "
                 "EFS partitions, where a partition can sit without the var or obn folder in "
                 "front of its paths, and from the deleted files the reader recovers, matched "
                 "under $Deleted. Source File then starts with the volume and names the "
                 "$Deleted folder for a deleted file. A row found in both a live and a deleted "
                 "file is listed once, under the file read first, which can be the deleted "
                 "one. Rows from the flash image against rows from the extracted file set: "
                 "xtrmp_item020 6 rows (6 with a deleted file as Source File) against 6; "
                 "xtrmp_item027 8 rows (8 with a deleted file as Source File) against 5, 3 not "
                 "in the file set and 0 of the file set not among them; xtrmp_item030 6 rows "
                 "(6 with a deleted file as Source File) against 6; xtrmp_item031 13 rows (13 "
                 "with a deleted file as Source File) against 13; xtrmp_item081 119 rows (119 "
                 "with a deleted file as Source File) against 113, 6 not in the file set and 0 "
                 "of the file set not among them; xtrmp_item115 184 rows (184 with a deleted "
                 "file as Source File) against 185, 0 not in the file set and 1 of the file "
                 "set not among them.",
        "paths": ('*/log/poweroff.log*', '*/$Deleted/*/poweroff.log.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 6 "
                             "rows",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 5 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 6 "
                             "rows",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 13 rows",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 113 "
                             "rows",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 185 rows",
        },
        "output_types": "standard",
        "artifact_icon": "power",
    },
    "gm_onstar_lg_stored_values": {
        "name": "GM OnStar LG Gen10 - Stored Values",
        "description": "Selected values from the generation 10 module's text state files: the "
                       "redial and recall numbers, the module's own mobile numbers, "
                       "destination coordinates and text, stolen-vehicle and dealer values, "
                       "and the unit expiry date, each with the save time of the document it "
                       "came from.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.3",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From the state files under var/sysinfo and the module's raw flash image, "
                 "DiskImages/NORimage.bin, when the extraction carries it. Tested on two "
                 "generation 10 units: a 2016 Chevrolet Cruze and a 2017 Buick Encore. A state "
                 "file is text of [section] and key=value lines that opens with a [*] section "
                 "and ends at an end-of-file byte. The extraction also holds 65,535-byte "
                 "copies of these files in which several such documents, of that file or of "
                 "another, follow one another; every document in every .dat file is read, each "
                 "from its [*] line to its end byte. A row found in more than one document is "
                 "reported once, with Times Found, and Source File and Document Offset say "
                 "where it was first read. A row is reported only when the key holds a value "
                 "other than empty, 0 or -1, so most keys give no row. With the flash image "
                 "read as well, the Cruze gave 15 rows (the OTUBMgmnt expiry year, month and "
                 "day, and one redial number in twelve documents with different save times) "
                 "and the Encore 35 (the same expiry keys and a lock-out counter in 32 "
                 "documents). Section and Key are the file's own names and no meaning beyond "
                 "the name is established here. Values stored as hexadecimal bytes are shown "
                 "as text when they are printable ASCII. The destination, name tag and recent "
                 "destination lists were empty on both units; their numbered sections are "
                 "reported whole when present, and that path has not been exercised on real "
                 "data. Document Save Time is the TimeStamp in the document's first section; "
                 "several documents carried 1970 readings. Not surfaced: the diagnostic "
                 "trouble codes, the data identifier tables, the display device and "
                 "customisation tables, the authentication key in tcuid.dat, and the empty "
                 "alerts.db. The flash image itself can be the input, as a raw image: the "
                 "files are then read from the image's EFS partitions, where a partition can "
                 "sit without the var or obn folder in front of its paths, and from the "
                 "deleted files the reader recovers, matched under $Deleted. Source File then "
                 "starts with the volume and names the $Deleted folder for a deleted file. A "
                 "row found in both a live and a deleted file is listed once, under the file "
                 "read first, which can be the deleted one. The image is then not scanned as a "
                 "whole, only its live and deleted files are read. Rows from the flash image "
                 "against rows from the extracted file set: xtrmp_item081 15 rows (12 with a "
                 "deleted file as Source File) against 15; xtrmp_item115 31 rows (27 with a "
                 "deleted file as Source File) against 35, 0 not in the file set and 4 of the "
                 "file set not among them.",
        "paths": ('*/sysinfo/*.dat*', '*/DiskImages/NORimage.bin',
                  '*/$Deleted/*/*.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, generation 9 files are not in the text format",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 0 rows, "
                             "generation 9 files are not in the text format",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, generation 9 files are not in the text format",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, "
                             "generation 9 files are not in the text format",
            "xtrmp_item081_acq": "2016 Chevrolet Cruze, OnStar Gen10, acquisition folder with "
                             "flash image | 15 rows",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 35 rows",
        },
        "output_types": "standard",
        "artifact_icon": "list",
    },
    "gm_onstar_lg_gps_track": {
        "name": "GM OnStar LG Gen9 - GPS Track",
        "description": "Position records the telematics module's navigation storage holds, one "
                       "per second, with the time, latitude, longitude, speed and heading of "
                       "each record.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From obn/storage/gps, a file of 20-byte big-endian records. Tested on four "
                 "generation 9 units (a 2012 Chevrolet Cruze LT, a 2012 GMC Acadia, a 2014 GMC "
                 "Sierra 1500 SLE and a 2011 Buick Enclave), read from the file sets extracted "
                 "from each unit's flash image. Only the Acadia held data here; on the other "
                 "three the file was present and zero bytes long, and it is also zero bytes on "
                 "the two tested generation 10 units. The Acadia's file held 12,800 records "
                 "dated from November 2015 to April 2017. Latitude and Longitude are the "
                 "stored integers divided by 6,000,000. That scale is the unit's own: the "
                 "navigation log beside this file prints the same kind of integer next to its "
                 "decimal degrees. It was also checked by comparison: for all 12,782 records "
                 "whose timestamp was unique, an independent parse of the same unit gave the "
                 "same position to within 0.000002 degree. Speed is the stored value read as "
                 "millimetres per second and shown in km/h, and Heading is the upper nine bits "
                 "of the stored heading value. Both readings are derived by comparison with "
                 "that independent parse, which computed its own speed and bearing between "
                 "points: the median difference was 0.05 km/h and 1 degree over 10,361 records "
                 "above 30 km/h. The lower seven bits of the heading value are shown as "
                 "stored; 6 on most records. Records whose date fields are not a real date are "
                 "left out. The file states no time zone. An independent parse of the same "
                 "unit labels these times UTC, and that is not established here by other "
                 "means, so the time is written out as stored with no offset applied. Files "
                 "with identical content are read once and Identical Files gives how many "
                 "there were. A record states where the module's receiver placed itself at "
                 "that time. It does not establish who was in the vehicle. The flash image "
                 "itself can be the input, as a raw image: the files are then read from the "
                 "image's EFS partitions, where a partition can sit without the var or obn "
                 "folder in front of its paths, and from the deleted files the reader "
                 "recovers, matched under $Deleted. Source File then starts with the volume "
                 "and names the $Deleted folder for a deleted file. A row found in both a live "
                 "and a deleted file is listed once, under the file read first, which can be "
                 "the deleted one. Rows from the flash image against rows from the extracted "
                 "file set: xtrmp_item027 16,126 rows (3,326 with a deleted file as Source "
                 "File) against 12,800, 3,326 not in the file set and 0 of the file set not "
                 "among them.",
        "paths": ('*/storage/gps*', '*/$Deleted/*/gps.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/gps was zero bytes",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 12800 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/gps was zero bytes",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, "
                             "obn/storage/gps was zero bytes",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "obn/storage/gps was zero bytes",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, obn/storage/gps was "
                             "zero bytes",
        },
        "output_types": "all",
        "artifact_icon": "navigation",
    },
    "gm_onstar_lg_gen9_gps_fixes": {
        "name": "GM OnStar LG Gen9 - GPS Fixes",
        "description": "GPS fixes held in the ten slots of the telematics module's binary "
                       "var/sysinfo/gps.dat, with the time from each fix's GPS week and time "
                       "of week, the date and time stored beside it, and the latitude and "
                       "longitude.",
        "author": "@burgers-n-bytes, Claude",
        "version": "0.1",
        "creation_date": "2026-11-19",
        "last_update_date": "2026-11-19",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/sysinfo/gps.dat on generation 9, a binary file of 831 bytes: an 8-byte "
                 "header, ten 80-byte slots and the tag <SysInfo1.00> at offset 816. A file "
                 "without that size and tag is not read. It is logged only when its last 32 bytes "
                 "hold a <SysInfo tag. Developed on one generation 9 unit, a 2015 Chevrolet "
                 "Traverse, read from its flash image as raw input and from the file set qnxprobe "
                 "extracted from the same image. That unit is not in the corpus, and 'the tested "
                 "unit' below means that unit. Also run on xtrmp_item020 as raw input: 11 rows "
                 "from 2 live and 4 deleted files, 10 of them under a deleted file. There, GPS "
                 "Time Minus Stored Time was 18 on 9 rows and 15 on the 2 newest, GPS Week held "
                 "two values, Byte 56 held one value on all rows, and fixes 15 seconds apart were "
                 "at most 380 metres apart. At byte offset 4 of each slot: the year as two bytes, "
                 "then month, day, hour and minute, two bytes not read, the seconds as a four-byte"
                 " float, latitude and longitude as eight-byte big-endian doubles, a byte at "
                 "offset 56, the GPS week as two bytes at offset 60 and the GPS time of week in "
                 "milliseconds as four bytes at offset 64. The other slot bytes are not decoded. "
                 "Latitude and Longitude are the stored doubles divided by 10,000,000. That scale "
                 "is derived, not documented. It gives degrees in range, and on the tested unit it"
                 " agreed to within 16 metres with the last position the GPS receiver's own "
                 "storage file held, a different file and encoding (ECEF metres), and fixes 15 "
                 "seconds apart were never more than 560 metres apart. Timestamp is the GPS week "
                 "and time of week converted to a date, less the GPS to UTC leap second count in "
                 "force on that date (18 seconds since 2017-01-01, from IERS Bulletin C; earlier "
                 "values are applied for earlier dates but no unit dated before 2017 has been "
                 "tested). Stored Date and Time is the year to seconds fields, with seconds "
                 "rounded to the millisecond, shown as UTC. The file states no zone. UTC is used "
                 "because the value differs from GPS time by a whole leap second count. GPS Time "
                 "Minus Stored Time is the GPS time before the leap seconds are taken off, less "
                 "Stored Date and Time, to the hundredth of a second. On the tested unit it held "
                 "18 on 261 of the 412 rows and 15 on 151, never another value. 18 is the leap "
                 "second count in force; 15 is the one in force from 2009 to mid-2012. The "
                 "15-second rows fall in ten runs; nine end where the next fix reads 18 and the "
                 "tenth runs to the last fix the unit held. That fits a receiver using an older "
                 "built-in count until it reads the current one from the satellites, which is not "
                 "established here. On those rows Stored Date and Time reads 3 seconds later than "
                 "Timestamp. Timestamp does not depend on that count. Byte 56 is shown as stored: "
                 "it ranged from 0 to 11 on the tested unit, which fits a satellite count, but "
                 "nothing here documents it. The four rows holding 0 were each within 13 metres of"
                 " the fix before them. Slot is the fix's place in the file where it was first "
                 "read; in all 100 copies on the tested unit the ten fixes ran newest first from "
                 "slot 1. The file has ten slots, so a live file holds at most ten fixes. Earlier "
                 "versions are read from the deleted files the reader recovers when the flash "
                 "image is the raw input, matched under $Deleted. A fix found in more than one "
                 "file is listed once, with Times Found, under the file read first, which can be "
                 "the deleted one; on the tested unit that was a deleted copy for all 412 rows. A "
                 "fix can be in several versions of the file, and a second live gps.dat was "
                 "present outside var on xtrmp_item020. GPS Week held one value on all 412 rows of"
                 " the tested unit, whose fixes span less than two days, and is kept because it is"
                 " half of the GPS time. Rows are sorted oldest first. A slot is left out and "
                 "counted in the log unless it holds a real date from 2000 to 2100, a GPS week "
                 "from 1024 to 4095, a time of week under one week, and a position within range "
                 "where latitude and longitude are not both zero. None were left out on the tested"
                 " unit or on xtrmp_item020. Rows from the flash image against rows from the "
                 "extracted file set on the tested unit: 412 rows (from 2 live and 98 deleted "
                 "copies) against 10, the 10 among them. The 412 equal the distinct fixes an "
                 "independent byte scan of the whole image found, with none missing on either "
                 "side. On the tested unit fixes were mostly 14 to 16 seconds apart while the "
                 "position changed and further apart otherwise, and copies the reader does not "
                 "recover are not read, so gaps between rows are expected. A fix records where the"
                 " module's receiver placed itself at that time. It does not establish who was in "
                 "the vehicle. This artifact reads no speed. Any speed is derived between fixes.",
        "paths": ('*/sysinfo/gps.dat*', '*/$Deleted/*/gps.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item020": "2012 Chevrolet Cruze LT, OnStar Gen9, raw flash image | 11 rows",
        },
        "output_types": "all",
        "artifact_icon": "map-pin",
    },
    "gm_onstar_lg_nav_destinations": {
        "name": "GM OnStar LG Gen9 - Navigation Destinations",
        "description": "Destination lines from the telematics module's turn-by-turn navigation "
                       "log, with the log time and the latitude and longitude the line states.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From the 'Dest lat' lines of obn/storage/flight, a text log of time-stamped "
                 "lines. Tested on four generation 9 units (a 2012 Chevrolet Cruze LT, a 2012 "
                 "GMC Acadia, a 2014 GMC Sierra 1500 SLE and a 2011 Buick Enclave), read from "
                 "the file sets extracted from each unit's flash image. Only the Acadia held "
                 "data here; on the other three the file was present and zero bytes long, and "
                 "it is also zero bytes on the two tested generation 10 units. The Acadia's "
                 "log held 26 such lines. Each line gives the destination as two integers and, "
                 "in parentheses, the same position in decimal degrees; Latitude and Longitude "
                 "are the parenthesised values and the integers are kept in the as-stored "
                 "columns. The log is a fixed-size file that wraps, so the oldest lines have "
                 "been overwritten and rows are sorted by time. The file states no time zone. "
                 "An independent parse of the same unit labels these times UTC, and that is "
                 "not established here by other means, so the time is written out as stored "
                 "with no offset applied. Files with identical content are read once and "
                 "Identical Files gives how many there were. A row records that the module "
                 "logged a route to that destination at that time. It does not establish that "
                 "the vehicle arrived there. The flash image itself can be the input, as a raw "
                 "image: the files are then read from the image's EFS partitions, where a "
                 "partition can sit without the var or obn folder in front of its paths, and "
                 "from the deleted files the reader recovers, matched under $Deleted. Source "
                 "File then starts with the volume and names the $Deleted folder for a deleted "
                 "file. A row found in both a live and a deleted file is listed once, under "
                 "the file read first, which can be the deleted one. Rows from the flash image "
                 "against rows from the extracted file set: xtrmp_item027 29 rows (3 with a "
                 "deleted file as Source File) against 26, 3 not in the file set and 0 of the "
                 "file set not among them.",
        "paths": ('*/storage/flight*', '*/$Deleted/*/flight.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/flight was zero bytes",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 26 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/flight was zero bytes",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, "
                             "obn/storage/flight was zero bytes",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "obn/storage/flight was zero bytes",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, obn/storage/flight was "
                             "zero bytes",
        },
        "output_types": "all",
        "artifact_icon": "map-pin",
    },
    "gm_onstar_lg_nav_guidance": {
        "name": "GM OnStar LG Gen9 - Navigation Guidance Prompts",
        "description": "Guidance prompt lines from the telematics module's turn-by-turn "
                       "navigation log, with the log time, the maneuver, the street named and "
                       "the distance text of each prompt.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From the 'VIAMOTOSendHMIData audio' lines of obn/storage/flight. Tested on "
                 "four generation 9 units (a 2012 Chevrolet Cruze LT, a 2012 GMC Acadia, a "
                 "2014 GMC Sierra 1500 SLE and a 2011 Buick Enclave), read from the file sets "
                 "extracted from each unit's flash image. Only the Acadia held data here; on "
                 "the other three the file was present and zero bytes long, and it is also "
                 "zero bytes on the two tested generation 10 units. The Acadia's log held 226 "
                 "such lines, with eleven maneuver texts such as TURN LEFT, EXIT/RAMP RIGHT "
                 "and DESTINATION AHEAD. Street is the text after 'street :' with %20 shown as "
                 "a space, and Distance Text is the rest of the line as logged. The numeric "
                 "prompt codes on the line are not surfaced. The log is a fixed-size file that "
                 "wraps, so the oldest lines have been overwritten and rows are sorted by "
                 "time. The file states no time zone. An independent parse of the same unit "
                 "labels these times UTC, and that is not established here by other means, so "
                 "the time is written out as stored with no offset applied. Files with "
                 "identical content are read once and Identical Files gives how many there "
                 "were. A row records that the module issued that prompt. It names a street on "
                 "the planned route and does not by itself place the vehicle on it; the GPS "
                 "Track artifact holds the positions. The log's other lines (events, settings, "
                 "network status) are not surfaced. The flash image itself can be the input, "
                 "as a raw image: the files are then read from the image's EFS partitions, "
                 "where a partition can sit without the var or obn folder in front of its "
                 "paths, and from the deleted files the reader recovers, matched under "
                 "$Deleted. Source File then starts with the volume and names the $Deleted "
                 "folder for a deleted file. A row found in both a live and a deleted file is "
                 "listed once, under the file read first, which can be the deleted one. Rows "
                 "from the flash image against rows from the extracted file set: xtrmp_item027 "
                 "235 rows (9 with a deleted file as Source File) against 226, 9 not in the "
                 "file set and 0 of the file set not among them.",
        "paths": ('*/storage/flight*', '*/$Deleted/*/flight.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/flight was zero bytes",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 226 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, obn/storage/flight was zero bytes",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, "
                             "obn/storage/flight was zero bytes",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "obn/storage/flight was zero bytes",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, obn/storage/flight was "
                             "zero bytes",
        },
        "output_types": "standard",
        "artifact_icon": "corner-up-right",
    },
    "gm_onstar_lg_nav_clip_names": {
        "name": "GM OnStar LG Gen9 - Navigation Clip Names",
        "description": "Clip names listed in the Dyn Clips lines of the telematics module's "
                       "turn-by-turn navigation log: the clip number and the text stored for "
                       "it, with the line's log time and the clip's position in the line.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From the 'Dyn Clips' lines of obn/storage/flight, the log the Navigation "
                 "Guidance Prompts artifact reads. A line is 'Dyn Clips,' followed by "
                 "<number>=<text> items separated by commas, and one row is one item, with the "
                 "line's log time and the item's position in the line. Clip Text is as stored. "
                 "The code writes %20 as a space, as the guidance prompt artifact does for "
                 "Street, but no clip text on the tested unit held %20. The file states no "
                 "time zone, and Line Time is written out as stored with no offset applied. "
                 "The log's guidance prompt lines carry a list of numbers after the word "
                 "audio. On the tested unit 50 of the 70 clip numbers appear in those lists "
                 "and 20 do not. The log does not say what a clip is; the reading that it is a "
                 "piece of a spoken prompt is an inference from that word and is not "
                 "established here. A number is reused: on the tested unit 52 of the 70 "
                 "distinct numbers carried more than one text, each in a different line, so a "
                 "number has to be read with its line. Data came from one generation 9 unit, "
                 "xtrmp_item027: 530 rows from 22 lines of 4 to 40 items, on 12 days from "
                 "2015-11-26 to 2017-04-27, with clip numbers from 9043 to 9898, and the same "
                 "rows from the extracted file set and from the flash image as raw input. On "
                 "the other five tested units the log was zero bytes. The same unit's flash "
                 "image also holds 286 files named arg_<number>.amr, 284 of them deleted and 2 "
                 "live, with 65 distinct numbers, every one of them a clip number in these "
                 "lines. Those files do not open with an AMR file header and are not decoded "
                 "here; this artifact reports the text only. A row records that the log stored "
                 "that text for that clip number at that time. It does not establish that the "
                 "prompt was played or that the road was driven.",
        "paths": ('*/storage/flight*', '*/$Deleted/*/flight.deleted-*'),
        "sample_data": {
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 530 rows",
        },
        "output_types": "standard",
        "artifact_icon": "list",
    },
    "gm_onstar_lg_embedded_phone_numbers": {
        "name": "GM OnStar LG Gen9 - Embedded Phone Stored Numbers",
        "description": "Phone numbers held in two fixed fields of the telematics module's "
                       "phone state file: one single-number field and one list of up to twenty "
                       "numbers.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/sysinfo/phone.dat on generation 9, a fixed binary structure of "
                 "38,295 bytes that ends with the tag <SysInfo1.00>. The file has no internal "
                 "framing, so it is read only when it has exactly that size and tag, and a "
                 "field is reported only when it holds nothing but dialling characters up to "
                 "its first NUL. Tested on four generation 9 units read from their extracted "
                 "file sets. Two had this layout, a 2012 Chevrolet Cruze LT and a 2012 GMC "
                 "Acadia, and gave 2 and 10 rows; the other two carried a different size or "
                 "tag and are logged and not read. Two fields are reported: one single-number "
                 "field at offset 2468 and a list of 40-byte entries from offset 2514. What "
                 "the module uses each for is not established here. An independent parse of "
                 "the same two units listed every number of the list, 1 of 1 and 9 of 9, as a "
                 "phone number of the module's embedded phone, and that is the only evidence "
                 "of their role. Position is the entry's place in its field. Not reported from "
                 "the same file: ten numbers at offset 816, which that parse lists as the "
                 "service provider's own support numbers on both units, and seven short "
                 "service codes after them; both read as stock entries. Generation 10 keeps a "
                 "text phone.dat that the Stored Values artifact reads. Files with identical "
                 "content are read once and Identical Files gives how many there were. A row "
                 "records that the module's phone file held the number. It does not establish "
                 "that it was dialled. The flash image itself can be the input, as a raw "
                 "image: the files are then read from the image's EFS partitions, where a "
                 "partition can sit without the var or obn folder in front of its paths, and "
                 "from the deleted files the reader recovers, matched under $Deleted. Source "
                 "File then starts with the volume and names the $Deleted folder for a deleted "
                 "file. A row found in both a live and a deleted file is listed once, under "
                 "the file read first, which can be the deleted one. Rows from the flash image "
                 "against rows from the extracted file set: xtrmp_item020 2 rows against 2; "
                 "xtrmp_item027 10 rows against 10.",
        "paths": ('*/sysinfo/phone.dat*', '*/$Deleted/*/phone.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 2 "
                             "rows",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 10 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, phone.dat has a different size, not read",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, "
                             "phone.dat has a different version tag, not read",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 0 rows, "
                             "phone.dat is the generation 10 text format",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 0 rows, phone.dat is the "
                             "generation 10 text format",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "phone",
    },
    "gm_onstar_lg_trouble_codes": {
        "name": "GM OnStar LG Gen10 - Trouble Code Entries",
        "description": "Entries of the trouble code table in a generation 10 module's dtc.dat "
                       "state file, one row for each index, code, symptom and state stored "
                       "together, with the earliest and latest TimeStamp of the documents that "
                       "held it.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From the generation 10 module's state file dtc.dat, CRLF text that opens "
                 "with a [*] section holding a TimeStamp. Every complete document held 28 "
                 "sections named DTCData<n>, each with an index, a code, a symptom and a "
                 "state. The module rewrites the file, and earlier versions stay in the flash: "
                 "they are read from the raw flash image in the extracted file set "
                 "(DiskImages/NORimage.bin, where every document is found by its opening "
                 "line), or from the live file and the deleted files the reader recovers when "
                 "the flash image itself is the raw input. Rows are folded: one row for each "
                 "index, code, symptom and state stored together. A section that does not hold "
                 "all four as whole numbers, because it was cut short or has other bytes in "
                 "it, is not reported; one such section was found in each tested unit's "
                 "extracted file set. Documents is the number of distinct documents that held "
                 "the entry: a document found more than once is counted once, and the figure "
                 "can differ between the two inputs. The two times are the earliest and latest "
                 "TimeStamp in the first section of those documents. The file states no time "
                 "zone. A document stamped 1970 gives no usable date; it is counted in "
                 "Documents and left out of the two times, so a row seen only in such "
                 "documents has no times. The four values are as stored, and Code In "
                 "Hexadecimal is the stored code written in base 16, nothing more. Nothing "
                 "available here documents how the module encodes a code, a symptom or a "
                 "state, so none is translated. Tested on two units, each from its extracted "
                 "file set and from its flash image as raw input, which gave the same rows and "
                 "times. xtrmp_item081 gave 41 rows, 36 with times, first seen from 2018-11-22 "
                 "to 2018-12-09 and last seen up to 2020-01-15, with states 1 (25 rows), 5 "
                 "(11), 0 (3) and 17 (2). xtrmp_item115 gave 42 rows, 40 with times, first "
                 "seen from 2023-01-03 to 2023-02-28 and last seen up to 2023-03-13, with "
                 "states 1 (27), 5 (14) and 0 (1). Both units held 15 distinct codes over 28 "
                 "indexes. A row records that the module stored that entry. It does not "
                 "establish when a fault occurred.",
        "paths": ('*/dtc.dat*', '*/DiskImages/NORimage.bin',
                  '*/$Deleted/*/dtc.dat.deleted-*'),
        "sample_data": {
            "xtrmp_item081_acq": "2016 Chevrolet Cruze, OnStar Gen10, acquisition folder with "
                             "flash image | 41 rows",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 42 rows",
        },
        "output_types": "standard",
        "artifact_icon": "alert-triangle",
    },
    "gm_onstar_lg_unit_info": {
        "name": "GM OnStar LG - Unit Information",
        "description": "Identifiers and versions the telematics module stores: the VIN, the "
                       "device id, the assembly label code, the software version lines and the "
                       "network interface address.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.3",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "One row per value with the file it came from. Tested on four generation 9 "
                 "units: a 2012 Chevrolet Cruze LT, a 2012 GMC Acadia, a 2014 GMC Sierra 1500 "
                 "SLE and a 2011 Buick Enclave, read from the file sets extracted from each "
                 "unit's flash image. Tested on two generation 10 units: a 2016 Chevrolet "
                 "Cruze and a 2017 Buick Encore. Generation 9 gives the lines of var/ver.txt "
                 "and of the version file in var/fac that ver.txt names. Generation 10 gives "
                 "the lines of var/ver.txt, DevInfo/DevId, DevInfo/Ext/VIN, the VIN section of "
                 "vifdata.dat, the assembly label code of tcuid.dat and, where present, the "
                 "interface name and IP addresses in the keyval table of rr_db.dat (one unit). "
                 "The VIN is what the module stored, and a module moved between vehicles could "
                 "carry an earlier one. Generation 9 keeps its VIN in a binary vifdata.dat "
                 "that this module does not read. Values are reported as stored. The flash "
                 "image itself can be the input, as a raw image: the files are then read from "
                 "the image's EFS partitions, where a partition can sit without the var folder "
                 "in front of its paths. Source File then starts with the volume. Deleted "
                 "files are not read for this artifact. On the four generation 9 images no "
                 "ver.txt is matched, which in the extracted file set names one of the version "
                 "files. The five version files under var/fac are then each reported, with a "
                 "label saying no ver.txt names them, so the one a ver.txt would name is not "
                 "identified. The difference from the file set below is mostly that label: by "
                 "value alone 4 of the 25 version lines are absent from the file set (14 of 27 "
                 "rows on xtrmp_item030, where a Device ID and a VIN (DevInfo) row also come "
                 "from the image), and the file set's ver.txt line is absent from the image. "
                 "Rows from the flash image against rows from the extracted file set: "
                 "xtrmp_item020 25 rows against 6, 25 not in the file set and 6 of the file "
                 "set not among them; xtrmp_item027 25 rows against 6, 25 not in the file set "
                 "and 6 of the file set not among them; xtrmp_item030 27 rows against 6, 27 "
                 "not in the file set and 6 of the file set not among them; xtrmp_item031 25 "
                 "rows against 6, 25 not in the file set and 6 of the file set not among them; "
                 "xtrmp_item081 7 rows against 7; xtrmp_item115 9 rows against 9.",
        "paths": (
            '*/var/ver.txt*',
            '*/var/fac/ver_*.txt*',
            '*/DevInfo/DevId*',
            '*/DevInfo/Ext/VIN*',
            '*/sysinfo/vifdata.dat*',
            '*/sysinfo/tcuid.dat*',
            '*/rr_db.dat*',
        ),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 6 "
                             "rows",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 6 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 6 "
                             "rows",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 6 rows",
            "xtrmp_item081_files": "2016 Chevrolet Cruze, OnStar Gen10, extracted file set | 7 rows",
            "xtrmp_item115": "2017 Buick Encore, OnStar Gen10 | 9 rows",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "info",
    },
    "gm_onstar_lg_route_destinations": {
        "name": "GM OnStar LG Gen9 - Route File Destinations",
        "description": "The address block of a downloaded route file: a position with the "
                       "house number and street name stored after it.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.3",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From obn/storage/ViamotoRoute.mem on generation 9, a binary file that starts "
                 "with the marker 0stR and a length. No description of the format was found "
                 "and only part of it is read: most of the file is packed data this module "
                 "does not decode. Files with identical content are read once and Identical "
                 "Files gives how many there were; an acquisition can list earlier copies of "
                 "the file as deleted, and those are read like the live one. Tested on four "
                 "generation 9 units read from their extracted file sets. One, a 2012 GMC "
                 "Acadia, held 31 such files with 11 distinct contents; the other three had "
                 "none. One of the 11 holds a route server error text and no route, and one is "
                 "shorter than the length it states, which is logged. Positions are two "
                 "big-endian 32-bit numbers in units of 1/6,000,000 degree, the unit the "
                 "module's own position records use, and a pair is accepted only when both "
                 "numbers are at least one degree from zero, so a route within a degree of the "
                 "equator or the prime meridian would not be read. The block is located by its "
                 "shape: a length byte, a position, the byte 0x01, then two strings each "
                 "stored as a 16-bit length and that many characters. The length byte counts "
                 "what follows it in the block plus seven more bytes, and a block is taken "
                 "only when that count holds. All ten route files held such a block and one "
                 "held two, giving 11 rows. They are eight distinct positions, and each of the "
                 "eight lies within 0.003 degree of a destination the Navigation Destinations "
                 "artifact reads from the navigation text log of the same unit, which is the "
                 "evidence that the block is the route's destination. Why one file holds two "
                 "blocks was not worked out. The file holds no time; the navigation log is "
                 "where a time for a destination can be found. A row records that the module "
                 "stored a route to that address. It does not establish that the vehicle "
                 "arrived there. The flash image itself can be the input, as a raw image: the "
                 "files are then read from the image's EFS partitions, where the route file is "
                 "under route, and from the deleted files the reader recovers, matched under "
                 "$Deleted. Source File then starts with the volume and names the $Deleted "
                 "folder for a deleted file. A row found in both a live and a deleted file is "
                 "listed once, under the file read first, which can be the deleted one. Rows "
                 "from the flash image against rows from the extracted file set: xtrmp_item027 "
                 "10 rows (9 with a deleted file as Source File) against 11, 0 not in the file "
                 "set and 1 of the file set not among them.",
        "paths": ('*/obn/storage/ViamotoRoute.mem*', '*/route/ViamotoRoute.mem*',
                  '*/$Deleted/*/ViamotoRoute.mem.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, no ViamotoRoute.mem in the extracted set",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 11 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, no ViamotoRoute.mem in the extracted set",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, no "
                             "ViamotoRoute.mem in the extracted set",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "map-pin",
    },
    "gm_onstar_lg_route_maneuvers": {
        "name": "GM OnStar LG Gen9 - Route File Maneuver Points",
        "description": "Positions with road names from a downloaded route file, in file order, "
                       "with the two numbers stored between each position and its name.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.2",
        "creation_date": "2026-10-09",
        "last_update_date": "2026-10-09",
        "requirements": "none",
        "category": "GM",
        "notes": "From obn/storage/ViamotoRoute.mem on generation 9, a binary file that starts "
                 "with the marker 0stR and a length. No description of the format was found "
                 "and only part of it is read: most of the file is packed data this module "
                 "does not decode. Files with identical content are read once and Identical "
                 "Files gives how many there were; an acquisition can list earlier copies of "
                 "the file as deleted, and those are read like the live one. Tested on four "
                 "generation 9 units read from their extracted file sets. One, a 2012 GMC "
                 "Acadia, held 31 such files with 11 distinct contents; the other three had "
                 "none. One of the 11 holds a route server error text and no route, and one is "
                 "shorter than the length it states, which is logged. Positions are two "
                 "big-endian 32-bit numbers in units of 1/6,000,000 degree, the unit the "
                 "module's own position records use, and a pair is accepted only when both "
                 "numbers are at least one degree from zero, so a route within a degree of the "
                 "equator or the prime meridian would not be read. A point is located by its "
                 "shape: two zero bytes, a position, two 32-bit numbers, two zero bytes, then "
                 "a name stored as a 16-bit length and that many characters. The ten route "
                 "files gave 331 rows, from 12 to 56 a file. On nine files the points of one "
                 "file stay within 0.4 degree of longitude of each other. The tenth is the "
                 "file that is cut short; its 18 points include one that is 4.8 degrees from "
                 "the point before it, which may be a real distant point or a misread, and it "
                 "is reported as found. First Number and Second Number are the two values "
                 "between the position and the name, as stored; they ran from 0 to 55,675 and "
                 "from 0 to 2,541, and what they measure is not established. The name is the "
                 "text stored with the point, a road name on the rows examined. Nine of the "
                 "eleven address blocks in the same files lie inside the area their file's "
                 "points cover. The road name table and the instruction text at the end of the "
                 "file are not read. A row records that the route the module stored passes "
                 "that point. It does not establish that the vehicle drove it. The flash image "
                 "itself can be the input, as a raw image: the files are then read from the "
                 "image's EFS partitions, where the route file is under route, and from the "
                 "deleted files the reader recovers, matched under $Deleted. Source File then "
                 "starts with the volume and names the $Deleted folder for a deleted file. A "
                 "row found in both a live and a deleted file is listed once, under the file "
                 "read first, which can be the deleted one. Rows from the flash image against "
                 "rows from the extracted file set: xtrmp_item027 328 rows (301 with a deleted "
                 "file as Source File) against 331, 0 not in the file set and 3 of the file "
                 "set not among them.",
        "paths": ('*/obn/storage/ViamotoRoute.mem*', '*/route/ViamotoRoute.mem*',
                  '*/$Deleted/*/ViamotoRoute.mem.deleted-*'),
        "sample_data": {
            "xtrmp_item020_files": "2012 Chevrolet Cruze LT, OnStar Gen9, extracted file set | 0 "
                             "rows, no ViamotoRoute.mem in the extracted set",
            "xtrmp_item027_files": "2012 GMC Acadia, OnStar Gen9, extracted file set | 331 rows",
            "xtrmp_item030_files": "2014 GMC Sierra 1500 SLE, OnStar Gen9, extracted file set | 0 "
                             "rows, no ViamotoRoute.mem in the extracted set",
            "xtrmp_item031_files": "2011 Buick Enclave, OnStar Gen9, extracted file set | 0 rows, no "
                             "ViamotoRoute.mem in the extracted set",
        },
        "output_types": ['html', 'tsv', 'lava'],
        "artifact_icon": "navigation",
    },
    "gm_onstar_lg_wifi_hotspot": {
        "name": "GM OnStar LG Gen10 - Wi-Fi Hotspot Configuration",
        "description": "The network name, passphrase and security settings in the "
                       "telematics module's hostapd access point configuration file, "
                       "var/hostapd.conf.",
        "author": "@AlexisBrignoni, Claude",
        "version": "0.1",
        "creation_date": "2026-11-20",
        "last_update_date": "2026-11-20",
        "requirements": "none",
        "category": "GM",
        "notes": "From var/hostapd.conf, a text file of key=value lines. Its ten keys are "
                 "hostapd settings, and a hostapd 0.6.10 program is in the same firmware image. "
                 "The firmware step that passes this file to hostapd was not found. Run on two "
                 "generation 10 units, a 2016 Chevrolet Cruze and a 2017 Buick Encore, each "
                 "with its flash image as raw input: 1 row each, from a file of 195 and 188 "
                 "bytes in an EFS partition. The Encore's image sits inside its extraction zip "
                 "and is not read when the zip is the input. SSID, Passphrase, Channel, WPA, "
                 "Key Management and Pairwise Ciphers are the values of ssid, wpa_passphrase, "
                 "channel, wpa, wpa_key_mgmt and wpa_pairwise, as stored. When a key repeats, "
                 "the last line is shown and the earlier ones go to Other Settings, which "
                 "holds every other key=value line. Comment lines and lines without an equals "
                 "sign are not shown. Neither tested file had a repeated key, a comment or "
                 "such a line. A file with no ssid line, or holding NUL bytes, is logged and "
                 "not read. That path is unexercised. The Cruze's file carries no time of its "
                 "own and the flash reader lists its date as 1970-01-01, so this artifact "
                 "gives no time for the configuration and adds nothing to the timeline. "
                 "Whether the SSID and passphrase were set at the factory or by a user is not "
                 "established. On the Cruze the same two values also occur in aldl_work.dat "
                 "and aldl_backup.dat in the same image, which this module does not decode. "
                 "The file records a configuration. It does not show that the hotspot was "
                 "turned on or that any device joined it. The path is not specific to this "
                 "module, so a var/hostapd.conf from another kind of unit would also be listed "
                 "here. Identical copies are read once and Times Found gives how many there "
                 "were. Deleted copies under $Deleted are matched but none was present on the "
                 "Cruze, so that path is unexercised.",
        "paths": ('*/var/hostapd.conf', '*/$Deleted/*/hostapd.conf.deleted-*'),
        "sample_data": {
            "xtrmp_item020": "2012 Chevrolet Cruze LT, OnStar Gen9, raw flash image | 0 rows, no "
                             "hostapd.conf in the image's listing",
            "xtrmp_item027": "2012 GMC Acadia, OnStar Gen9, raw flash image | 0 rows, no "
                             "hostapd.conf in the image's listing",
            "xtrmp_item030": "2014 GMC Sierra 1500 SLE, OnStar Gen9, raw flash image | 0 rows, no "
                             "hostapd.conf in the image's listing",
            "xtrmp_item031": "2011 Buick Enclave, OnStar Gen9, raw flash image | 0 rows, no "
                             "hostapd.conf in the image's listing",
            "xtrmp_item081": "2016 Chevrolet Cruze, OnStar Gen10, raw flash image | 1 row",
            "xtrmp_item115_raw": "2017 Buick Encore, OnStar Gen10, flash image inside the zip, run as "
                             "raw input | 1 row. The zip as input gives 0 rows",
        },
        "output_types": ["html", "tsv", "lava"],
        "artifact_icon": "wifi",
    },
}

_BT_FILE_SIZE = 323
_BT_SLOTS = 5
_BT_SLOT_SIZE = 60
_PB_FIELD_NAMES = ('Last Name', 'First Name', 'Home Number', 'Work Number',
                   'Mobile Number', 'Other Number')
_HEX_BYTES = re.compile(r'(?:[0-9A-Fa-f]{2} )*[0-9A-Fa-f]{2}')
_SECTION = re.compile(r'\[(.+)\]')
_POWER_LINE = re.compile(r'([A-Z][a-z]{2} [A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d \d{4}),'
                         r'(-?\d+),(-?\d+)')
# Sections and keys of the generation 10 text files worth a row when they hold a value.
_STORED_KEYS = (
    ('RedialNum', 'PhoneNumber'), ('RecallNum', 'PhoneNumber'),
    ('NameTagList', 'NumOfNametag'), ('DestinationList', 'NumOfDestination'),
    ('IMSAPNLockOutInfo', 'LockOutCounter'),
    ('NAD', 'MDN'), ('NAD', 'MIN'), ('OBNDestContext', 'Latitude'),
    ('OBNDestContext', 'Longitude'), ('OBNDestContext', 'StreetNumber'),
    ('OBNDestContext', 'StreetText'), ('OBNDestContext', 'CrossStreetText'),
    ('OBNDestContext', 'POIText'), ('OBNRecentDestList', 'TotalDestListNum'),
    ('PacketInfo', 'DestLatitude'), ('PacketInfo', 'DestLongitude'),
    ('PacketInfo', 'DestURI'), ('TheftRecord', 'TheftActive'),
    ('OTUBMgmnt', 'ExpireYear'), ('OTUBMgmnt', 'ExpireMonth'),
    ('OTUBMgmnt', 'ExpireDay'), ('OTUBMgmnt', 'TotalUnits'),
    ('DEAMgmnt', 'Name'), ('DEAMgmnt', 'PhoneNum'), ('DEAMgmnt', 'Address'),
    ('DEAMgmnt', 'StreetName'), ('DEAMgmnt', 'CityName'), ('DEAMgmnt', 'State'),
)
# Numbered sections reported whole when present; none held rows on the tested units.
_LIST_SECTIONS = re.compile(r'^(OBNRecentDestList|NameTagList|DestinationList)\d+')


def _regular_files(context):
    return sorted({str(f) for f in context.get_files_found() if not os.path.isdir(str(f))})


def _read(path):
    try:
        with open(path, 'rb') as handle:
            return handle.read()
    except OSError:
        return b''


def _base_name(path):
    """The file name without the '(Deleted)' and '(CopyN)' marks an acquisition adds."""
    name = re.sub(r'\.deleted-\d{6}$', '', os.path.basename(path))
    return re.sub(r'\((?:Deleted|Copy\d+)\)', '', name)


def _distinct(paths):
    """(path, data, copies) for each distinct content among paths, in path order."""
    seen = {}
    for path in paths:
        data = _read(path)
        if not data:
            continue
        if data in seen:
            seen[data][1] += 1
        else:
            seen[data] = [path, 1]
    return [(path, data, copies) for data, (path, copies) in seen.items()]


def _address(raw):
    return ':'.join(f'{byte:02x}' for byte in raw)


# ---------------------------------------------------------------------------
# Generation 9: Bluetooth slots and phonebooks
# ---------------------------------------------------------------------------

def _parse_bt(data):
    """Slots of a BT.dat as (slot, device number, name, address), or None if unframed.

    The file is 323 bytes: an 8-byte header, five 60-byte slots and a '<SysInfo' tag.
    A slot stores the address as a four-byte lower part, a one-byte upper part and a
    two-byte non-significant part, big-endian, followed by a two-byte device number and
    the name.
    """
    tag_offset = 8 + _BT_SLOTS * _BT_SLOT_SIZE
    if len(data) != _BT_FILE_SIZE or not data[tag_offset:].startswith(b'<SysInfo'):
        return None
    slots = []
    for slot in range(_BT_SLOTS):
        record = data[8 + slot * _BT_SLOT_SIZE:8 + (slot + 1) * _BT_SLOT_SIZE]
        name = record[22:52].split(b'\x00', 1)[0].decode('utf-8', 'replace')
        number = struct.unpack('>H', record[20:22])[0]
        if not name and not number:
            continue
        address = record[18:20] + record[16:17] + record[13:16]
        slots.append((slot, number, name, _address(address)))
    return slots


@artifact_processor
def gm_onstar_lg_bt_devices(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'BT.dat']
    for file_found, data, copies in _distinct(files):
        slots = _parse_bt(data)
        if slots is None:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} does not have the '
                    'Bluetooth slot layout, not read')
            continue
        source_paths.append(file_found)
        for slot, number, name, address in slots:
            data_list.append((number, name, address, slot, copies,
                              context.get_relative_path(file_found)))

    data_headers = ('Device Number', 'Device Name', 'Bluetooth Address', 'Slot',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


def _parse_pb(data):
    """(address, records) from a GMPB phonebook, or None when the framing does not hold.

    After a 16-byte header the file lists its fields (an id byte and a NUL-terminated
    name each), then records: a length byte followed by (field id, length, value)
    triples that must fill the record exactly.
    """
    if len(data) < 17 or data[:4] != b'GMPB':
        return None
    address = _address(data[6:12])
    offset = 17
    fields = {}
    try:
        for _ in range(data[16]):
            field_id = data[offset]
            end = data.index(b'\x00', offset + 1)
            fields[field_id] = data[offset + 1:end].decode('utf-8', 'replace')
            offset = end + 1
    except (IndexError, ValueError):
        return None
    if not fields:
        return None
    records = []
    while offset < len(data):
        length = data[offset]
        body = data[offset + 1:offset + 1 + length]
        if not length or len(body) != length:
            return None
        pos = 0
        record = {}
        while pos < length:
            if pos + 2 > length:
                return None
            field_id, size = body[pos], body[pos + 1]
            if field_id not in fields or pos + 2 + size > length:
                return None
            record.setdefault(fields[field_id], []).append(body[pos + 2:pos + 2 + size])
            pos += 2 + size
        records.append(record)
        offset += 1 + length
    return address, records


def _field(record, name):
    values = record.get(name, [])
    return '; '.join(value.decode('utf-8', 'replace') for value in values)


@artifact_processor
def gm_onstar_lg_phonebook(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context)
             if re.fullmatch(r'phone\d+\.pb', _base_name(f))]
    for file_found, data, copies in _distinct(files):
        parsed = _parse_pb(data)
        if parsed is None:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} does not have the GMPB '
                    'framing, not read')
            continue
        source_paths.append(file_found)
        address, records = parsed
        number = int(re.search(r'phone(\d+)\.pb', _base_name(file_found)).group(1))
        for position, record in enumerate(records, start=1):
            data_list.append((number, address) + tuple(
                _field(record, name) for name in _PB_FIELD_NAMES) + (
                    position, copies, context.get_relative_path(file_found)))

    data_headers = ('Device Number', 'Handset Address', 'Last Name', 'First Name',
                    'Home Number', 'Work Number', 'Mobile Number', 'Other Number',
                    'Record Number',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


# ---------------------------------------------------------------------------
# Generation 10: sectioned text files
# ---------------------------------------------------------------------------

def _documents(data):
    """Every sectioned document inside a file, as (offset, {section: {key: value}}).

    A generation 10 state file is CRLF text that opens with a [*] section holding
    TimeStamp and Version and ends at a 0x1A byte. The extraction also holds 65,535-byte
    copies in which several such documents, of this file or another, follow one another
    after unrelated bytes. Each document is found by its [*] opening line and read up to
    its end byte or the next opening line; text with no TimeStamp is not a document.
    The module's raw flash image holds the same documents with no file system around
    them, including ones the file system has released, and is read the same way.
    """
    starts = [match.start() for match in re.finditer(rb'\[\*\]\r\n', data)]
    documents = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(data)
        chunk = data[start:end]
        stop = chunk.find(b'\x1a')
        if stop != -1:
            chunk = chunk[:stop]
        sections = {}
        name = None
        for line in chunk.decode('latin-1').split('\r\n'):
            match = _SECTION.fullmatch(line)
            if match:
                name = match.group(1)
                sections.setdefault(name, {})
            elif name is not None and '=' in line:
                key, value = line.split('=', 1)
                sections[name][key] = value
        if 'TimeStamp' in sections.get('*', {}):
            documents.append((start, sections))
    return documents


def _parse_sections(data):
    """The document a file opens with, or None when it does not open with one."""
    documents = _documents(data)
    if documents and documents[0][0] == 0:
        return documents[0][1]
    return None


def _save_time(sections):
    """The [*] TimeStamp ('MM-DD-YY HH:MM:SS') as 'YYYY-MM-DD HH:MM:SS', or ''."""
    try:
        return datetime.strptime(sections['*']['TimeStamp'].strip(),
                                 '%m-%d-%y %H:%M:%S').strftime('%Y-%m-%d %H:%M:%S')
    except (KeyError, ValueError):
        return ''


def _hex_value(text):
    if _HEX_BYTES.fullmatch(text or ''):
        return bytes.fromhex(text.replace(' ', ''))
    return None


def _number(text, fmt):
    raw = _hex_value(text)
    if raw is None or len(raw) != struct.calcsize(fmt):
        return None
    return struct.unpack(fmt, raw)[0]


def _sectioned_files(context):
    """(file, data) for every distinct .dat file and flash image."""
    files = [f for f in _regular_files(context)
             if _base_name(f).endswith('.dat') or _base_name(f) == 'NORimage.bin']
    for file_found, data, _copies in _distinct(files):
        yield file_found, data


def _sectioned_documents(context):
    """(file, offset, sections) for every document in every distinct .dat file."""
    for file_found, data in _sectioned_files(context):
        for offset, sections in _documents(data):
            yield file_found, offset, sections


def _document_spans(data):
    """(start, end) of each document _documents reads: its [*] line to its end byte."""
    starts = [match.start() for match in re.finditer(rb'\[\*\]\r\n', data)]
    spans = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(data)
        stop = data.find(b'\x1a', start, end)
        spans.append((start, stop if stop != -1 else end))
    return spans


# A run of key=value lines that starts a line. A [section] line has no '=' and ends a run.
_KEY_RUN = re.compile(rb'(?:(?<=\n)|^)(?:[A-Za-z_][A-Za-z0-9_]*=[^\r\n\x1a]*(?:\r\n|$))+')
_GPS_HEADER = re.compile(rb'\[(GPSRegularReport\d+)\]\r\n$')


def _gps_fragments(data):
    """GPS report key runs outside every document, as (offset, section, {key: value}).

    These are reports whose document opening was overwritten, so _documents never sees
    them. A run counts as a report only when it holds lat, lon and gps_tow. Section is the
    GPSRegularReport header on the line before the run when that line survives, else ''.
    """
    spans = _document_spans(data)
    starts = [start for start, _end in spans]
    fragments = []
    for match in _KEY_RUN.finditer(data):
        offset = match.start()
        index = bisect.bisect_right(starts, offset) - 1
        if index >= 0 and offset < spans[index][1]:
            continue
        values = {}
        for line in match.group(0).decode('latin-1').split('\r\n'):
            if '=' in line:
                key, value = line.split('=', 1)
                values[key] = value
        if not {'lat', 'lon', 'gps_tow'} <= values.keys():
            continue
        header = _GPS_HEADER.search(data[max(0, offset - 64):offset])
        section = header.group(1).decode('ascii') if header else ''
        fragments.append((offset, section, values))
    return fragments


def _gps_row(values):
    """The report's row values, or None when it holds no position."""
    latitude = _number(values.get('lat'), '<d')
    longitude = _number(values.get('lon'), '<d')
    if latitude is None or longitude is None or not (latitude or longitude):
        return None
    seconds = _number(values.get('utc_sec'), '<f')
    try:
        stamp = datetime(int(values['utc_year']), int(values['utc_month']),
                         int(values['utc_day']), int(values['utc_hour']),
                         int(values['utc_min']),
                         int(seconds or 0)).strftime('%Y-%m-%d %H:%M:%S')
    except (KeyError, ValueError, OverflowError):
        stamp = ''
    return (stamp, round(latitude / 1e7, 7), round(longitude / 1e7, 7),
            values.get('elevation', ''), _number(values.get('sog'), '<f'),
            _number(values.get('cog'), '<f'), _number(values.get('hdop'), '<f'),
            values.get('sv_used_cnt', ''), values.get('gps_week', ''),
            values.get('gps_tow', ''))


def _report_identity(row):
    """Time, position, GPS week and time of week: what a fragment shares with its report."""
    return row[0], row[1], row[2], row[8], row[9]


@artifact_processor
def gm_onstar_lg_gps_reports(context):
    rows = {}
    identities = {}
    source_paths = []

    def add(row, file_found, read_from, section, offset):
        # A document row merges only with an identical row, as before. A fragment can be
        # missing keys a full copy holds, so it merges with any report of the same identity.
        if read_from == 'Document':
            key = row if row in rows else None
        else:
            key = identities.get(_report_identity(row))
        if key is not None:
            rows[key][0] += 1
            return
        rows[row] = [1, read_from, section, offset, file_found]
        identities.setdefault(_report_identity(row), row)
        if file_found not in source_paths:
            source_paths.append(file_found)

    for file_found, offset, sections in _sectioned_documents(context):
        for section, values in sections.items():
            if not re.fullmatch(r'GPSRegularReport\d+', section):
                continue
            row = _gps_row(values)
            if row is not None:
                add(row, file_found, 'Document', section, offset)
    for file_found, data in _sectioned_files(context):
        for offset, section, values in _gps_fragments(data):
            row = _gps_row(values)
            if row is not None:
                add(row, file_found, 'Fragment', section, offset)

    data_list = [row + tuple(found[:4]) + (context.get_relative_path(found[4]),)
                 for row, found in rows.items()]
    data_list.sort(key=lambda row: row[0], reverse=True)

    data_headers = (('Timestamp', 'datetime'), 'Latitude', 'Longitude',
                    'Elevation (as stored)', 'Speed Over Ground (as stored)',
                    'Course Over Ground (as stored)', 'HDOP (as stored)', 'Satellites Used',
                    'GPS Week', 'GPS Time Of Week (as stored)', 'Times Found',
                    'Read From', 'Section', 'Offset', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


def _display(value):
    """A stored value for display: hex byte strings become text when they are text."""
    raw = _hex_value(value)
    if raw is None or ' ' not in value:
        return value.strip()
    stripped = raw.rstrip(b'\x00')
    if not stripped:
        return ''
    try:
        text = stripped.decode('ascii')
    except UnicodeDecodeError:
        return value
    return text if text.isprintable() else value


_DTC_SECTION = re.compile(r'DTCData\d+')
_DTC_FIELDS = ('index', 'code', 'symptom', 'state')


@artifact_processor
def gm_onstar_lg_trouble_codes(context):
    found = {}
    source_paths = []
    seen = set()
    for file_found, offset, sections in _sectioned_documents(context):
        # the same document can be found more than once: in a file and in the image
        # that holds the file, or in several deleted copies
        identity = repr(sorted((name, sorted(values.items()))
                               for name, values in sections.items()))
        if identity in seen:
            continue
        seen.add(identity)
        saved = _save_time(sections)
        for name, values in sections.items():
            if not _DTC_SECTION.fullmatch(name):
                continue
            key = tuple(values.get(field, '') for field in _DTC_FIELDS)
            # a section cut short, or with other bytes in it, is not an entry
            if not all(value.isascii() and value.isdigit() for value in key):
                continue
            entry = found.get(key)
            if entry is None:
                entry = found[key] = ['', '', 0, offset, file_found]
                if file_found not in source_paths:
                    source_paths.append(file_found)
            # a document stamped 1970 was saved with no clock set: it is counted, and
            # left out of the first and last times
            if saved and not saved.startswith('1970'):
                entry[0] = min(entry[0], saved) if entry[0] else saved
                entry[1] = max(entry[1], saved)
            entry[2] += 1

    def as_hex(text):
        return f'{int(text):04X}'

    data_list = [(first, last, index, code, as_hex(code), symptom, state, count, offset,
                  context.get_relative_path(path))
                 for (index, code, symptom, state), (first, last, count, offset, path)
                 in sorted(found.items(), key=lambda item: (item[1][0], item[0]))]

    data_headers = (('First Document TimeStamp', 'datetime'),
                    ('Last Document TimeStamp', 'datetime'), 'index (as stored)',
                    'code (as stored)', 'Code In Hexadecimal', 'symptom (as stored)',
                    'state (as stored)', 'Documents', 'Document Offset', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def gm_onstar_lg_stored_values(context):
    rows = {}
    source_paths = []
    for file_found, offset, sections in _sectioned_documents(context):
        found = []
        for section, key in _STORED_KEYS:
            value = _display(sections.get(section, {}).get(key, ''))
            if value and value not in ('0', '-1'):
                found.append((section, key, value))
        for section, values in sections.items():
            if _LIST_SECTIONS.match(section):
                found.extend((section, key, _display(value))
                             for key, value in values.items() if _display(value))
        for section, key, value in found:
            row = (_save_time(sections), section, key, value)
            if row in rows:
                rows[row][0] += 1
            else:
                rows[row] = [1, file_found, offset]
                if file_found not in source_paths:
                    source_paths.append(file_found)
    data_list = [row + (found[0], found[2], context.get_relative_path(found[1]))
                 for row, found in rows.items()]

    data_headers = (('Document Save Time', 'datetime'), 'Section', 'Key', 'Value',
                    'Times Found', 'Document Offset', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


# ---------------------------------------------------------------------------
# Generation 9: navigation position records and flight log
# ---------------------------------------------------------------------------

_GPS_RECORD = struct.Struct('>iiBBHHHBBBB')
_COORDINATE_UNITS = 6000000.0
_FLIGHT_LINE = re.compile(r'(\d{4})-(\d\d)-(\d\d):(\d\d)\.(\d\d)\.(\d\d)\.(\d{3}):([^\n]*)')
_FLIGHT_DEST = re.compile(r'^Dest lat (-?\d+) lon (-?\d+) \((-?[\d.]+),(-?[\d.]+)\)')
_FLIGHT_PROMPT = re.compile(r'^VIAMOTOSendHMIData audio (\d+) ([\d:]+) (.*?) street :(.*?) '
                            r'distance (.*)$')


def _gps_records(data):
    """Rows of an obn/storage/gps file, or None when it is not that layout.

    The file is a run of 20-byte big-endian records: latitude and longitude as integers
    of 1/6,000,000 degree, month, day, year, a speed value, a heading value, then hour,
    minute, second and one more byte. A record whose date fields are not a real date is
    left out, and the file is refused when more than half of them are.
    """
    if not data or len(data) % _GPS_RECORD.size:
        return None
    rows = []
    invalid = 0
    for offset in range(0, len(data), _GPS_RECORD.size):
        (latitude, longitude, month, day, year, speed, heading, hour, minute, second,
         _last) = _GPS_RECORD.unpack_from(data, offset)
        try:
            stamp = datetime(year, month, day, hour, minute, second)
        except ValueError:
            invalid += 1
            continue
        if not 2000 <= year <= 2100 or not (latitude or longitude):
            invalid += 1
            continue
        rows.append((stamp.strftime('%Y-%m-%d %H:%M:%S'),
                     round(latitude / _COORDINATE_UNITS, 7),
                     round(longitude / _COORDINATE_UNITS, 7),
                     round(speed * 0.0036, 1), heading >> 7, heading & 0x7f,
                     offset // _GPS_RECORD.size + 1))
    if invalid * 2 > len(data) // _GPS_RECORD.size:
        return None
    return rows


@artifact_processor
def gm_onstar_lg_gps_track(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'gps']
    for file_found, data, copies in _distinct(files):
        rows = _gps_records(data)
        if rows is None:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} does not have the '
                    'position record layout, not read')
            continue
        if rows:
            source_paths.append(file_found)
        for row in rows:
            data_list.append(row + (copies, context.get_relative_path(file_found)))

    data_headers = (('Timestamp', 'datetime'), 'Latitude', 'Longitude', 'Speed (km/h)',
                    'Heading (degrees)', 'Low Heading Bits (as stored)', 'Record Number',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


# ---------------------------------------------------------------------------
# Generation 9: the ten GPS fix slots of var/sysinfo/gps.dat
# ---------------------------------------------------------------------------

_FIX_FILE_SIZE = 831
_FIX_TAG_OFFSET = 816
_FIX_TAG = b'<SysInfo1.00>\x00'
_FIX_FIRST_SLOT = 8
_FIX_SLOTS = 10
_FIX_SLOT_SIZE = 80
# From slot offset 4: year, month, day, hour, minute, two bytes not read, seconds (float).
_FIX_TIME = struct.Struct('>HBBBBHf')
_FIX_POSITION = struct.Struct('>dd')
_FIX_SCALE = 10000000.0
_GPS_EPOCH = datetime(1980, 1, 6, tzinfo=timezone.utc)
# GPS time minus UTC and the UTC date it took effect, newest first (IERS Bulletin C).
_GPS_UTC_OFFSETS = ((datetime(2017, 1, 1, tzinfo=timezone.utc), 18),
                    (datetime(2015, 7, 1, tzinfo=timezone.utc), 17),
                    (datetime(2012, 7, 1, tzinfo=timezone.utc), 16),
                    (datetime(2009, 1, 1, tzinfo=timezone.utc), 15),
                    (datetime(2006, 1, 1, tzinfo=timezone.utc), 14),
                    (datetime(1999, 1, 1, tzinfo=timezone.utc), 13))


def _gps_to_utc(week, tow_ms):
    """(UTC time, leap seconds applied) for a GPS week and time of week, or (None, None)."""
    gps_time = _GPS_EPOCH + timedelta(weeks=week, milliseconds=tow_ms)
    for start, offset in _GPS_UTC_OFFSETS:
        if gps_time - timedelta(seconds=offset) >= start:
            return gps_time - timedelta(seconds=offset), offset
    return None, None


def _gen9_fix_slot(data, slot):
    """One slot of a generation 9 gps.dat as a tuple, or None when it does not hold a fix."""
    base = _FIX_FIRST_SLOT + slot * _FIX_SLOT_SIZE
    year, month, day, hour, minute, _unread, seconds = _FIX_TIME.unpack_from(data, base + 4)
    latitude, longitude = _FIX_POSITION.unpack_from(data, base + 16)
    week = struct.unpack_from('>H', data, base + 60)[0]
    tow_ms = struct.unpack_from('>I', data, base + 64)[0]
    if not (2000 <= year <= 2100 and math.isfinite(seconds) and 0 <= seconds < 61):
        return None
    try:
        stored = (datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
                  + timedelta(milliseconds=round(seconds * 1000)))
    except ValueError:
        return None
    if not (math.isfinite(latitude) and math.isfinite(longitude)):
        return None
    if abs(latitude) > 90 * _FIX_SCALE or abs(longitude) > 180 * _FIX_SCALE:
        return None
    if not (latitude or longitude) or not 1024 <= week <= 4095 or tow_ms >= 604800000:
        return None
    utc, offset = _gps_to_utc(week, tow_ms)
    if utc is None:
        return None
    return (slot + 1, stored, utc, offset, round(latitude / _FIX_SCALE, 7),
            round(longitude / _FIX_SCALE, 7), week, tow_ms, data[base + 56])


def _gen9_fixes(data):
    """(fixes, slots left out) of a generation 9 gps.dat, or None when it is not that layout."""
    if len(data) != _FIX_FILE_SIZE:
        return None
    if data[_FIX_TAG_OFFSET:_FIX_TAG_OFFSET + len(_FIX_TAG)] != _FIX_TAG:
        return None
    fixes = []
    for slot in range(_FIX_SLOTS):
        fix = _gen9_fix_slot(data, slot)
        if fix is not None:
            fixes.append(fix)
    return fixes, _FIX_SLOTS - len(fixes)


@artifact_processor
def gm_onstar_lg_gen9_gps_fixes(context):
    found = {}
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'gps.dat']
    for file_found, data, copies in _distinct(files):
        if data.startswith(b'[*]'):
            continue  # a generation 10 text gps.dat, read by the GPS Reports artifact
        parsed = _gen9_fixes(data)
        if parsed is None:
            if b'<SysInfo' in data[-32:]:
                logfunc(f'GM OnStar LG: {os.path.basename(file_found)} ({len(data)} bytes) '
                        'is not the generation 9 gps.dat layout this reader knows, not read')
            continue
        fixes, left_out = parsed
        if left_out:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)}: {left_out} of '
                    f'{_FIX_SLOTS} slots did not hold a fix and were left out')
        if fixes:
            source_paths.append(file_found)
        for fix in fixes:
            key = (fix[6], fix[7], fix[4], fix[5])
            if key in found:
                found[key][1] += copies
            else:
                found[key] = [fix + (file_found,), copies]

    data_list = []
    for fix, times_found in sorted(found.values(), key=lambda item: item[0][2]):
        (slot, stored, utc, offset, latitude, longitude, week, tow_ms, byte_56,
         file_found) = fix
        gps_minus_stored = round((utc + timedelta(seconds=offset) - stored).total_seconds(), 2)
        data_list.append((utc, stored, gps_minus_stored, latitude, longitude, week, tow_ms,
                          byte_56, slot, times_found, context.get_relative_path(file_found)))

    data_headers = (('Timestamp', 'datetime'), ('Stored Date and Time', 'datetime'),
                    ('GPS Time Minus Stored Time (s)', 'number'), ('Latitude', 'latitude'),
                    ('Longitude', 'longitude'), ('GPS Week', 'number'),
                    ('GPS Time of Week (ms)', 'number'), ('Byte 56 (as stored)', 'number'),
                    ('Slot', 'number'), ('Times Found', 'number'), 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


_HOTSPOT_COLUMNS = ('ssid', 'wpa_passphrase', 'channel', 'wpa', 'wpa_key_mgmt', 'wpa_pairwise')


def _hostapd_row(data):
    """The shown settings plus every other line, or None when this is not a hostapd config."""
    if b'\x00' in data:
        return None
    settings = []
    for line in data.decode('utf-8', 'backslashreplace').split('\n'):
        if line and not line.startswith('#') and '=' in line:
            settings.append(tuple(line.split('=', 1)))
    last = {key: index for index, (key, _) in enumerate(settings)}
    if 'ssid' not in last:
        return None
    shown = tuple(settings[last[key]][1] if key in last else '' for key in _HOTSPOT_COLUMNS)
    kept = {last[key] for key in _HOTSPOT_COLUMNS if key in last}
    other = '; '.join(f'{key}={value}' for index, (key, value) in enumerate(settings)
                      if index not in kept)
    return shown + (other,)


@artifact_processor
def gm_onstar_lg_wifi_hotspot(context):
    data_list = []
    source_paths = []
    for file_found, data, copies in _distinct(_regular_files(context)):
        row = _hostapd_row(data)
        if row is None:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} ({len(data)} bytes) is not a '
                    'hostapd configuration with an ssid line, not read')
            continue
        data_list.append(row + (copies,))
        source_paths.append(file_found)

    data_headers = ('SSID', 'Passphrase', 'Channel', 'WPA', 'Key Management', 'Pairwise Ciphers',
                    'Other Settings', ('Times Found', 'number'))
    return data_headers, data_list, '\n'.join(source_paths)


def _flight_lines(data):
    for match in _FLIGHT_LINE.finditer(data.decode('latin-1')):
        year, month, day, hour, minute, second = (int(v) for v in match.groups()[:6])
        try:
            stamp = datetime(year, month, day, hour, minute,
                             second).strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
        yield stamp, match.group(8).rstrip('\r')


@artifact_processor
def gm_onstar_lg_nav_destinations(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'flight']
    for file_found, data, copies in _distinct(files):
        found = False
        for stamp, text in _flight_lines(data):
            match = _FLIGHT_DEST.match(text)
            if not match:
                continue
            found = True
            data_list.append((stamp, float(match.group(3)), float(match.group(4)),
                              int(match.group(1)), int(match.group(2)), copies,
                              context.get_relative_path(file_found)))
        if found:
            source_paths.append(file_found)
    data_list.sort(key=lambda row: row[0])

    data_headers = (('Timestamp', 'datetime'), 'Latitude', 'Longitude',
                    'Latitude (as stored)', 'Longitude (as stored)', 'Identical Files',
                    'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


_FLIGHT_CLIPS = re.compile(r'^Dyn Clips,(.*)$')
_FLIGHT_CLIP = re.compile(r'(\d+)=([^,]*)')


@artifact_processor
def gm_onstar_lg_nav_clip_names(context):
    data_list = []
    source_paths = []
    seen = set()
    files = [f for f in _regular_files(context) if _base_name(f) == 'flight']
    for file_found, data, copies in _distinct(files):
        found = False
        for stamp, text in _flight_lines(data):
            match = _FLIGHT_CLIPS.match(text)
            if not match:
                continue
            for position, (number, name) in enumerate(_FLIGHT_CLIP.findall(match.group(1)), 1):
                row = (stamp, position, number, name.replace('%20', ' '))
                # a line kept in two versions of the log is one line
                if row in seen:
                    continue
                seen.add(row)
                found = True
                data_list.append(row + (copies, context.get_relative_path(file_found)))
        if found:
            source_paths.append(file_found)
    data_list.sort(key=lambda row: (row[0], row[1]))

    data_headers = (('Line Time', 'datetime'), 'Position In Line', 'Clip Number', 'Clip Text',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def gm_onstar_lg_nav_guidance(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'flight']
    for file_found, data, copies in _distinct(files):
        found = False
        for stamp, text in _flight_lines(data):
            match = _FLIGHT_PROMPT.match(text)
            if not match:
                continue
            found = True
            street = match.group(4).replace('%20', ' ')
            data_list.append((stamp, match.group(3), street, match.group(5).strip(),
                              copies, context.get_relative_path(file_found)))
        if found:
            source_paths.append(file_found)
    data_list.sort(key=lambda row: row[0])

    data_headers = (('Prompt Time', 'datetime'), 'Maneuver', 'Street', 'Distance Text',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)

# ---------------------------------------------------------------------------
# Generation 9: the phone state file
# ---------------------------------------------------------------------------

_PHONE_FILE_SIZE = 38295
_PHONE_TAG_OFFSET = 38280
_PHONE_TAG = b'<SysInfo1.00>'
_PHONE_SINGLE_OFFSET = 2468
_PHONE_LIST_OFFSET = 2514
_PHONE_LIST_ENTRIES = 20
_PHONE_ENTRY_SIZE = 40
_DIAL_TEXT = re.compile(r'[0-9+*#]{1,32}')


def _phone_text(data, offset):
    text = data[offset:offset + 32].split(b'\x00', 1)[0].decode('latin-1')
    return text if _DIAL_TEXT.fullmatch(text) else ''


def _phone_numbers(data):
    """(field, position, number) rows of a generation 9 phone.dat, or None for another layout.

    The file is a fixed binary structure with no internal framing, so the layout is
    taken only for the one size and version tag it was worked out on. A field is
    reported only when it holds nothing but dialling characters up to its first NUL.
    """
    if len(data) != _PHONE_FILE_SIZE or \
            data[_PHONE_TAG_OFFSET:_PHONE_TAG_OFFSET + len(_PHONE_TAG)] != _PHONE_TAG:
        return None
    rows = []
    single = _phone_text(data, _PHONE_SINGLE_OFFSET)
    if single:
        rows.append(('Single number field', 1, single))
    for index in range(_PHONE_LIST_ENTRIES):
        number = _phone_text(data, _PHONE_LIST_OFFSET + _PHONE_ENTRY_SIZE * index)
        if number:
            rows.append(('Number list', index + 1, number))
    return rows


@artifact_processor
def gm_onstar_lg_embedded_phone_numbers(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'phone.dat']
    for file_found, data, copies in _distinct(files):
        if data.startswith(b'[*]\r\n'):
            continue
        rows = _phone_numbers(data)
        if rows is None:
            # Only a file carrying the generation 9 tag is worth a line in the log.
            if b'<SysInfo' not in data[-32:]:
                continue
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} ({len(data)} bytes) is not '
                    'the phone file layout this reader knows, not read')
            continue
        if rows:
            source_paths.append(file_found)
        for field, position, number in rows:
            data_list.append((field, position, number, copies,
                              context.get_relative_path(file_found)))

    data_headers = ('Field', 'Position', 'Phone Number', 'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


# ---------------------------------------------------------------------------
# Both generations
# ---------------------------------------------------------------------------

@artifact_processor
def gm_onstar_lg_power_off_log(context):
    data_list = []
    source_paths = []
    files = [f for f in _regular_files(context) if _base_name(f) == 'poweroff.log']
    for file_found, data, copies in _distinct(files):
        found = False
        for match in _POWER_LINE.finditer(data.decode('latin-1')):
            try:
                stamp = datetime.strptime(' '.join(match.group(1).split()),
                                          '%a %b %d %H:%M:%S %Y')
            except ValueError:
                continue
            found = True
            data_list.append((stamp.strftime('%Y-%m-%d %H:%M:%S'), int(match.group(2)),
                              int(match.group(3)), copies,
                              context.get_relative_path(file_found)))
        if found:
            source_paths.append(file_found)
    data_list.sort(key=lambda row: row[0])

    data_headers = (('Power Off Time', 'datetime'), 'Second Field (as stored)',
                    'Third Field (as stored)', 'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def gm_onstar_lg_unit_info(context):
    data_list = []
    source_paths = []

    def add(label, value, file_found):
        value = str(value).strip().strip('\x00')
        if not value:
            return
        relative = context.get_relative_path(file_found)
        data_list.append((label, value, relative))
        if file_found not in source_paths:
            source_paths.append(file_found)
        device_info('GM OnStar LG', label, value, relative)

    groups = {}
    for file_found in _regular_files(context):
        groups.setdefault(_base_name(file_found), []).append(file_found)
    # ver.txt can hold the path of the version file in var/fac that is in effect.
    named = set()
    for file_found in groups.get('ver.txt', []):
        named.update(re.findall(r'ver_\w+\.txt', _read(file_found).decode('latin-1')))
    for base, files in sorted(groups.items()):
        if base == 'rr_db.dat':
            for file_found in files:
                if _read(file_found)[:16] != b'SQLite format 3\x00':
                    continue
                db = open_sqlite_db_readonly(file_found)
                if db is None:
                    continue
                try:
                    rows = db.execute("SELECT key, value FROM keyval WHERE key IN "
                                      "('IFNAME', 'IP4ADDR', 'IP6ADDR')").fetchall()
                except sqlite3.Error:
                    rows = []
                db.close()
                for key, value in rows:
                    add(f'Network {key}', value or '', file_found)
            continue
        for file_found, data, _copies in _distinct(files):
            if base == 'ver.txt' or base in named:
                for line in data.decode('latin-1').splitlines():
                    add(f'Version File Line ({base})', line, file_found)
            elif 'ver.txt' not in groups and re.fullmatch(r'ver_\w+\.txt', base):
                # No ver.txt says which version file is in effect, so each is reported
                # and labelled as not named.
                for line in data.decode('latin-1').splitlines():
                    add(f'Version File Line ({base}, no ver.txt names it)', line, file_found)
            elif base == 'DevId':
                add('Device ID', data.decode('latin-1'), file_found)
            elif base == 'VIN':
                add('VIN (DevInfo)', data.decode('latin-1'), file_found)
            elif base in ('vifdata.dat', 'tcuid.dat'):
                sections = _parse_sections(data)
                if sections is None:
                    continue
                if base == 'vifdata.dat':
                    add('VIN (vifdata)', _display(sections.get('VIN', {}).get('VIN', '')),
                        file_found)
                else:
                    add('Assembly Label Code',
                        sections.get('TcuID', {}).get('AssyLabel.Code', ''), file_found)

    data_headers = ('Property', 'Value', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)

# ---------------------------------------------------------------------------
# Generation 9: downloaded route files
# ---------------------------------------------------------------------------

_ROUTE_MAGIC = b'0stR'
_ROUTE_SCALE = 6000000


def _route_position(data, offset):
    """(latitude, longitude, stored pair) at offset, or None.

    Two big-endian 32-bit numbers in the unit the module's position records use. A pair
    is taken only when both numbers are at least one degree from zero and inside the
    range of a latitude and a longitude, which is what keeps other bytes from reading
    as a position.
    """
    if offset + 8 > len(data):
        return None
    latitude, longitude = struct.unpack('>ii', data[offset:offset + 8])
    if not _ROUTE_SCALE <= abs(latitude) <= 90 * _ROUTE_SCALE:
        return None
    if not _ROUTE_SCALE <= abs(longitude) <= 180 * _ROUTE_SCALE:
        return None
    return latitude / _ROUTE_SCALE, longitude / _ROUTE_SCALE, (latitude, longitude)


def _route_text(data, offset, minimum):
    """(text, end offset) of a string stored as a 16-bit length and that many characters."""
    if offset + 2 > len(data):
        return None
    length = struct.unpack('>H', data[offset:offset + 2])[0]
    raw = data[offset + 2:offset + 2 + length]
    if not minimum <= length <= 64 or len(raw) != length:
        return None
    if any(byte < 32 or byte > 126 for byte in raw):
        return None
    return raw.decode('ascii'), offset + 2 + length


def _route_destinations(data):
    """Address blocks: a length byte, a position, 0x01, a house number and a street name.

    The length byte counts everything after it in the block: the position, the 0x01, the
    two strings and seven more bytes. A block is taken only when that count holds.
    """
    rows = []
    for offset in range(len(data) - 12):
        if data[offset + 9] != 1:
            continue
        position = _route_position(data, offset + 1)
        number = position and _route_text(data, offset + 10, 1)
        street = number and _route_text(data, number[1], 1)
        if street and data[offset] == street[1] - (offset + 1) + 7:
            rows.append((position, number[0], street[0], offset))
    return rows


def _route_maneuvers(data):
    """Maneuver points: two zero bytes, a position, two numbers, two zero bytes, a name."""
    rows = []
    for offset in range(len(data) - 22):
        if data[offset:offset + 2] != b'\x00\x00' or data[offset + 18:offset + 20] != b'\x00\x00':
            continue
        position = _route_position(data, offset + 2)
        name = position and _route_text(data, offset + 20, 2)
        if name:
            first, second = struct.unpack('>II', data[offset + 10:offset + 18])
            rows.append((position, name[0], first, second, offset))
    return rows


def _route_files(context):
    files = [f for f in _regular_files(context) if _base_name(f) == 'ViamotoRoute.mem']
    for file_found, data, copies in _distinct(files):
        if data[:4] != _ROUTE_MAGIC:
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} does not start with the '
                    'route file marker, not read')
            continue
        stated = struct.unpack('>I', data[4:8])[0] + 8 if len(data) >= 8 else 0
        if stated > len(data):
            logfunc(f'GM OnStar LG: {os.path.basename(file_found)} states {stated} bytes '
                    f'and holds {len(data)}; what is there is read')
        yield file_found, data, copies


@artifact_processor
def gm_onstar_lg_route_destinations(context):
    data_list = []
    source_paths = []
    for file_found, data, copies in _route_files(context):
        rows = _route_destinations(data)
        if rows:
            source_paths.append(file_found)
        for (latitude, longitude, stored), number, street, offset in rows:
            data_list.append((latitude, longitude, number, street, stored[0], stored[1],
                              offset, copies, context.get_relative_path(file_found)))

    data_headers = ('Latitude', 'Longitude', 'House Number', 'Street',
                    'Latitude (as stored)', 'Longitude (as stored)', 'Offset',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)


@artifact_processor
def gm_onstar_lg_route_maneuvers(context):
    data_list = []
    source_paths = []
    for file_found, data, copies in _route_files(context):
        rows = _route_maneuvers(data)
        if rows:
            source_paths.append(file_found)
        for position, ((latitude, longitude, _stored), name, first, second,
                       offset) in enumerate(rows, start=1):
            data_list.append((latitude, longitude, name, first, second, position, offset,
                              copies, context.get_relative_path(file_found)))

    data_headers = ('Latitude', 'Longitude', 'Road Name', 'First Number (as stored)',
                    'Second Number (as stored)', 'Position In File', 'Offset',
                    'Identical Files', 'Source File')
    return data_headers, data_list, '\n'.join(source_paths)
