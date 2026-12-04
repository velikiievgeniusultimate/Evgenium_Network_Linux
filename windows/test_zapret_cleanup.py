"""Regression cases for ownership, user files and preview-to-delete races."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zapret_cleanup as z


class CleanupTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.pkg=self.root/'renamed installation'
        (self.pkg/'bin').mkdir(parents=True)
        self.exe=self.pkg/'bin/winws2.exe'
        self.exe.write_bytes(b'harmless fixture')
        self.marker=self.pkg/'service.bat'
        self.marker.write_bytes(b'rem installer\r\n')
        host=b'1.1.1.1 test.invalid\n2.2.2.2 cdn.test.invalid'
        digest=lambda b:hashlib.sha256(b).hexdigest()
        self.archive=self.root/'renamed.zip'
        self.archive.write_bytes(b'archive fixture')
        catalog=dict(files={'service.bat':[z.git_hash(b'rem installer\n')],
                            'bin/winws2.exe':[z.git_hash(self.exe.read_bytes())]},
                     archives={str(self.archive.stat().st_size):[digest(self.archive.read_bytes())]},
                     hosts=[[digest(host.splitlines()[0]),2,digest(host)]])
        mock=patch.object(z,'CATALOG',catalog);mock.start();self.addCleanup(mock.stop)

    def test_inventory_and_unrelated_software(self):
        private=self.pkg/'personal.txt';private.write_bytes(b'my files')
        sibling=self.root/'other';sibling.mkdir()
        (sibling/'winws2.exe').write_bytes(self.exe.read_bytes())
        fake=sibling/'service.bat';fake.write_text('different package')
        collision=sibling/'other.zip';collision.write_bytes(b'X'*self.archive.stat().st_size)
        self.assertFalse(z.verified_root(sibling,{'service.bat'}))
        found=z.Findings();found.scan([self.root])
        self.assertEqual(found.roots,{self.pkg})
        self.assertEqual(set(found.files),{self.exe,self.marker,self.archive})
        self.assertFalse(z.service_owned('WinDivert',sibling/'WinDivert64.sys',False,found))
        self.assertFalse(z.service_owned('zapret',sibling/'winws2.exe',True,found))
        self.assertTrue(z.service_owned('zapret',self.exe,False,found))
        self.assertTrue(z.service_owned('zapret',self.root/'gone/bin/winws.exe',True,found))

    def test_hosts_preserve_exact_unrelated_content(self):
        for bom,codec in ((b'','utf-8'),(b'\xff\xfe','utf-16-le')):
            original='127.0.0.1 localhost\r\n# private\r\n'
            block='1.1.1.1 test.invalid\r\n2.2.2.2 cdn.test.invalid\r\n'
            tail='3.3.3.3 custom.invalid'
            self.assertEqual(z.hosts_without_blocks(bom+(original+block+tail).encode(codec)),(bom+(original+tail).encode(codec),1))
            partial=bom+(original+block.replace('2.2.2.2','3.3.3.3')).encode(codec)
            self.assertEqual(z.hosts_without_blocks(partial),(partial,0))

    @unittest.skipUnless(os.name=='nt','Windows file handles')
    def test_confirm_cleanup(self):
        sysdir=self.root/'Windows/System32'
        hosts=sysdir/'drivers/etc/hosts';hosts.parent.mkdir(parents=True)
        hosts.write_bytes(b'127.0.0.1 localhost\r\n1.1.1.1 test.invalid\r\n2.2.2.2 cdn.test.invalid\r\n')
        private=self.pkg/'keep.txt';private.write_bytes(b'own data')
        for name,value in [('fixed_disks',[self.root]),('system_directory',sysdir),('service_image',(None, False)),('active_processes',{})]:
            mock=patch.object(z,name,return_value=value);mock.start();self.addCleanup(mock.stop)
        with patch.object(z,'dialog',return_value=False):
            self.assertEqual(z.main(),2)
        self.assertTrue(self.exe.exists());self.assertTrue(self.archive.exists())
        with patch.object(z,'dialog',return_value=True):
            self.assertEqual(z.main(),0)
            self.assertEqual(z.main(),3)
        self.assertFalse(self.exe.exists());self.assertFalse(self.marker.exists());self.assertFalse(self.archive.exists())
        self.assertEqual(private.read_bytes(),b'own data')
        self.assertEqual(hosts.read_bytes(),b'127.0.0.1 localhost\r\n')

    @unittest.skipUnless(os.name=='nt','Windows file handles')
    def test_remove_pinned_file_and_preserve_links_changes(self):
        found=z.Findings();found.scan([self.root])
        self.exe.write_bytes(b'changed after consent')
        with self.assertRaises(OSError):z.delete_verified(self.exe,found.files[self.exe])
        link=self.pkg/'link';os.link(self.marker,link)
        with self.assertRaises(OSError):z.delete_verified(self.marker,found.files[self.marker])
        link.unlink()
        z.delete_verified(self.marker,found.files[self.marker])
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.exe.read_bytes(),b'changed after consent')
        with self.assertRaises(OSError):
            with z.locked_file(self.pkg,0x10000,directory=True) as (h,_):z.discard(h)
        link=self.root/'junction'
        subprocess.run(['cmd','/d','/c','mklink','/j',str(link),str(self.pkg)],capture_output=True,check=True)
        try:
            with self.assertRaises(OSError):z.delete_verified(link/'bin/winws2.exe',hashlib.sha256(self.exe.read_bytes()).hexdigest())
        finally:link.rmdir()
        empty=self.root/'empty';empty.mkdir()
        with z.locked_file(empty,0x10000,directory=True) as (h,_):z.discard(h)
        self.assertFalse(empty.exists())

    @unittest.skipUnless(os.name=='nt' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted','isolated Windows runner')
    def test_stopped_owned_service(self):
        if subprocess.run(['sc.exe','query','zapret'],capture_output=True).returncode!=1060:
            self.skipTest('service name already in use')
        found=z.Findings();found.scan([self.root])
        subprocess.run(['sc.exe','create','zapret','binPath=',f'"{self.exe}"'],check=True,capture_output=True)
        try:
            self.assertTrue(z.service_change('zapret',found))
            # SCM keeps the registry key until its last observer releases
            # the service. A second deletion must report gone or pending.
            rc=subprocess.run(['sc.exe','delete','zapret'],capture_output=True).returncode
            self.assertIn(rc,(1060,1072))
        finally:subprocess.run(['sc.exe','delete','zapret'],capture_output=True)


if __name__=='__main__':unittest.main()
