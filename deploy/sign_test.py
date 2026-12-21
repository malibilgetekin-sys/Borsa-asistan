import os,base64,sys,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
from sign_android import build
from apk_check import inspect
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 apk=Path('app/build/outputs/apk/release/app-release-unsigned.apk')
 k=root/'fixture.jks'
 subprocess.run(['keytool','-genkeypair','-alias','tempkey','-keystore',str(k),'-keyalg','RSA','-validity','1','-dname','CN=fixture','-storepass','testfixture','-keypass','testfixture'],check=True,capture_output=True)
 with patch.dict(os.environ,STORE_PASSWORD='testfixture',KEY_PASSWORD='testfixture',SIGN_ALIAS='tempkey',INSTALLED_CODE='8',INSTALLED_APP='com.kisiselborsa.asistani'):
  subprocess.run([Path(os.environ['ANDROID_BUILD_TOOLS'])/'apksigner','sign','--ks',k,'--ks-pass','env:STORE_PASSWORD','--out',root/'base.apk',apk],check=True)
  cert,code=inspect(root/'base.apk')
  for i,(digest,version) in enumerate([('f'*64,8),(cert,16),(cert,17),(cert,8)]):
   output=root/str(i)
   with patch.dict(os.environ,KEYSTORE_B64=base64.b64encode(k.read_bytes()).decode(),INSTALLED_CERT=digest,INSTALLED_CODE=str(version)):
    try:build(apk,output)
    except ValueError:assert i<3 and not output.exists()
    else:assert i==3 and inspect(output/'BIST-Asistan-2.2.apk')==(cert,16)
 print('PASS signing gate and release signature, refused other signer, equal version and downgrade')
