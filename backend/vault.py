"""Single owner opaque backups. SQLite serializes competing writes."""
import sqlite3,base64,hashlib,os,stat
from pathlib import Path


def handle(data):
    directory=Path(os.environ['BIST_VAULT_DIR'])
    info=directory.lstat()
    if not directory.is_absolute() or not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode&0o077:
        raise ValueError()
    db=sqlite3.connect(directory/'copies.sqlite',timeout=2)
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS copies(id INTEGER PRIMARY KEY,rev TEXT,body TEXT)')
            row=db.execute('SELECT rev,body FROM copies ORDER BY id DESC LIMIT 1').fetchone()
            if data['op']=='store':
                encoded=data['data']
                raw=base64.b64decode(encoded,validate=True)
                if not raw.startswith(b'BST1') or not 48<len(raw)<=190000:
                    raise ValueError()
                digest=hashlib.sha256(raw).hexdigest()
                if not row or digest!=row[0]:
                    if data['base']!=(row[0] if row else ''):
                        return 409,{'error':'conflict'}
                    db.execute('INSERT INTO copies(rev,body) VALUES(?,?)',(digest,encoded))
                    db.execute('DELETE FROM copies WHERE id NOT IN (SELECT id FROM copies ORDER BY id DESC LIMIT 10)')
                    row=(digest,encoded)
            elif data['op']!='read':
                raise ValueError()
            if not row:
                return 404,{'error':'empty'}
            return 200,dict(revision=row[0],data=row[1])
    finally:
        db.close()
