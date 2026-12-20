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
