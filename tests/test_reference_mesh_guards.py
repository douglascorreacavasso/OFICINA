import os, stat, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from oficina.reference_mesh_ui import _read_reference,_safe_stat,_reader_paths,inspect_file,MAX_REFERENCE_BYTES
class Guard(unittest.TestCase):
    def test_reader_paths_unavailable_without_windows_profile(self):
        for platform,env in [('posix',{}),('posix',{'LOCALAPPDATA':'ignored'}),('nt',{})]:
            self.assertEqual(_reader_paths(platform,env),(None,None))
    def test_declared_windows_profile_path(self):
        mesa,node=_reader_paths('nt',{'LOCALAPPDATA':'profile','ProgramFiles':'programs'})
        self.assertEqual(mesa,Path('profile')/'Programs'/'Mesa3D'/'PROGRAMA'/'web')
        self.assertEqual(node,Path('programs')/'nodejs'/'node.exe')
    def test_unavailable_reader_never_opens_or_executes(self):
        with patch('oficina.reference_mesh_ui.MESA',None),patch('oficina.reference_mesh_ui.NODE',None),patch('oficina.reference_mesh_ui._read_reference') as rd,patch('oficina.reference_mesh_ui.subprocess.run') as run:
            with self.assertRaisesRegex(ValueError,'indisponivel'):inspect_file('own.obj')
            rd.assert_not_called()
            run.assert_not_called()
    def test_device_aliases_cross_platform(self):
        for name in ('LPT1.obj','COM9.stl','NUL.obj','CONIN$.stl'):
            with self.subTest(name=name),patch('os.open') as op:
                with self.assertRaises(ValueError):_read_reference(name)
                op.assert_not_called()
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
