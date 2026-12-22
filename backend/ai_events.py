"""Local admission control for optional explanations. No network, alert or order path."""
from collections import OrderedDict
from hashlib import sha256
from threading import Lock


class Admission:
    """One active evaluation. Discard stale events rather than queue behind a model."""

    def __init__(self):
        self._lock = Lock()
        self._seen = OrderedDict()
        self._busy = None
        self._quota = False

    def reserve(self, kind, identity, revision, now, expires, *, verified, connected, opened):
        if (kind not in ('question','opportunity','stop_change','broker_turn','cycle','cancel')
                or verified is not True or type(now) is not int or type(expires) is not int
                or not 0 < now < expires or not identity or not revision
                or (kind != 'question' and (connected is not True or opened is not True))):
            return None
        # Local fingerprint only. Never log the question, symbol or portfolio.
        key = sha256(repr((kind,identity,revision)).encode()).digest()
        if not self._lock.acquire(False):
            return None
        try:
            if self._quota or self._busy or self._seen.get(key,0)>now:
                return None
            self._seen[key] = now + (30000 if kind=='question' else 600000)
            self._seen.move_to_end(key)
            if len(self._seen)>512:
                self._seen.popitem(last=False)
            ticket = object()
            self._busy = ticket, revision, expires, now
            return ticket
        finally:
            self._lock.release()

    def finish(self, ticket, revision, now, *, status, validated):
        with self._lock:
            if not self._busy or self._busy[0] is not ticket:
                return False
            _, initial, expires, start = self._busy
            self._busy = None
            if status == 429:
                self._quota = True
            return (status == 200 and validated is True and initial == revision
                    and start <= now < min(expires,start+3000))


def material_changes(before, after, now):
    """Consume cost_cycle.Monitor snapshots after deterministic risk processing."""
    if (not after or not after.get('source') or not 0 < after.get('timestamp',0) <= now
            or now >= after.get('expires',0)
            or after['timestamp'] <= before.get('timestamp',0)
            or after.get('status') in ('STOP','NEAR_STOP')):
        return ()
    changes = []
    risk = after.get('risk') or {}
    if risk.get('previous') is not None and risk.get('stop') is not None and risk['stop']>risk['previous']:
        changes.append(('stop_change',risk['stop']))
    if after.get('status') != before.get('status'):
        if after.get('status') == 'İPTAL':
            changes.append(('cancel','İPTAL'))
        elif after.get('scenarios') and after['status'] in ('İZLE','YENİDEN ALIM İZLE'):
            changes.append(('cycle',after['status']))
    curr, prev = after.get('broker_context') or {}, before.get('broker_context') or {}
    if (curr.get('code') and curr['code']==prev.get('code') and before.get('source')==after['source']
            and 0 < prev.get('ts',0)<curr.get('ts',0)<=now<curr.get('expires',0)
            and curr['ts']<prev.get('expires',0) and curr['net']*prev['net']<0):
        changes.append(('broker_turn',(curr['code'],curr['net']>0)))
    return tuple(changes)
