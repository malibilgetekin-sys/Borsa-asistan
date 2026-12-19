"""Optional single-user Telegram delivery from committed position events."""
import json
import os
import re
import sqlite3
import time
from http.client import HTTPSConnection
from pathlib import Path

MESSAGES = {
    'NEAR_STOP': 'Stop seviyesine en fazla üç kademe kaldı.',
    'STOP': 'Stop seviyesine ulaşıldı.',
    'TARGET': 'Hedef seviyesine ulaşıldı.',
}


def telegram(token, chat, text):
    # No redirects and no portfolio identifiers, symbols or prices.
    conn = HTTPSConnection('api.telegram.org', timeout=8)
    try:
        conn.request('POST', '/bot' + token + '/sendMessage',
                     json.dumps({'chat_id': chat, 'text': text}),
                     {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200 or json.loads(response.read(65536)).get('ok') is not True:
            raise RuntimeError('delivery not confirmed')
    finally:
        conn.close()


def deliver(db, now, send):
    """One worker only. Retry unacknowledged recent events after restart."""
    db.execute('CREATE TABLE IF NOT EXISTS notified(seq INTEGER PRIMARY KEY)')
    row = db.execute("""
        SELECT e.seq,e.state FROM position_events e
        JOIN positions p ON p.id=e.id AND p.state=e.state
        WHERE e.ts BETWEEN ? AND ? AND e.seq NOT IN (SELECT seq FROM notified)
        AND e.seq=(SELECT MAX(seq) FROM position_events WHERE id=e.id)
        ORDER BY e.seq LIMIT 1
    """, (now-60000, now)).fetchone()
    if not row or row[1] not in MESSAGES:
        return False
    send(MESSAGES[row[1]])
    with db:
        db.execute('INSERT INTO notified VALUES(?)', (row[0],))
    return True


def main():
    path = Path(os.environ['POSITION_DB'])
    token = os.environ['TELEGRAM_BOT_TOKEN']
    chat = os.environ['TELEGRAM_CHAT_ID']
    if not path.is_file() or not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+',token) or not re.fullmatch(r'[1-9][0-9]*',chat):
        raise SystemExit('Check position database and private chat configuration')
    db = sqlite3.connect(path)
    db.execute('SELECT seq FROM position_events LIMIT 1')
    while True:
        try:
            deliver(db, int(time.time()*1000), lambda text: telegram(token,chat,text))
            time.sleep(1)
        except (OSError, RuntimeError, ValueError, sqlite3.OperationalError):
            print('Bildirim doğrulanamadı. Bağlantı ve ayarları denetleyin.',flush=True)
            time.sleep(10)


if __name__ == '__main__':
    main()
