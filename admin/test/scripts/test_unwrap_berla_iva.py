"""The unwrap script takes a source file zip out of an .iVa and touches nothing else in the output folder."""
import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile
import unittest
import zipfile

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / 'scripts' / 'unwrap_berla_iva.py'
SPEC = importlib.util.spec_from_file_location('unwrap_berla_iva', SCRIPT)
unwrap_berla_iva = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(unwrap_berla_iva)


def _zip_bytes(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as made:
        for name, data in members.items():
            made.writestr(name, data)
    return buf.getvalue()


class UnwrapTest(unittest.TestCase):

    def test_files_already_in_the_output_folder_stay(self):
        source = _zip_bytes({'DiskImages/a.txt': b'a'})
        with tempfile.TemporaryDirectory() as work:
            export = os.path.join(work, 'CASE.iVa')
            with open(export, 'wb') as made:
                made.write(_zip_bytes({
                    'CASE.zip': _zip_bytes({unwrap_berla_iva.SOURCE_FILES_MEMBER: source})}))
            out = os.path.join(work, 'out')
            os.mkdir(out)
            for name in ('inner.zip', 'CASE.zip'):
                with open(os.path.join(out, name), 'wb') as kept:
                    kept.write(b'of the examiner')
            with contextlib.redirect_stdout(io.StringIO()):
                unwrap_berla_iva.unwrap(export, out)
            found = {name: pathlib.Path(out, name).read_bytes() for name in os.listdir(out)}
        self.assertEqual(found, {'inner.zip': b'of the examiner', 'CASE.zip': b'of the examiner',
                                 unwrap_berla_iva.SOURCE_FILES_MEMBER: source})


if __name__ == '__main__':
    unittest.main()
