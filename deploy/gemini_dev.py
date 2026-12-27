"""Development only. No host data, client prompts or production authorization."""
import time
from threading import Event

from gemini_fixtures import COMBINED, snapshot
from gemini_review import Reviewer

CYCLE = 'Maliyet senaryosunda net avantaj ve lot artışı nedir?'
QUESTIONS = frozenset([CYCLE, *(q for q, _ in COMBINED)])


def session():
    rows = snapshot(time.time_ns() // 1000000)
    # Identity binds permission to these exact immutable synthetic records.
    client = Reviewer(lambda q, records: q in QUESTIONS and records is rows)
    return client, rows


if __name__ == '__main__':
    import json
    client, rows = session()
    ready = Event()
    started = time.monotonic()
    sent = client.submit('question', COMBINED[0][0], 'ABC', lambda: rows,
                         {'BofA net lot': {'aşağı'}, 'teknik trend': {'yukarı'}},
                         lambda reply: ready.set() if reply.get('model') else None,
                         connected=True, opened=True)
    received = sent and ready.wait(max(0, 3 - (time.monotonic() - started)))
    elapsed = time.monotonic() - started
    accepted = received and elapsed < 3
    print(json.dumps(dict(profile='synthetic', model='gemini-3.1-flash-lite',
                          submitted=sent, validated=accepted, seconds=elapsed)))
    raise SystemExit(0 if accepted else 1)
