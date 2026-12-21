"""Feed connectivity is not a session calendar or a data entitlement."""
import os
import re


class Availability:
    def __init__(self):
        self.last = None

    def receive(self, payload, now):
        if not isinstance(payload, dict):
            raise ValueError()
        source = payload.get('source')
        stamp = payload.get('observed_ms')
        session = payload.get('session')
        connected = payload.get('connected')
        if (not isinstance(source,str) or not re.fullmatch('[A-Z0-9_-]{2,32}',source)
                or source != os.getenv('BIST_FEED_SOURCE') or source in {'TEST','UNVERIFIED','DEMO'}
                or type(stamp) is not int or not 0<=now-stamp<=10000
                or type(connected) is not bool or session not in ('OPEN','CLOSED','UNKNOWN','HALTED')
                or (self.last and stamp <= self.last[0])):
            raise ValueError()
        self.last = stamp, source, connected, session if connected else 'UNKNOWN'

    def state(self, now):
        source = os.getenv('BIST_FEED_SOURCE')
        state = 'AWAITING' if source else 'NOT_CONFIGURED'
        session = 'UNKNOWN'
        if self.last and self.last[1] == source:
            ts, _, connected, reported = self.last
            if not 0<=now-ts<=30000:
                state = 'TIMEOUT'
            else:
                state = 'CONNECTED' if connected else 'DISCONNECTED'
                session = reported
        return dict(connection=state, session=session, provider_connected=state=='CONNECTED')


def phase(now, symbol=None):
    """Local normalized schedule, pinned by operator after checking the BIST bulletin."""
    import hashlib
    import json
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from pathlib import Path
    path=os.getenv('BIST_CALENDAR')
    if not path:return 'UNCONFIGURED'
    try:
        raw=Path(path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=os.getenv('BIST_CALENDAR_SHA256'):return 'UNKNOWN'
        doc=json.loads(raw)
        if not re.fullmatch(r'https://(?:www\.)?borsaistanbul\.com/[^\s]+',doc['source']):return 'UNKNOWN'
        if not doc['issued_ms']<=now<doc['expires_ms']:return 'UNKNOWN'
        date=datetime.fromtimestamp(now/1000,ZoneInfo('Europe/Istanbul'))
        day=doc['days'][date.date().isoformat()]
        at=date.hour*60+date.minute
        result='CLOSED'
        previous=0
        for start,end,name in day['windows']:
            if (type(start)!=int or type(end)!=int or not previous<=start<end<=1440
                    or name not in ('OPENING','OPEN','CLOSING','HALTED','RESTRICTED')):return 'UNKNOWN'
            previous=end
            if start<=at<end:result=name
        for code,start,end in day['halts']:
            if not 0<=start<end<=1440:return 'UNKNOWN'
            if code in ('*',symbol) and start<=at<end:return 'HALTED'
        return result
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        return 'UNKNOWN'
