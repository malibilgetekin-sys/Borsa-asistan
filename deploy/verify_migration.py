"""Pin the release certificate for the separate phone package, never the legacy app."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

APP='com.kisiselborsa.asistani.migration'
BASE=Path(__file__).resolve().parents[1]


def verify(apk, *, minimum=14):
    tools=Path(os.environ['ANDROID_BUILD_TOOLS'])
    result=subprocess.check_output([tools/'apksigner','verify','--verbose','--print-certs',apk],text=True)
    ids=re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})$',result,re.M)
    pin=(BASE/'deploy/migration.sha256').read_text().strip()
    if ids!=[pin] or 'Verified using v2 scheme (APK Signature Scheme v2): true' not in result:
        raise ValueError('Sertifika doğrulanamadı')
    badging=subprocess.check_output([tools/'aapt','dump','badging',apk],text=True)
    pkg=re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",badging,re.M)
    config=(BASE/'app/build.gradle').read_text()
    expected=int(re.search(r'versionCode (\d+)',config)[1])
    version=re.search(r"versionName '([^']+)'",config)[1]
    if not pkg or pkg[1]!=APP or int(pkg[2])!=expected or expected<=minimum or pkg[3]!=version+'-migration':
        raise ValueError('Kimlik veya sürüm uyuşmuyor')
    if 'application-debuggable' in badging or 'launchable-activity:' not in badging:
        raise ValueError('Yayın biçimi hatalı')
    subprocess.run([tools/'zipalign','-c','4',apk],check=True)
    return dict(package=APP,code=expected,version=pkg[3],cert=pin,sha256=hashlib.sha256(apk.read_bytes()).hexdigest())


if __name__=='__main__':
    print(verify(Path(sys.argv[1]), minimum=int(sys.argv[2]) if len(sys.argv)>2 else 14))
