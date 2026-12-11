# Vendored third-party readers

Code copied in from another repository so the tool can read disk images and
acquisitions without asking the examiner to install anything. Every file is
unmodified except three in ccl/, whose section says what differs.

## qnxprobe.py

| | |
| --- | --- |
| upstream | https://github.com/abrignoni/qnxprobe |
| licence | MIT, kept beside it as LICENSE-qnxprobe |

Reads QNX6, QNX4, ext2/3/4, FAT32, exFAT, NTFS, HFS+, APFS, the QNX flash
filesystems ETFS and EFS, and QNX IFS boot images out of a raw image, without
mounting and with no administrator rights. `scripts/raw_image.py` imports it and
reads an image through its `volumes()` call. Python 3 standard library only, so
vendoring it adds no dependency to requirements.txt.

## ewfprobe.py

| | |
| --- | --- |
| upstream | https://github.com/abrignoni/ewfprobe |
| licence | MIT, kept beside it as LICENSE-ewfprobe |

Reads an EnCase/EWF acquisition (`.E01` and its numbered segments) as an ordinary
seekable image. qnxprobe reaches it by name, and `scripts/raw_image.py` imports
this copy first so that the name resolves to it in a frozen build as well as from
source. Standard library only, so this adds no dependency either.

The vendored version, upstream commit and sha256 of each file are recorded in
`vendored.json` in this directory, which `admin/scripts/check_vendored.py`
enforces in CI: it checks the hashes and fetches each upstream file at its
recorded commit. They are deliberately not repeated here, because prose is
checked by nobody and the manifest is checked on every push.

**These files are copied verbatim. Do not edit them here.** Fix upstream, then
re-vendor, or the next sync silently reverts the change.

### Re-vendoring

    cp ../qnxprobe/qnxprobe.py scripts/vendor/qnxprobe.py
    cp ../qnxprobe/ewfprobe.py scripts/vendor/ewfprobe.py
    python3 admin/scripts/check_vendored.py --update

