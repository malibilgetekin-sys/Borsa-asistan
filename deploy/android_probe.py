"""One pass over a dedicated, empty StockTicker emulator. No market publication."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from android_ui import StockTicker


def run(serial):
    app=StockTicker(serial)
    try:
        app.connect()
        start=time.monotonic()
        cards=app.cards(app.screen())
        print(json.dumps(dict(seconds=time.monotonic()-start,visible=len(cards),
                              zero=sum(price=='$0.00' for _,price in cards.values()),
                              verified_live=0)),flush=True)
        for symbol in ('MSFT','AAPL'):
            if symbol in cards:
                start=time.monotonic()
                app.detail(symbol)
                print(json.dumps(dict(symbol=symbol,navigation_seconds=time.monotonic()-start,
                                      live=False)),flush=True)
    finally:
        app.close()


if __name__=='__main__':
    run(sys.argv[1])
