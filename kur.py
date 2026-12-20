#!/usr/bin/env python3
"""Isolated release installer. Never updates existing /opt/bist services."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

SOURCE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get('BIST_HOME',str(Path.home()/'.bist576'))).resolve()
ACTIVE=ROOT/'current'


def clean_env():
    return {k:v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','TZ','LC_ALL')}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clone(src,dst):
    dst.mkdir(mode=0o700,parents=True,exist_ok=False)
    for p in src.iterdir():
        if p.is_symlink() or p.name in ('__pycache__','.venv','.git') or p.name.endswith(('-wal','-shm','-journal')):
            continue
        target=dst/p.name
        if p.is_dir():
            clone(p,target)
        elif p.is_file():
            with p.open('rb') as f:
                sqlite=f.read(16)==b'SQLite format 3\0'
            if sqlite:
                reader=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
                writer=sqlite3.connect(target)
                try:
                    reader.backup(writer)
                    if writer.execute('PRAGMA integrity_check').fetchone()!=('ok',):
                        raise ValueError('SQLite kontrolü başarısız')
                finally:
                    reader.close()
                    writer.close()
            else:
                shutil.copy2(p,target)


def manifest(folder):
    return {str(p.relative_to(folder)):digest(p) for p in folder.rglob('*') if p.is_file()}


def snapshot(source,kind='managed'):
    dest=ROOT/'backups'/(kind+'-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
    clone(source.resolve(),dest/'files')
    (dest/'index.json').write_text(json.dumps(manifest(dest/'files')))
    print('Yedek',dest.name,flush=True)
    return dest


def checked(name):
    folder=ROOT/'backups'/name
    if Path(name).name!=name or name in ('.','..') or folder.is_symlink():
        raise ValueError('Geçersiz yedek adı')
    if manifest(folder/'files')!=json.loads((folder/'index.json').read_text()):
        raise ValueError('Yedek bütünlüğü bozuk')
    return folder/'files'


def switch(dest):
    tmp=ROOT/('link-'+uuid.uuid4().hex)
    tmp.symlink_to(dest)
    os.replace(tmp,ACTIVE)


def test(release):
    subprocess.run([sys.executable,'-B','-m','unittest','discover'],cwd=release/'backend',
                   env=clean_env(),check=True,timeout=180)
    # Probe using a private temporary database, without loading any actual provider config.
    subprocess.run([sys.executable,'-B','-c',"""import server,threading,http.client,json
