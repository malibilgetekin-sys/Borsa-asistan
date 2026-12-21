import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import upgrade as u


class Update(unittest.TestCase):
    def unprivileged_run(self,cmd,stdout,check,timeout,**kw):
        self.assertEqual(kw['user'],os.getuid())
        process=subprocess.Popen(cmd,stdout=stdout)
        self.assertEqual(process.wait(timeout),0)

    def test_vault(self):
        import pwd,io
        from unittest.mock import MagicMock
        acct=pwd.getpwuid(os.getuid())
        key='0123456789abcdefABCDEF'*2
        tty=MagicMock()
        tty.__enter__.return_value.isatty.return_value=True
        with patch('builtins.open',return_value=tty),patch('getpass.getpass',return_value=key):
            settings=u.enable_vault(self.base,acct)
        self.assertNotIn(key.encode(),settings)
        self.assertEqual(settings,u.enable_vault(self.base,acct))
        env=self.base/'private'/'vault.env'
        self.assertEqual(env.stat().st_mode&0o077,0)
        self.assertEqual((self.base/'portfolio-vault').stat().st_mode&0o077,0)
        import sqlite3,hashlib
        path=self.base/'portfolio-vault'/'watch.sqlite'
        db=sqlite3.connect(path)
        db.execute("create table sample(n)")
        db.execute("insert into sample values(19)")
        db.commit()
        with patch.object(u.subprocess,'run',side_effect=self.unprivileged_run):
            backup=u.checkpoint_vault(self.base,acct)
        self.assertIn(hashlib.sha256((backup/'watch.sqlite').read_bytes()).hexdigest(),(backup/'SHA256SUMS').read_text())
        self.assertEqual(sqlite3.connect(backup/'watch.sqlite').execute('select n from sample').fetchone(),(19,))
        db.close()
        env.chmod(0o644)
        with self.assertRaises(RuntimeError):
            u.enable_vault(self.base,acct)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.drop = self.base/'service.conf'
        self.src = Path(__file__).resolve().parents[1]/'build/BIST-Server-576'
        self.tag, self.config = u.stage(self.src, self.base)

    def test_http(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        env = dict(PORT=str(port), CLIENT_API_TOKEN='c'*40, INGEST_API_TOKEN='i'*40)
        entry = next(self.base.glob('*/entry.py'))
        (entry.parent/'share/research.json').write_text(u.json.dumps(dict(updated_ms=u.time.time_ns()//1000000,rows=[],pending=[],rejected=0)))
        for count in [575,576]:
            env['BIST_SYMBOLS'] = ','.join('S'+str(i) for i in range(count))
            proc = subprocess.Popen([sys.executable,'-B',entry],env=env,cwd=self.base)
            try:
                if count==575:
                    self.assertNotEqual(proc.wait(timeout=8),0)
                    continue
                for _ in range(60):
                    if u.probe(port):
                        break
                    u.time.sleep(.1)
                self.assertEqual(u.probe(port)['release'],self.tag)
                with patch.object(u,'system',return_value=str(proc.pid)):
                    self.assertEqual(u.port_for_gateway(),port)
                conn = u.http.client.HTTPConnection('127.0.0.1',port,timeout=4)
                conn.request('GET','/v1/scan/experimental',headers={'Authorization':'Bearer '+env['CLIENT_API_TOKEN']})
                res=conn.getresponse()
                self.assertEqual(res.status,200)
                result=u.json.loads(res.read())
                self.assertEqual(result['missing_quotes'],576)
                conn.close()
            finally:
                proc.terminate()
                proc.wait(timeout=5)

    def test_transaction(self):
        sentinel=self.base/'portfolio'
        sentinel.write_text('unchanged')
        for previous in (None,u.HEADER+b'previous'):
            u.atomic(self.drop,previous)
            with patch.object(u,'inspect_units',return_value={'bist.timer'}), patch.object(u,'probe',return_value={'status':'ok'}), patch.object(u,'restart',side_effect=[RuntimeError(),None]) as restart:
                with self.assertRaisesRegex(RuntimeError,'geri yüklendi'):
                    u.activate(self.drop,self.config,self.tag,123)
                self.assertEqual(restart.call_count,2)
                self.assertEqual(self.drop.read_bytes() if self.drop.exists() else None,previous)
                self.assertEqual(sentinel.read_text(),'unchanged')

    def test_timer_loss(self):
        good=dict(release=self.tag,scan_ok=True,universe=576)
        old=dict(status='ok')
        with patch.object(u,'inspect_units',side_effect=[{'kap.timer'},set(),{'kap.timer'}]), patch.object(u,'probe',side_effect=[old]+[good]*3+[old]*3),patch.object(u,'restart'):
            with self.assertRaisesRegex(RuntimeError,'geri yüklendi'):
                u.activate(self.drop,self.config,self.tag,123)
            self.assertFalse(self.drop.exists())

    def test_worker_failure_reverts_both_units(self):
        unit = self.base/'worker.service'
        (self.base/'worker').mkdir()
        root_patch = patch.object(u,'ROOT',self.base)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        def health(port):
            return dict(release=self.tag,scan_ok=True,universe=576) if self.drop.exists() else dict(status='ok')
        with patch.object(u,'inspect_units',return_value=set()),patch.object(u,'probe',side_effect=health),patch.object(u,'restart'),patch.object(u,'system',side_effect=[RuntimeError(),None,None]):
            with self.assertRaisesRegex(RuntimeError,'geri yüklendi'):
                u.activate(self.drop,self.config,self.tag,123,worker=(unit,u.worker_config(self.base)))
            self.assertFalse(unit.exists())
            self.assertFalse(self.drop.exists())

    def test_backup_integrity(self):
        folder=self.base/'saved'
        old=u.HEADER+b'old'
        u.backup(folder,old)
        self.assertEqual(u.saved(folder),old)
        (folder/'gateway.conf').write_bytes(b'bad')
        with self.assertRaises(RuntimeError):
            u.saved(folder)

    def test_success(self):
        def health(port):
            return dict(release=self.tag,scan_ok=True,universe=576) if self.drop.exists() else dict(status='ok')
        with patch.object(u,'inspect_units',return_value=set()),patch.object(u,'probe',side_effect=health),patch.object(u,'restart') as restart:
            for _ in range(2):
                u.activate(self.drop,self.config,self.tag,123)
            restart.assert_called_once()
            self.assertEqual(self.drop.read_bytes(),self.config)


if __name__=='__main__':
    unittest.main()