`--update` rewrites the hashes only. The upstream commit and date in
`vendored.json` are what say which version this is, so set those by hand from
`git -C ../qnxprobe log -1 --format='%H %cI' main` (ewfprobe's come from
qnxprobe's own `vendored.json`, since the copy here is the one qnxprobe carries).
Then run the check without `--update`, which fetches the upstream file at the
commit you recorded and fails if the copy is not that file.

### Checking for drift

`admin/scripts/check_vendored.py` compares each copy against the sha256 recorded
in `vendored.json` and against the upstream file at the recorded commit, and
fails when either differs. It runs in CI, so a local edit or a stale copy after an
upstream release is caught rather than noticed later. Pass `--upstream <path>`
(or `--upstream qnxprobe=<path>`) to compare against a checkout instead of
fetching, and `--offline` to check the hashes alone.

## ccl/ (CCL Forensics LevelDB and IndexedDB readers)

| | |
| --- | --- |
| upstream | https://github.com/cclgroupltd/ccl_chromium_reader and https://github.com/cclgroupltd/ccl_simplesnappy |
| licence | MIT, kept beside them as LICENSE-ccl_chromium_reader and LICENSE-ccl_simplesnappy |

The Ford HMI Local Storage and IndexedDB artifacts import these from `scripts.vendor.ccl`. Upstream
keeps them in a package (`ccl_chromium_reader`, with `storage_formats` and `serialization_formats`
subfolders) whose `__init__` imports modules VLEAPP does not use and a `zstd` package it does not
depend on, so they are kept here as one flat folder with an `__init__.py` of this repository's. The
files are the same as DLEAPP's `scripts/vendor/ccl` copies.

Verbatim, recorded in vendored.json:

- `ccl_blink_value_deserializer.py`, `common.py` and `profile_folder_protocols.py`:
  ccl_chromium_reader ad37443 (2026-10-28).
- `ccl_simplesnappy.py`: ccl_simplesnappy 2161c40 (2024-07-29). That commit carried no LICENSE
  file; the MIT text kept here is the repository's later one, and the file's own header holds the
  same licence.

With local changes, not in vendored.json:

- `ccl_chromium_indexeddb.py` and `structures.py`: ccl_chromium_reader ad37443, with only their
  imports changed for the flat folder.
- `ccl_v8_value_deserializer.py`: ccl_chromium_reader 3be9221 (2024-06-12), unchanged upstream up
  to ad37443, with one change in `_read_one_byte_string`: a one-byte string is decoded as Latin-1.
  Upstream returns it as text only when it is plain ASCII and as bytes otherwise, so a stored
  string holding a character such as an accented letter reached the report as a bytes literal. V8
  writes a string as one-byte when its content is one-byte
  (https://github.com/v8/v8/blob/b874e87e3898e3a952a859e0b85f047e4615371f/src/objects/value-serializer.cc#L654-L657),
  one-byte string data is Latin-1
  (https://github.com/v8/v8/blob/b874e87e3898e3a952a859e0b85f047e4615371f/include/v8-primitive.h#L420-L426),
  and the reader makes a string from those bytes
  (https://github.com/v8/v8/blob/b874e87e3898e3a952a859e0b85f047e4615371f/src/objects/value-serializer.cc#L2060-L2071).
  An ArrayBuffer is still returned as bytes. admin/test/scripts/test_v8_one_byte_string.py pins
  both. Same change as DLEAPP's copy.
- `ccl_leveldb.py`: ccl_chromium_reader 7a01b07 (2026-11-16), with only its two
  `ccl_simplesnappy` imports changed for the flat folder (`from . import ccl_simplesnappy` and
  `from .ccl_simplesnappy import check_masked_crc`), so it is not in vendored.json. Upstream now
  carries the two changes this copy used to add. The first bounds the open file handles: a
  reader opens each .log, .ldb and manifest file only while a pass reads it, and each pass gets
  its own handle (https://github.com/cclgroupltd/ccl_chromium_reader/pull/58, which replaced
  https://github.com/cclgroupltd/ccl_chromium_reader/pull/56);
  admin/test/scripts/test_leveldb_file_lifecycle.py pins it. A reader's `damage` now lists what
  every pass skipped, not only the last one.
  The second, from DLEAPP 0e4953a (2026-11-08), is upstream as
  https://github.com/cclgroupltd/ccl_chromium_reader/pull/57: a data block of a table (.ldb)
  file that cannot be read whole or whose snappy stream does not decompress is skipped, logged
  (noting when its checksum does not match) and listed in the reader's `damage`, and reading goes
  on with the next block and file. Upstream ad37443 raised there, so a caller gets nothing more
  from that folder. Measured 2026-11-09 over the zip, tar and folder sources in the corpus
  registries (disk images and other containers were not read): of 9,305 table files (six-digit .ldb and .sst
  names) under 62 corpus keys, the reader before and after this change returns the same records
  from 9,287, and both refuse the other 18
  when the table is opened (footer magic), a check this change does not touch. A skipped block
  can have held a newer version of a key, so a caller that keeps the newest record per key can
  then see an older one. admin/test/scripts/test_leveldb_table_damage.py pins the decompression
  cases and the read of the next file.
  Measured 2026-11-16 over the zip, tar and folder sources in the corpus registries (disk images
  and other containers were not read): of 10,658 LevelDB folders (9,308 table files) under 85
  corpus keys, the copy before and after this re-vendor returns the same 7,588,177 records, and
  both refuse the same 16 folders when they are opened.

Before 2026-11-03 these readers sat in `scripts/ccl`, with a `ccl_structures.py` that defined the
location protocol inline. That LevelDB reader was older (closest to upstream 210b5c6, 2021); the
newer code skips and reports a damaged or zero-filled .log block where the older one stopped
reading (ccl_chromium_reader a321210 and 6e5dbe5).
