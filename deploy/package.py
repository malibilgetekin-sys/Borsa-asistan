"""Build the exact allowlisted tree uploaded to Actions."""
import hashlib
from pathlib import Path
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
target = root / 'build/BIST-Server-576'
target.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
    stage = Path(tmp)
    files = {'upgrade.py': root/'deploy/upgrade.py', 'KURULUM.md': root/'deploy/KURULUM.md'}
    files['__main__.py'] = root/'deploy/zip_entry.py'
    for p in (root/'backend').glob('*.py'):
        if not p.name.startswith('test_') and p.name != 'contract_test.py':
            files['backend/'+p.name] = p
    manifest = ''
    for name, source in sorted(files.items()):
        data = source.read_bytes()
        if name.endswith('.py'):
            compile(data, name, 'exec')
        dest = stage/name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
        manifest += hashlib.sha256(data).hexdigest()+'  '+name+'\n'
    (stage/'SHA256SUMS').write_text(manifest)
    if target.exists():
        target.rename(target.parent/('previous-'+stage.name))
    stage.rename(target)
with zipfile.ZipFile(target.with_suffix('.zip'), 'w', zipfile.ZIP_DEFLATED) as archive:
    for p in sorted(target.rglob('*')):
        if p.is_file():
            archive.write(p, p.relative_to(target))
print(hashlib.sha256(manifest.encode()).hexdigest())
