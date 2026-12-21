"""Existing systemd installation only. Original server.py remains on disk."""
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import pwd
import grp
import signal
import subprocess
import sys
import tempfile
import time

GATE = 'bist-gateway.service'
UNITS = [GATE, 'bist-notify.service', 'bist-engine.service', 'bist-api.service']
BASE = Path('/opt/bist/backend')
DROP = Path('/etc/systemd/system/bist-gateway.service.d/91-bist576.conf')
ROOT = Path('/opt/bist576-releases')
KNOWN = {'89f6c7bc16b183bf68e8b5ec8539683dbbb26fab029d4fb651d1098cc06b8e72',
         'f9de41b973a96578071522a774c35b88243f54fe818abca984fca4e358714cb3'}
HEADER = b'# BIST576 managed v1\n'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def system(*args):
    result = subprocess.run(['systemctl', *args], capture_output=True, text=True, timeout=90)
    require(result.returncode == 0, 'systemctl başarısız: '+args[0])
    return result.stdout.strip()


def inspect_units():
    for unit in UNITS:
        system('is-active', '--quiet', unit)
    timers = system('list-units', '--type=timer', '--state=active', '--plain', '--no-legend', '--no-pager')
    return {line.split()[0] for line in timers.splitlines()
            if re.search('bist|forinvest|research|kap', line.split()[0], re.I)}


def probe(port):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
    try:
        conn.request('GET', '/health')
        res = conn.getresponse()
        data = json.loads(res.read(4096))
        if res.status == 200 and isinstance(data, dict) and data.get('status') == 'ok' and data.get('service') == 'bist-assistant-gateway':
            return data
    except (OSError, ValueError, http.client.HTTPException):
        pass
    finally:
        conn.close()
    return {}


def port_for_gateway():
    pid = int(system('show', GATE, '-p', 'MainPID', '--value'))
    require(pid > 1, 'PID bulunamadı')
    sockets = set()
    for fd in Path(f'/proc/{pid}/fd').iterdir():
        try:
            sockets.add(os.readlink(fd))
        except FileNotFoundError:
            continue
    for line in Path(f'/proc/{pid}/net/tcp').read_text().splitlines()[1:]:
        fields = line.split()
        if fields[3] == '0A' and 'socket:['+fields[9]+']' in sockets:
            port = int(fields[1].split(':')[1], 16)
            if probe(port):
                return port
    raise RuntimeError('Yerel IPv4 ağ geçidi doğrulanamadı')


def stage(source, root):
    manifest = (source/'SHA256SUMS').read_bytes()
    tag = hashlib.sha256(manifest).hexdigest()
    release = Path(tempfile.mkdtemp(prefix=tag[:12]+'-', dir=root))
    (release/'backend').mkdir(mode=0o755)
    for line in manifest.decode().splitlines():
        digest, name = line.split('  ')
        require(re.fullmatch(r'backend/[a-z0-9_]+\.py|upgrade\.py|__main__\.py|KURULUM\.md', name), 'Paket yolu hatalı')
        data = (source/name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == digest, 'Paket bütünlüğü hatalı')
        (release/name).write_bytes(data)
    require((release/'backend/server.py').is_file(), 'Sunucu eksik')
    (release/'SHA256SUMS').write_bytes(manifest)
    (release/'entry.py').write_text(f"""import os, runpy, sys
sys.dont_write_bytecode = True
sys.path.insert(0, {str(release/'backend')!r})
env = os.environ
env['BIST_RELEASE'] = {tag!r}
env.setdefault('BIST_EXPECTED_COUNT', '576')
if int(env['BIST_EXPECTED_COUNT']) not in range(1,10001):
    raise SystemExit('BIST_EXPECTED_COUNT')
env.setdefault('SCAN_INTERVAL_SECONDS', '2')
for key in ('FI_CACHE','FI_TOKEN_FILE','FI_METADATA'):
    env.pop(key, None)
env['FI_EXPORT'] = {str(release/'share/research.json')!r}
runpy.run_path(sys.path[0]+'/server.py', run_name='__main__')
""")
    release.chmod(0o755)
    share = release/'share'
    share.mkdir(mode=0o750)
    if os.geteuid()==0:
        os.chown(share, 0, pwd.getpwnam('bist').pw_gid)
    unit = 'bist576-export-'+release.name+'.service'
    config = HEADER + f"""[Unit]
Wants={unit}
After={unit}
[Service]
Restart=on-failure
RestartSec=5
LogRateLimitIntervalSec=30s
LogRateLimitBurst=100
BindReadOnlyPaths={release}/entry.py:{BASE}/server.py
InaccessiblePaths=-/opt/bist/forinvest-test
""".encode()
    return tag, config


