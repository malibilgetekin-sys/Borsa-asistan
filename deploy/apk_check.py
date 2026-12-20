"""Offline check only. No installation or removal. Requires Android build tools."""
import os
import re
import subprocess
import sys
from pathlib import Path


def inspect(path):
    directory = Path(os.getenv('ANDROID_BUILD_TOOLS',''))
    def run(name,*args):
        binary = directory/name if os.getenv('ANDROID_BUILD_TOOLS') else name
        return subprocess.check_output([binary,*args,path],text=True,stderr=subprocess.PIPE)
    cert = run('apksigner','verify','--print-certs')
    ids = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})$',cert,re.M)
    info = run('aapt','dump','badging')
    package = re.search(r"^package: name='([^']+)' versionCode='(\d+)'",info,re.M)
    if len(ids)!=1 or not package or package[1]!='com.kisiselborsa.asistani':
        raise ValueError()
    return ids[0].lower(),int(package[2])


if __name__=='__main__':
    try:
        previous, candidate = map(inspect,sys.argv[1:])
        if previous[0]!=candidate[0] or previous[1]>=candidate[1]:
            sys.exit('İmza veya sürüm uyuşmuyor. Uygulamayı kaldırmayın.')
        print('Paket, imza ve sürüm kontrolü geçti. Cihaz kurulumu sınanmadı.')
    except (OSError,ValueError,subprocess.SubprocessError):
        sys.exit('Doğrulama başarısız. APK dosyalarını ve Android build-tools yolunu kontrol edin.')
