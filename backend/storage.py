"""Persistent latest snapshots; retention of licensed data must be authorized."""
import json
import sqlite3
import threading

class SnapshotStore:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS snapshots (kind TEXT, symbol TEXT, ts INTEGER, payload TEXT, PRIMARY KEY(kind,symbol))')

    def put(self, kind, value):
        with self.lock, self.db:
            row = self.db.execute('SELECT ts,payload FROM snapshots WHERE kind=? AND symbol=?', (kind,value['symbol'])).fetchone()
            if row is not None:
                if value['exchange_ts_ms'] < row[0]:
                    return False
                if value['exchange_ts_ms'] == row[0]:
                    # Receipt time is transport metadata, not exchange event identity.
                    old = json.loads(row[1])
                    return {k:v for k,v in old.items() if k != 'received_ts_ms'} == {k:v for k,v in value.items() if k != 'received_ts_ms'}
            self.db.execute('INSERT INTO snapshots VALUES (?,?,?,?) ON CONFLICT(kind,symbol) DO UPDATE SET ts=excluded.ts,payload=excluded.payload', (kind,value['symbol'],value['exchange_ts_ms'],json.dumps(value,allow_nan=False)))
            return True

    def get(self, kind, symbol, now, max_age):
        with self.lock:
            row = self.db.execute('SELECT ts,payload FROM snapshots WHERE kind=? AND symbol=?',(kind,symbol)).fetchone()
        if row is None or not 0 <= now-row[0] <= max_age:
            return None
        return json.loads(row[1])

    def clear_market(self):
        with self.lock,self.db:
            self.db.execute("DELETE FROM snapshots WHERE kind IN ('quote','book','akde')")

    def close(self):
        with self.lock:
            self.db.close()
