"""Pin two decodings in scripts/vendor/ccl/ccl_v8_value_deserializer.py.

Negative int32 values: V8 writes an int32 (tag 'I') as a zigzag varint, in which 1 is -1,
3 is -2 and 2 is 1
(https://github.com/v8/v8/blob/b874e87e3898e3a952a859e0b85f047e4615371f/src/objects/value-serializer.cc#L434-L444,
https://github.com/v8/v8/blob/b874e87e3898e3a952a859e0b85f047e4615371f/src/objects/value-serializer.cc#L635-L636).

V8 writes a string whose content is one-byte as tag '"', a varint length and the bytes,
and one-byte string data is Latin-1. An ArrayBuffer (tag 'B') is raw bytes and must stay
bytes, which is what lets a reader tell the two apart. Values are built by hand after a
version header (0xFF, 15).
"""
import io
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from scripts.vendor.ccl import ccl_v8_value_deserializer as v8  # pylint: disable=wrong-import-position

HEADER = b'\xff\x0f'


def _read(body):
    return v8.Deserializer(io.BytesIO(HEADER + body), host_object_delegate=None).read()


class OneByteStringTests(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(_read(b'"\x05Hello'), 'Hello')

    def test_latin1_character(self):
        value = _read(b'"\x03a\xb7b')
        self.assertIsInstance(value, str)
        self.assertEqual(value, 'a·b')

    def test_every_byte_value(self):
        raw = bytes(range(128, 256))
        value = _read(b'"\x80\x01' + raw)
        self.assertEqual(value, ''.join(chr(c) for c in range(128, 256)))

    def test_object_key(self):
        # {"caf\xe9": 1}: begin object, one-byte key, int32 1 (zigzag 2), end object with 1 property.
        value = _read(b'o"\x04caf\xe9I\x02{\x01')
        self.assertEqual(dict(value), {'café': 1})

    def test_array_buffer_stays_bytes(self):
        value = _read(b'B\x03a\xb7b')
        self.assertIsInstance(value, bytes)
        self.assertEqual(value, b'a\xb7b')



class ZigZagInt32Tests(unittest.TestCase):
    def test_minus_one(self):
        self.assertEqual(_read(b'I\x01'), -1)

    def test_minus_two(self):
        self.assertEqual(_read(b'I\x03'), -2)

    def test_positive(self):
        self.assertEqual(_read(b'I\x02'), 1)

    def test_int32_min(self):
        # zigzag(-2147483648) = 4294967295, varint ff ff ff ff 0f.
        self.assertEqual(_read(b'I\xff\xff\xff\xff\x0f'), -2147483648)


if __name__ == '__main__':
    unittest.main()
