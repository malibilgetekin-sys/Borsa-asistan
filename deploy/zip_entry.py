"""Executable server archive, invoked with isolated Python."""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

if sys.argv[1:] not in ([],['--vault']): raise SystemExit('Geçersiz seçenek')
with tempfile.TemporaryDirectory(prefix='bist576-') as tmp:
    with zipfile.ZipFile(sys.argv[0]) as archive:
        archive.extractall(tmp)
    sys.exit(subprocess.call([sys.executable,'-I','-B',Path(tmp)/'upgrade.py',*sys.argv[1:]]))
