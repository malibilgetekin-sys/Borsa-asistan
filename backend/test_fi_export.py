import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import fi_export
from test_forinvest import financial, NOW, META, CUST, EVENT
import server


class ExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.base = root/'private'
        self.base.mkdir(mode=0o700)
        self.raw = self.base/'research_raw'
        self.raw.mkdir(mode=0o700)
        self.dest = root/'share/research.json'
        self.dest.parent.mkdir(mode=0o750)
        self.gid = os.getgid()
        self.path = self.raw/'ABC.financial.json'
        self.meta = self.base/'metadata.json'
        self.meta.write_text(json.dumps(META))
        self.secret = self.base/'tokens.json'
        self.secret.write_text('PRIVATE_AUTH_MARKER')
        self.record = dict(kind='financial',source='FORINVEST',data=financial(),
                           observed_ms=NOW,token='PRIVATE_AUTH_MARKER')
        self.path.write_text(json.dumps(self.record))

    def publish(self):
        with patch('time.time_ns',return_value=NOW*1000000):
            fi_export.publish(self.base,self.dest,self.gid)
        self.assertEqual(self.dest.stat().st_mode & 0o777,0o640)
        self.assertNotIn('PRIVATE_AUTH_MARKER',self.dest.read_text())
        return json.loads(self.dest.read_text())

    def test_private_pair_projection(self):
        from test_paired_flow import sample,FIELDS
        q,f=sample(['ABC'])
        f[0]['secret']='PRIVATE_AUTH_MARKER'
        (self.base/'flow-profile.json').write_text(json.dumps(dict(fields=FIELDS)))
        (self.raw/'market.json').write_text(json.dumps(dict(result=q)))
        (self.raw/'flow.json').write_text(json.dumps(dict(result=f)))
        self.assertEqual(self.publish()['snapshots']['ABC']['active']['buy'],60)

    def test_normalization(self):
        (self.raw/'ABC.takas.json').write_text(json.dumps(dict(kind='takas',source='FORINVEST',data=CUST,observed_ms=NOW)))
        self.assertEqual([r['kind'] for r in self.publish()['rows']],['financial','custody'])
        self.assertEqual(self.base.stat().st_mode & 0o777,0o700)

    def test_untrusted_files(self):
        (self.raw/'XYZ.financial.json').symlink_to(self.secret)
        (self.raw/'XYZ.takas.json').hardlink_to(self.secret)
        (self.raw/'tokens.json').write_text(self.secret.read_text())
        self.assertEqual(self.publish()['rejected'],2)
        self.meta.unlink()
        self.meta.symlink_to(self.secret)
        with self.assertRaises(OSError):
            self.publish()

    def test_snapshot_isolation(self):
        path=self.raw/'market.json'
        row=dict(Code='ABC',DateTime='2026-12-18T18:10:01.456+03:00',Last=17,TotalVolume=420)
        path.write_text(json.dumps(dict(result=[row])))
        self.assertEqual(self.publish()['snapshots']['ABC']['status'],'UNVERIFIED')
        for changes in (dict(DateTime='2099-12-25T18:00:00+03:00'),dict(Last=0),dict(TotalVolume=-1)):
            path.write_text(json.dumps(dict(result=[dict(row,**changes)])))
            self.assertFalse(self.publish()['snapshots'])

    def test_headlines(self):
        for channel in ('KAP','FRKS'):
            event=dict(EVENT,ref=channel+'|tr|42',secret='PRIVATE_AUTH_MARKER')
            (self.raw/(channel.lower()+'.json')).write_text(json.dumps(dict(result=[event,event])))
        result=self.publish()
        self.assertEqual([e['kind'] for e in result['events']],['KAP','NEWS'])

    def test_metadata(self):
        self.meta.unlink()
        self.assertEqual(self.publish()['pending'],['ABC'])
        self.record['metadata']=META['ABC']
        self.path.write_text(json.dumps(self.record))
        self.assertEqual(len(self.publish()['rows']),1)
        for key, value in [('currency','USD'),('unit',True),('calendar_ytd',False),('sector','')]:
            self.meta.write_text(json.dumps({'ABC':{key:value}}))
            self.assertEqual(self.publish()['rows'],[])

    def test_gateway_withdrawal(self):
        with patch.dict(os.environ,FI_EXPORT=str(self.dest),BIST_SYMBOLS='ABC'),patch('time.time_ns',return_value=NOW*1000000),patch.multiple(server,_research=server.Research(),_published={},_fi_previews={},_collector=server.forinvest.Collector()):
            self.publish()
            server.load_export()
            self.assertIn(('ABC','financial'),server._research.latest)
            self.meta.unlink()
            self.publish()
            server.load_export()
            self.assertFalse(server._research.latest)
            self.assertEqual(set(server._fi_previews['ABC']['required']),{'sector','unit','currency','calendar_ytd'})
            self.assertFalse(server._fi_previews['ABC']['eligible'])
            self.assertEqual(server._fi_previews['ABC']['sections']['income']['source_values']['revenue'],100)
            self.assertEqual(server._collector.status['metadata_pending'],1)

    @unittest.skipUnless(os.geteuid()==0,'requires isolated Linux root test')
    def test_linux_boundary(self):
        self.gid=65534
        self.base.parent.chmod(0o711)
        os.chown(self.dest.parent,0,self.gid)
        self.dest.parent.chmod(0o750)
        self.publish()
        code = """import sys,os,json
assert json.load(open(sys.argv[1]))['rows']
assert not os.access(sys.argv[1],os.W_OK)
assert not os.access(os.path.dirname(sys.argv[1]),os.W_OK)
for f in sys.argv[2:]:
    try: open(f)
    except PermissionError: continue
    raise AssertionError('private file readable')
"""
        subprocess.run([sys.executable,'-I','-c',code,self.dest,self.secret,self.meta,self.path],
                       user=65534,group=self.gid,extra_groups=[],check=True)
