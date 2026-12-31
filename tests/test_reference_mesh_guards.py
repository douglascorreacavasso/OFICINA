import os, stat, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from oficina.reference_mesh_ui import _read_reference,_safe_stat,MAX_REFERENCE_BYTES
class Guard(unittest.TestCase):
    def test_valid_regular(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'own.obj';p.write_bytes(b'fixture')
            self.assertEqual(_read_reference(p),b'fixture')
    def test_directory_refused_without_open(self):
        with tempfile.TemporaryDirectory() as d, patch('os.open') as op:
            with self.assertRaises(ValueError):_read_reference(Path(d))
            op.assert_not_called()
    def test_size_before_open(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'own.obj'
            with p.open('wb') as f:f.truncate(MAX_REFERENCE_BYTES+1)
            with patch('os.open') as op:
                with self.assertRaises(ValueError):_read_reference(p)
                op.assert_not_called()
    def test_alias_syntax(self):
        for s in ['own.obj:payload.stl','../own.stl','CON.stl',r'C:own.stl',r'\\server\share\own.stl']:
            with self.subTest(s=s),patch('os.open') as op:
                with self.assertRaises(ValueError):_read_reference(s)
                op.assert_not_called()
    def test_reparse_attribute(self):
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=stat.S_IFREG,st_file_attributes=0x400)):
            with self.assertRaises(ValueError):_safe_stat(Path('fixture.stl'))
    def test_link_mode(self):
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=stat.S_IFLNK,st_file_attributes=0)):
            with self.assertRaises(ValueError):_safe_stat(Path('fixture.stl'))
    def test_descriptor_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'own.obj';p.write_bytes(b'fixture')
            original=p.stat()
            bad=SimpleNamespace(st_mode=original.st_mode,st_dev=original.st_dev,st_ino=original.st_ino+1,st_size=original.st_size,st_mtime_ns=original.st_mtime_ns)
            with patch('os.fstat',return_value=bad),patch('os.fdopen') as op:
                with self.assertRaises(ValueError):_read_reference(p)
                op.assert_not_called()