def worker_config(release):
    cmd = f'/usr/bin/python3 -I -B {release}/backend/fi_export.py {release}/share/research.json'
    return HEADER + f"""[Unit]
Description=BIST filtered research export
StopWhenUnneeded=yes
PartOf=bist-gateway.service
[Service]
Type=exec
User=root
ExecStartPre={cmd} --once
ExecStart={cmd}
Restart=on-failure
RestartSec=30
UMask=0077
NoNewPrivileges=yes
PrivateNetwork=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectHome=yes
ProtectSystem=strict
ReadWritePaths={release}/share
CapabilityBoundingSet=CAP_CHOWN CAP_DAC_READ_SEARCH
RestrictAddressFamilies=AF_UNIX
""".encode()


def atomic(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def backup(folder, old):
    folder.mkdir(mode=0o700)
    data = old if old is not None else b''
    atomic(folder/'gateway.conf',data)
    atomic(folder/'sha256',hashlib.sha256(data).hexdigest().encode())
    require(saved(folder)==old,'Yedek doğrulanamadı')


def saved(folder):
    data = (folder/'gateway.conf').read_bytes()
    require(hashlib.sha256(data).hexdigest()==(folder/'sha256').read_text(), 'Yedek bozulmuş')
    require(not data or data.startswith(HEADER), 'Yedek biçimi hatalı')
    return data or None


def restart():
    system('daemon-reload')
    system('reset-failed', GATE)
    system('restart', GATE)


def activate(drop, config, tag, port, timeout=35, worker=None):
    old = drop.read_bytes() if drop.exists() else None
    require(old is None or old.startswith(HEADER), 'Bilinmeyen systemd ayarı')
    before = inspect_units()
    print('Etkin ilgili zamanlayıcılar:', *sorted(before), flush=True)
    baseline = probe(port)
    require(baseline, 'Ön sağlık kontrolü başarısız')
    if baseline.get('release') == tag and baseline.get('scan_ok') and (b'/private/vault.env' not in config or b'/private/vault.env' in (old or b'')):
        print('Bu sürüm zaten etkin')
        return

    def verify(expected):
        end = time.monotonic()+timeout
        successes = 0
        while time.monotonic() < end:
            state = probe(port)
            if state and state.get('release') == expected and (
                    not expected or (state.get('scan_ok') and 0 < state.get('universe',0) <= 10000)):
                successes += 1
                if successes >= 3:
                    require(before <= inspect_units(), 'Zamanlayıcı kaybı')
                    return
            else:
                successes = 0
            time.sleep(0.5)
        raise RuntimeError('Ağ geçidi sağlık kontrolü başarısız')

    archive = None
    if worker:
        archive = ROOT/worker[0].stem.removeprefix('bist576-export-')/'rollback'
        backup(archive,old)
    try:
        if worker:
            atomic(worker[0], worker[1])
        atomic(drop, config)
        restart()
        verify(tag)
        if worker:
            system('is-active', '--quiet', worker[0].name)
            if b"Wants=bist-sentinel.timer" in config:system("is-active","--quiet","bist-sentinel.timer")
    except BaseException:
        try:
            atomic(drop, saved(archive) if archive else old)
            restart()
            verify(baseline.get('release'))
            if worker:
                system('stop',worker[0].name)
                worker[0].unlink(missing_ok=True)
                system('daemon-reload')
        except BaseException as exc:
            raise RuntimeError('Geri yükleme doğrulanamadı. bist-gateway servisini kontrol edin') from exc
        raise RuntimeError('Güncelleme başarısız. Önceki sürüm geri yüklendi') from None
    print('Sembol taraması, ağ geçidi ve servis kontrolleri başarılı.', tag)


def checkpoint_vault(root,account):
    # Never open service-owned SQLite files as root. Write each snapshot to a
    # root-owned, private destination through an inherited descriptor.
    source=root/'portfolio-vault'
    require(source.is_dir() and not source.is_symlink() and source.stat().st_uid==account.pw_uid,'Kasa mülkiyeti geçersiz')
    folder=Path(tempfile.mkdtemp(prefix='before-',dir=root/'private'))
    script="""import pathlib,sqlite3,sys,tempfile,os,shutil
p=pathlib.Path(sys.argv[1])
if p.is_symlink() or not p.is_file():raise ValueError()
with tempfile.TemporaryDirectory() as tmp:
    dst=pathlib.Path(tmp)/'copy'
    src=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
    db=sqlite3.connect(dst)
    src.backup(db)
    if db.execute('PRAGMA integrity_check').fetchone()!=('ok',):raise ValueError()
    db.close()
    src.close()
    with dst.open('rb') as f:shutil.copyfileobj(f,sys.stdout.buffer)
"""
    manifest=''
    for name in ('copies.sqlite','watch.sqlite'):
        db=source/name
        if not db.exists():continue
        dest=folder/name
        with dest.open('xb') as out:
            subprocess.run(['/usr/bin/python3','-I','-B','-c',script,str(db)],user=account.pw_uid,
                           group=account.pw_gid,extra_groups=[],stdout=out,check=True,timeout=90)
            os.fsync(out.fileno())
        manifest+=hashlib.sha256(dest.read_bytes()).hexdigest()+'  '+name+'\n'
    atomic(folder/'SHA256SUMS',manifest.encode())
    return folder


def enable_vault(root,account):
    """Optional activation, outside the release tree. Never copy the phone key into the zip."""
    import getpass
    folder=root/'private'
    folder.mkdir(mode=0o700,exist_ok=True)
    require(not folder.is_symlink() and folder.stat().st_uid==os.geteuid() and not folder.stat().st_mode&0o077,'Kasa ayar dizini güvenli değil')
    env=folder/'vault.env'
    db=root/'portfolio-vault'
    if not db.exists():
        db.mkdir(mode=0o700)
        os.chown(db,account.pw_uid,account.pw_gid)
    require(db.is_dir() and not db.is_symlink() and db.stat().st_uid==account.pw_uid and not db.stat().st_mode&0o077,'Kasa dizini güvenli değil')
    if env.exists():
        require(env.is_file() and not env.is_symlink() and env.stat().st_uid==os.geteuid() and not env.stat().st_mode&0o077,'Kasa ayarı güvenli değil')
    else:
        require(not env.is_symlink(),'Kasa ayarı hatalı')
        with open('/dev/tty','r') as tty:
            require(tty.isatty(),'Özel terminal gerekli')
        value=getpass.getpass('Kasa için parola yöneticisinden yeni, rastgele 40–100 harf ve rakam girin: ')
        require(re.fullmatch('[A-Za-z0-9]{40,100}',value) and len(set(value))>=16 and
                value==getpass.getpass('Aynı anahtarı tekrarlayın: '),'Kasa anahtarı doğrulanmadı')
        atomic(env,f'BIST_VAULT_TOKEN={value}\nBIST_VAULT_DIR={db}\n'.encode())
    return f'EnvironmentFile={env}\nReadWritePaths={db}\n'.encode()


def sentinel_config(release,port):
    return (HEADER+f"""[Unit]
Description=BIST local health and optional external heartbeat
[Service]
Type=oneshot
User=bist
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
InaccessiblePaths=-/opt/bist/forinvest-test
Environment=PORT={int(port)}
EnvironmentFile=-/etc/bist-sentinel.env
ExecStart=/usr/bin/python3 -I -B {release}/backend/sentinel.py
TimeoutStartSec=40
""".encode(), HEADER+b"""[Unit]
Description=BIST health timer
[Timer]
OnActiveSec=45s
OnUnitActiveSec=60s
AccuracySec=5s
""")

def main():
    require(os.geteuid() == 0 and sys.version_info >= (3,10), 'root ve Python 3.10+ gerekli')
    os.umask(0o022)
    ROOT.mkdir(exist_ok=True)
    require(not ROOT.is_symlink() and ROOT.stat().st_uid == 0 and not ROOT.stat().st_mode & 0o022, 'Güvensiz sürüm dizini')
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        server = BASE/'server.py'
        require(not server.is_symlink() and hashlib.sha256(server.read_bytes()).hexdigest() in KNOWN, 'Sunucu kaynaktan farklı. Değişiklik yapılmadı')
        require(system('show', GATE, '-p', 'WorkingDirectory', '--value') == str(BASE), 'Çalışma dizini farklı')
        require(system('show', GATE, '-p', 'User', '--value') == 'bist', 'Gateway kullanıcısı bist olmalı')
        account = pwd.getpwnam('bist')
        group = grp.getgrgid(account.pw_gid)
        require(group.gr_name == 'bist' and not set(group.gr_mem)-{'bist'} and
                not any(p.pw_gid==group.gr_gid and p.pw_name!='bist' for p in pwd.getpwall()),
                'Paylaşımsız bist grubu gerekli')
        port = port_for_gateway()
        wanted=hashlib.sha256((Path(__file__).resolve().parent/'SHA256SUMS').read_bytes()).hexdigest()
        current=probe(port)
        use_vault='--vault' in sys.argv or (DROP.exists() and b'/private/vault.env' in DROP.read_bytes())
        if use_vault:
            subprocess.run(['/usr/bin/python3','-I','-B','-c','from cryptography.hazmat.primitives.ciphers.aead import AESGCM'],check=True,timeout=10)
        vault_config=enable_vault(ROOT,account) if use_vault else b''
        if current.get('release')==wanted and current.get('scan_ok') and (not use_vault or vault_config in DROP.read_bytes()):
            inspect_units()
            unit=re.search(rb'Wants=(bist576-export-[a-z0-9_-]+\.service)',DROP.read_bytes())
            require(unit,'Aktarım servisi bulunamadı')
            system('is-active','--quiet',unit[1].decode())
            print('Bu sürüm zaten çalışıyor. Yeniden başlatılmadı.')
            return
        if use_vault:print("Özel kasa yedeği",checkpoint_vault(ROOT,account))
        DROP.parent.mkdir(exist_ok=True)
        require(not DROP.is_symlink(), 'Geçersiz ayar bağlantısı')
        tag, config = stage(Path(__file__).resolve().parent, ROOT)
        config+=vault_config
        for sig in (signal.SIGHUP, signal.SIGTERM):
            signal.signal(sig, signal.default_int_handler)
        unit = re.search(rb'Wants=(bist576-export-[a-z0-9_-]+\.service)', config)[1].decode()
        release = ROOT/unit[len('bist576-export-'):-len('.service')]
        worker = DROP.parent.parent/unit
        require(not worker.exists() and not worker.is_symlink(), 'Servis çakışması')
        snapshot = release/'share/research.json'
        subprocess.run(['/usr/bin/python3','-I','-B',release/'backend/fi_export.py',snapshot,'--once'],
                       check=True, timeout=120)
        subprocess.run(['/usr/bin/python3','-I','-c',
                        'import json,sys;json.load(open(sys.argv[1]))',snapshot],
                       user=account.pw_uid,group=group.gr_gid,extra_groups=[],check=True)
        config+=b"\n[Unit]\nWants=bist-sentinel.timer\n"
        paths=[DROP.parent.parent/('bist-sentinel.'+kind) for kind in ('service','timer')]
        for path in paths:
            require(not path.is_symlink() and (not path.exists() or path.read_bytes().startswith(HEADER)), 'Gözlem birimi çakışması')
        prior=[path.read_bytes() if path.exists() else None for path in paths]
        try:
            for path,content in zip(paths,sentinel_config(release,port)):atomic(path,content)
            activate(DROP, config, tag, port, worker=(worker,worker_config(release)))
        except BaseException:
            if prior[1] is None:
                subprocess.run(['systemctl','stop','bist-sentinel.timer'],capture_output=True,timeout=30)
            for path,content in zip(paths,prior):atomic(path,content)
            system('daemon-reload')
            raise


if __name__ == '__main__':
    main()
