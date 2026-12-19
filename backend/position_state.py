"""Persistent position evaluation; no order execution or push delivery."""
import sqlite3
from decimal import Decimal
from position_monitor import monitor

class PositionState:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS positions(id TEXT PRIMARY KEY, symbol TEXT, stop TEXT, high TEXT, target TEXT, ts INTEGER, state TEXT)')
        self.db.execute("CREATE TABLE IF NOT EXISTS position_events(seq INTEGER PRIMARY KEY, id TEXT NOT NULL, ts INTEGER NOT NULL, state TEXT NOT NULL, UNIQUE(id,ts))")
        self.db.commit()
    def add(self, ident, symbol, stop, high, target):
        s,h,t = map(lambda x: Decimal(str(x)), (stop,high,target))
        if not ident or not symbol or not all(x.is_finite() and x>0 for x in (s,h,t)) or not s<h<t:
            raise ValueError('invalid position')
        with self.db:
            self.db.execute('INSERT INTO positions VALUES(?,?,?,?,?,0,?)',(ident,symbol,str(s),str(h),str(t),'NONE'))
    def update(self, ident, symbol, ts, price, atr, multiplier, levels, *, fresh, continuous):
        if type(ts) is not int or ts<=0: raise ValueError('invalid timestamp')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            return self._update(ident, symbol, ts, price, atr, multiplier, levels, fresh=fresh, continuous=continuous)
    def _update(self, ident, symbol, ts, price, atr, multiplier, levels, *, fresh, continuous):
        row=self.db.execute('SELECT symbol,stop,high,target,ts,state FROM positions WHERE id=?',(ident,)).fetchone()
        if not row or row[0]!=symbol: raise ValueError('position mismatch')
        if ts<=row[4] or row[5] in ('STOP','TARGET'): return None
        result=monitor(price,row[1],row[2],atr,multiplier,row[3],levels,fresh=fresh,continuous=continuous)
        if result['state']=='DATA_UNAVAILABLE': return None
        self.db.execute('UPDATE positions SET stop=?,high=?,ts=?,state=? WHERE id=?',(str(result['stop']),str(result['high_water']),ts,result['state'],ident))
        if result['state'] != 'NONE' and result['state'] != row[5]:
            self.db.execute('INSERT INTO position_events(id,ts,state) VALUES(?,?,?)',(ident,ts,result['state']))
        return result
    def update_batch(self, symbol, ts, price, atr, multiplier, levels):
        if type(ts) is not int or ts <= 0: raise ValueError('invalid timestamp')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            results = []
            for ident in self.active_ids(symbol):
                result = self._update(ident, symbol, ts, price, atr, multiplier, levels, fresh=True, continuous=True)
                if result is not None:
                    results.append((ident, result))
            return results
    def active_ids(self, symbol):
        return [row[0] for row in self.db.execute("SELECT id FROM positions WHERE symbol=? AND state NOT IN ('STOP','TARGET') ORDER BY id", (symbol,))]

    def pending_review(self):
        """Terminal alarms end a plan, not the user's actual holding."""
        return self.db.execute("SELECT id,symbol,ts,state FROM positions WHERE state IN ('STOP','TARGET') ORDER BY id").fetchall()

    def history(self, ident):
        return self.db.execute("SELECT ts,state FROM position_events WHERE id=? ORDER BY seq", (ident,)).fetchall()
    def close(self): self.db.close()
