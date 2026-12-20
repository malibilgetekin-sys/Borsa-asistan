import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import io,json,os,zipfile
import phone_export as e

class Transfer(unittest.TestCase):
    def test_apk(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('AndroidManifest.xml','test')
        with TemporaryDirectory() as d, patch('sys.argv',['phone_export.py']),patch.object(e,'adb',side_effect=[b'package:/data/app/~~abc==/base.apk\npackage:/data/app/split.apk\n',stream.getvalue()]) as adb:
            cwd=os.getcwd()
            try:
                os.chdir(d)
                e.main()
                self.assertEqual(Path('BIST-kurulu-base.apk').read_bytes(),stream.getvalue())
                self.assertEqual(adb.call_args.args,('exec-out','cat','/data/app/~~abc==/base.apk'))
            finally:
                os.chdir(cwd)

    def test_fields(self):
        raw=b'<map><string name="items">[{"code":"ABC","cost":11.45,"lot":25,"price":99}]</string><float name="buyFeeRate" value="0.001"/><string name="private">hidden</string></map>'
        value=json.loads(e.portfolio(raw))
        self.assertEqual(value,dict(schema=1,items=[dict(code='ABC',cost=11.45,lot=25)],buyFeeRate=.001))
        for bad in (raw.replace(b'25',b'-2'),raw.replace(b'25',b'1.5'),raw.replace(b'25',b'NaN'),raw.replace(b'0.001',b'1.2')):
            with self.assertRaises(ValueError):
                e.portfolio(bad)
        with self.assertRaises(ValueError):
            e.apk_path(b'package:/data/b;ad/base.apk')
if __name__=='__main__':
    unittest.main()
