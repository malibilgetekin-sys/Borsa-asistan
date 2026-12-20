"""Read only the installed base APK. Optional local portfolio copy for debug builds."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

APP = 'com.kisiselborsa.asistani'


def adb(*args):
    return subprocess.run(['adb', *args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=90).stdout


def apk_path(output):
    paths = [line[8:] for line in output.decode().splitlines()
             if line.startswith('package:/') and line.endswith('/base.apk')]
    if len(paths)!=1 or not re.fullmatch(r'/[a-zA-Z0-9/_.+=~-]+/base\.apk',paths[0]):
        raise ValueError()
    return paths[0]


def portfolio(raw):
    if len(raw)>4*1024*1024 or b'<!DOCTYPE' in raw.upper():
        raise ValueError()
    root=ET.fromstring(raw)
    nodes=root.findall("./string[@name='items']")
    if root.tag!='map' or len(nodes)!=1:
        raise ValueError()
    rows=json.loads(nodes[0].text)
    if not isinstance(rows,list) or not rows:
        raise ValueError()
    result={'schema':1,'items':[]}
    seen=set()
    for row in rows:
        code=row['code']
        if not re.fullmatch('[A-Z0-9.]{3,12}',code) or code in seen:
            raise ValueError()
        seen.add(code)
        for name in ('lot','cost'):
            n=row[name]
            if type(n) not in (int,float) or not math.isfinite(n) or n<=0:
                raise ValueError()
        if row['lot']!=int(row['lot']) or row['lot']>2**53-1:
            raise ValueError()
        result['items'].append({key:row[key] for key in ('code','lot','cost')})
    for name in ('buyFeeRate','sellFeeRate'):
        node=root.find("./float[@name='%s']"%name)
        if node is not None:
            fee=float(node.attrib['value'])
            if not 0<=fee<1:
                raise ValueError()
            result[name]=fee
    return json.dumps(result,allow_nan=False).encode()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--portfoy', action='store_true')
    args=parser.parse_args()
    os.umask(0o077)
    if args.portfoy:
        raw=adb('exec-out','run-as',APP,'cat','shared_prefs/portfolio.xml')
        data=portfolio(raw)
        with Path('BIST-ozel-portfoy.json').open('xb') as out:
            out.write(data)
        print('Yerel portföy kopyası oluşturuldu. Bu dosyayı paylaşmayın.')
    else:
        remote=apk_path(adb('shell','pm','path',APP))
        dest=Path('BIST-kurulu-base.apk')
        with dest.open('xb') as out:
            out.write(adb('exec-out','cat',remote))
        with zipfile.ZipFile(dest) as z:
            if 'AndroidManifest.xml' not in z.namelist() or z.testzip():
                raise ValueError()
        print('BIST-kurulu-base.apk alındı. Telefonda değişiklik yapılmadı.')


if __name__=='__main__':
    try:
        main()
    except FileExistsError:
        sys.exit('Dosya zaten var. Boş bir yerel klasör kullanın.')
    except Exception:
        sys.exit('Okuma tamamlanamadı. Tek bir yetkili cihaz ve ADB gerekir. Portföy kopyası yalnız debug sürümlerinde desteklenir. Eski uygulamayı kaldırmayın.')
