"""Single operator input via stdin only; never sends an order."""
import json
import os
import re
import sys
import time
from position_state import PositionState
from research import word, number


def apply(state, record, now):
    ident=record['id']
    if not word(ident):
        raise ValueError('invalid id')
    if record['action']=='add':
        values=[record[k] for k in ('stop','high','target')]
        if not re.fullmatch('[A-Z0-9.]{2,20}',record['symbol']) or not all(map(number,values)):
            raise ValueError('invalid plan')
        state.add(ident,record['symbol'],*values)
    elif record['action']=='confirm_exit' and record['ts']<=now:
        state.confirm_exit(ident,*(record[k] for k in ('ts','price','target','stop','lots','buy','sell')))
    else:
        raise ValueError('invalid action or future exit')


if __name__=='__main__':
    os.umask(0o077)
    db=PositionState(os.environ['POSITION_DB'])
    try:
        apply(db,json.load(sys.stdin),int(time.time()*1000))
    finally:
        db.close()
