"""Persistent alarm transitions, independent of push delivery."""
import sqlite3

class AlarmHistory:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript('''CREATE TABLE IF NOT EXISTS alarm_state(id TEXT PRIMARY KEY, ts INTEGER NOT NULL, state TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS alarm_events(seq INTEGER PRIMARY KEY, id TEXT NOT NULL, ts INTEGER NOT NULL, state TEXT NOT NULL, UNIQUE(id,ts));''')

    def record(self, alarm_id, ts, state):
        if not isinstance(alarm_id,str) or not alarm_id.strip() or type(ts) is not int or ts <= 0 or state not in {'NONE','NEAR_STOP','STOP','TARGET','DATA_UNAVAILABLE'}:
            raise ValueError('invalid alarm event')
        if state == 'DATA_UNAVAILABLE':
            return False
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old = self.db.execute('SELECT ts,state FROM alarm_state WHERE id=?',(alarm_id,)).fetchone()
            if old and (ts <= old[0] or old[1] in {'STOP','TARGET'}):
                return False
            self.db.execute('INSERT INTO alarm_state VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET ts=excluded.ts,state=excluded.state',(alarm_id,ts,state))
            if state == 'NONE' or (old and old[1] == state):
                return False
            self.db.execute('INSERT INTO alarm_events(id,ts,state) VALUES(?,?,?)',(alarm_id,ts,state))
            return True

    def history(self, alarm_id):
        return self.db.execute('SELECT ts,state FROM alarm_events WHERE id=? ORDER BY seq',(alarm_id,)).fetchall()

    def close(self):
        self.db.close()
