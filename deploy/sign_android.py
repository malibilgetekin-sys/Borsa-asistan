"""Manual CI publication only after comparison with installed APK metadata."""
import base64
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from apk_check import inspect


def build(source, output):
    fingerprint=os.environ['INSTALLED_CERT'].strip().lower().replace(':','')
    version=int(os.environ['INSTALLED_CODE'])
    if (not re.fullmatch('[0-9a-f]{64}',fingerprint) or version<=0 or
            os.environ['INSTALLED_APP']!='com.kisiselborsa.asistani'):
        raise ValueError()
    tools=Path(os.environ['ANDROID_BUILD_TOOLS'])
    alias=os.environ['SIGN_ALIAS']
    if not all((alias,os.environ['STORE_PASSWORD'],os.environ['KEY_PASSWORD'])):
        raise ValueError()
    with tempfile.TemporaryDirectory() as tmp:
        key=Path(tmp)/'local.keystore'
        key.write_bytes(base64.b64decode(os.environ.pop('KEYSTORE_B64'),validate=True))
        candidate=Path(tmp)/'candidate.apk'
        subprocess.run([tools/'apksigner','sign','--ks',key,'--ks-key-alias',alias,
                        '--ks-pass','env:STORE_PASSWORD','--key-pass','env:KEY_PASSWORD',
                        '--out',candidate,source],check=True,capture_output=True)
        signer,code=inspect(candidate)
        if signer!=fingerprint or code<=version:
            raise ValueError()
        content=candidate.read_bytes()
        output.mkdir(parents=True,exist_ok=False)
        target=output/'BIST-Asistan-1.8.apk'
        target.write_bytes(content)
        (output/'certificate.txt').write_text(f'com.kisiselborsa.asistani\n{code}\n{signer}\n')
        (output/'SHA256SUMS').write_text(hashlib.sha256(content).hexdigest()+'  '+target.name+'\n')


if __name__=='__main__':
    try:
        build(Path('app/build/outputs/apk/release/app-release-unsigned.apk'),Path('build/verified-apk'))
    except (ValueError,KeyError,OSError,subprocess.SubprocessError):
        sys.exit('İmza, paket veya sürüm doğrulanamadı. APK yayımlanmadı.')