gateway=server.Gateway(('127.0.0.1',0),server.Handler)
threading.Thread(target=gateway.serve_forever,daemon=True).start()
h=http.client.HTTPConnection('127.0.0.1',gateway.server_port,timeout=3)
h.request('GET','/health')
if json.load(h.getresponse()).get('status')!='ok':raise SystemExit(1)
gateway.shutdown()
gateway.server_close()"""],cwd=release/'backend',env=clean_env(),check=True,timeout=15)


def deploy(restore=None):
    previous=ACTIVE.resolve(strict=True) if ACTIVE.is_symlink() else None
    if previous:
        snapshot(previous)
    dest=ROOT/'releases'/uuid.uuid4().hex
    if restore:
        if not restore.startswith('managed-'):
            raise ValueError('Harici yedek yalnız ayrı dizine açılır')
        clone(checked(restore),dest)
    else:
        dest.mkdir(parents=True)
        backend=dest/'backend'
        backend.mkdir()
        for f in (SOURCE/'backend').glob('*.py'):
            shutil.copy2(f,backend/f.name)
        if previous:
            clone(previous/'data',dest/'data')
        else:
            (dest/'data').mkdir()
            config=dict(CLIENT_API_TOKEN=secrets.token_urlsafe(36),INGEST_API_TOKEN=secrets.token_urlsafe(36),
                        PORT='18081',SCAN_INTERVAL_SECONDS='2',BIST_EXPECTED_COUNT='576')
            (dest/'data'/'settings.json').write_text(json.dumps(config,indent=2))
    test(dest)
    switch(dest)
    try:
        env=configuration(dest)
        subprocess.run([sys.executable,'-B','-c','import server; from position_state import PositionState; PositionState(server._analysis.db).close()'],
                       cwd=dest/'backend',env=env,check=True,timeout=15)
    except BaseException:
        if previous:
            switch(previous)
        else:
            ACTIVE.unlink()
        raise
    print('Etkin sürüm',dest.name,'\nÖzel ayarlar',ACTIVE/'data'/'settings.json')


def configuration(dest):
    data=dest/'data'
    env=clean_env()
    values=json.loads((data/'settings.json').read_text())
    allowed=set('CLIENT_API_TOKEN INGEST_API_TOKEN BIST_UNIVERSE_FILE PORT SCAN_INTERVAL_SECONDS BIST_EXPECTED_COUNT FI_CACHE FI_METADATA FI_TOKEN_FILE FI_INTERVAL FI_BATCH FCM_PROJECT_ID FCM_DEVICE_FILE FCM_APP_ID FCM_ANDROID_KEY FCM_SENDER_ID PAIR_TOKEN PUSH_CHANNEL GOOGLE_APPLICATION_CREDENTIALS TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID'.split())
    if not set(values)<=allowed or not all(isinstance(v,str) for v in values.values()):
        raise ValueError('Ayar adlarını ve değerlerini kontrol edin')
    env.update(values)
    if min(len(values[k]) for k in ('CLIENT_API_TOKEN','INGEST_API_TOKEN'))<32 or values['CLIENT_API_TOKEN']==values['INGEST_API_TOKEN']:
        raise ValueError('Bağımsız erişim anahtarları gerekli')
    if not 1024<=int(env['PORT'])<=65535 or int(env['SCAN_INTERVAL_SECONDS'])<=0 or env['BIST_EXPECTED_COUNT']!='576':
        raise ValueError('Port, tarama aralığı veya kapsam geçersiz')
    env.setdefault('BIST_UNIVERSE_FILE',str(data/'universe.json'))
    env.setdefault('FCM_DEVICE_FILE',str(data/'device.token'))
    env.update(HOST='127.0.0.1',POSITION_DB=str(data/'positions.db'))
    return env


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['install','backup','restore','run','notify','test','archive','extract'])
    parser.add_argument('args',nargs='*')
    args=parser.parse_args()
    action=args.action
    if action=='test':
        return test(SOURCE)
    for forbidden in ('/opt/bist','/opt/bist-engine','/etc/bist','/var/lib/bist'):
        if ROOT.is_relative_to(forbidden):
            raise SystemExit('Mevcut hizmet yolları korunuyor. Ayrı bir BIST_HOME seçin.')
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    if ROOT.stat().st_uid!=os.getuid() or ROOT.stat().st_mode & 0o077:
        raise SystemExit('Kurulum dizini yalnız çalıştıran kullanıcıya açık olmalı')
    running=action in ('run','notify')
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock,(fcntl.LOCK_SH if running or action=='backup' else fcntl.LOCK_EX)|fcntl.LOCK_NB)
        if action=='install':
            deploy()
        elif action=='backup':
            snapshot(ACTIVE.resolve(strict=True))
        elif action=='archive':
            path=Path(args.args[0]).resolve(strict=True)
            if path not in map(Path,('/opt/bist/backend','/opt/bist-engine','/var/lib/bist','/etc/bist')) or ROOT.is_relative_to(path):
                raise SystemExit('Yalnız belgelenen eski hizmet dizinleri yedeklenebilir')
            snapshot(path,'external')
        elif action=='extract':
            name,path=args.args
            clone(checked(name),Path(path).resolve())
        elif action=='restore':
            deploy(args.args[0])
        else:
            dest=ACTIVE.resolve(strict=True)
            with (ROOT/(action+'.lock')).open('a') as single:
                fcntl.flock(single,fcntl.LOCK_EX|fcntl.LOCK_NB)
                env=configuration(dest)
                if action=='run':
                    sys.path.insert(0,str(dest/'backend'))
                    import feed
                    os.environ.update(env)
                    feed.universe(int(time.time()*1000))
                for f in (single,lock):
                    os.set_inheritable(f.fileno(),True)
                os.chdir(dest/'backend')
                os.execve(sys.executable,[sys.executable,'-B','server.py' if action=='run' else 'notify.py'],env)


if __name__=='__main__':
    main()
