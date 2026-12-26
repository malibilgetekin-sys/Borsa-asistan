#!/usr/bin/env python3
"""Small, dependency-free authenticated market-data gateway.

This is an integration boundary, not a Matriks connector. A licensed provider
adapter must authenticate to Matriks, decode its official protobuf messages,
then POST normalized events to the private ingest endpoints.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path
import continuity, explain, copy, broker_learning
import push, vault, cost_cycle, opportunity_alerts
import observability
from availability import Availability
import feed
import catalog
from bisect import bisect_right
from operator import itemgetter
_unsorted=set()
_stamp=itemgetter("exchange_ts_ms")
import forinvest
import watchlist
import hmac
import json
import os
import re
import threading
import time
import availability as schedule
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from storage import SnapshotStore
from position_state import PositionState
from combined_scan import scan
from research import Research
from depth import assemble, required as required_depth
from analysis_service import AnalysisService

SYMBOL_RE = re.compile(r"^[A-Z0-9.]{2,20}$")
MAX_BODY = 256 * 1024
MAX_AGE_MS = int(os.getenv("MAX_MARKET_DATA_AGE_MS", "3000"))
CLIENT_TOKEN = os.getenv("CLIENT_API_TOKEN", "")
INGEST_TOKEN = os.getenv("INGEST_API_TOKEN", "")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8080"))

_lock = threading.RLock()
# Disk retention is opt-in pending provider licensing.
_store = SnapshotStore(os.getenv("SNAPSHOT_DB", ":memory:"))
_quotes: dict[str, dict[str, Any]] = {}
_books: dict[str, dict[str, Any]] = {}
_trades: dict[str, list[dict[str, Any]]] = {}
_research = Research()
_collector = forinvest.Collector()
_analysis = AnalysisService(_research, os.getenv('POSITION_DB'))
_position_pipeline = _analysis
_counters = {"quotes_received": 0, "books_received": 0, "trades_received": 0, "rejected": 0}


# Optional, bounded RAM history of experimental pressure, never executable orders.
_history = deque(maxlen=60)


_availability=Availability()
_akde={}
_generation=0
_scan_health={'errors':0,'consecutive_errors':0,'last_success_ms':None}


def invalidate_stream():
    global _generation
    with _lock:
        _generation+=1
        if _persistent:_persistent.outside={}
        _alerts.review({},time.time_ns()//1000000,cost_sender())
        _cost.latest.clear()
        _cost.pending.clear()
        if _persistent:_persistent.save()
        _quotes.clear()
        _books.clear()
        _akde.clear()
        if _analysis.brokers:_analysis.brokers.invalidate()
        _trades.clear()
        _unsorted.clear()
        _analysis.previous_books.clear()
        _analysis.anchors.clear()
        for key in list(_research.latest):
            if key[1]=='context':
                del _research.latest[key]
        _store.clear_market()


def current_scan():
    now=int(time.time()*1000)
    symbols,mode=feed.universe(now)
    with _lock:
        now=int(time.time()*1000)
        for symbol,rows in list(_trades.items()):
            if symbol in _unsorted:
                rows[:]=[t for t in rows if t['exchange_ts_ms']>now-60000]
            elif rows and rows[0]['exchange_ts_ms']<=now-60000:
                del rows[:bisect_right(rows,now-60000,key=_stamp)]
            if not rows:
                del _trades[symbol]
                _unsorted.discard(symbol)
        generation=_generation
        quotes=_quotes.copy()
        books=_books.copy()
        trades={}
        for s,rows in _trades.items():
            if s in _unsorted or len(rows)>=1000 or _analysis.verify is not None:
                trades[s]=tuple(rows)
            else:
                from bisect import bisect_left
                trades[s]=tuple(rows[bisect_left(rows,now-MAX_AGE_MS,key=_stamp):])
        candidates=_analysis.shortlist(symbols,quotes,books,trades,now,MAX_AGE_MS)
    result=scan(quotes,books,trades,now,MAX_AGE_MS,symbols)
    with _lock:
        if generation!=_generation or int(time.time()*1000)-now>MAX_AGE_MS:
            raise ValueError("expired snapshot")
    fresh=sum(1 for s in symbols if s in quotes and 0<=now-quotes[s]['exchange_ts_ms']<=MAX_AGE_MS)
    result.update(universe_mode=mode,fresh_quotes=fresh,missing_quotes=len(symbols)-fresh,
                  candidates=candidates)
    return result


def record_scan():
    with _lock:
        generation = _generation
    result = current_scan()
    sample = {k: result[k] for k in ("observed_ms", "covered", "universe_size",
                                      "buy_pressure", "sell_pressure", "provider_verified", "candidates")}
    with _lock:
        if generation != _generation or not 0 <= time.time_ns()//1000000 - sample["observed_ms"] <= MAX_AGE_MS:
            raise ValueError("expired snapshot")
        _history.append(sample)
        outside_alerts(sample)
    return sample


def scan_cycle():
    try:
        result=record_scan()
    except Exception:
        with _lock:
            _scan_health['errors']+=1
            _scan_health['consecutive_errors']+=1
        return False
    with _lock:
        _scan_health.update(universe_size=(result or {}).get("universe_size"),last_success_ms=int(time.time()*1000),consecutive_errors=0)
    return True


def periodic_scan(interval,stop):
    while not stop.is_set():
        start=time.monotonic()
        ok=scan_cycle()
        delay=interval if ok else min(60,2**min(6,_scan_health['consecutive_errors']))
        stop.wait(max(.1,delay-(time.monotonic()-start)))


class ValidationError(ValueError):
    pass


_persistent=None
_cost=cost_cycle.Monitor()
_alerts=opportunity_alerts.Alerts()


def cost_sender():
    if os.getenv('BIST_COST_PUSH')!='1':return None
    return _persistent or (lambda text:push.Firebase()(text))


def outside_alerts(sample):
    now=time.time_ns()//1000000
    if not _cost.rows or now>=_cost.until:
        _alerts.active.clear()
        if _persistent:_persistent.outside={}
        return
    rows=[]
    for item in sample.get('candidates',{}).get('up',[]):
        symbol=item['symbol']
        try:catalog.active(symbol)
        except ValueError:continue
        if symbol not in _cost.rows and item.get('status')=='AL':
            rows.append(_analysis.report(symbol,_quotes,_books,_trades,now,MAX_AGE_MS))
    cash=sum(x['budget'] for x in _cost.rows.values())*10
    selected=opportunity_alerts.select(rows,_cost.rows,now,cash)
    if _persistent:_persistent.outside=selected
    _alerts.review(selected,now,cost_sender())



def observe_brokers(symbol,now):
    learner=_analysis.brokers
    if learner is None:return
    q,a=_quotes.get(symbol),_akde.get(symbol)
    try:
        if not q or not a:return
        ctx=_analysis.evidence(symbol,q,now,MAX_AGE_MS)
        if not (ctx and ctx.get('continuous') and _analysis.verify and
                _analysis.verify(q,ctx,a,'broker_window') is True):
            learner.latest.pop(symbol,None)
            return
        learner.observe(symbol,catalog.active(symbol)['isin'],q,a,ctx['session'],now,MAX_AGE_MS)
    except Exception:
        # Broker enrichment must never interrupt critical stop processing.
        learner.latest.pop(symbol,None)
        learner.cache.clear()
        _collector.status['broker_errors']=_collector.status.get('broker_errors',0)+1


def cost_update(symbol,now):
    send=(lambda text:push.Firebase()(text)) if os.getenv("BIST_COST_PUSH")=="1" else None
    if symbol not in _cost.rows:return
    try:catalog.active(symbol)
    except ValueError:
        _cost.latest.pop(symbol,None)
        _cost.pending.pop(symbol,None)
        return
    _cost.update(symbol,_analysis,_quotes,_books,_trades,_akde,now,MAX_AGE_MS,_persistent if _persistent and send else send)
    if _persistent:_persistent.remember(symbol,now)
    if _persistent and send:_persistent.evaluate_alert(symbol,now)
    if _persistent:_persistent.save()


def accept_quote(payload):
    """Called under gateway lock; retry identical quotes if monitoring failed."""
    value = validate_quote(payload)
    reference=os.getenv("BIST_REFERENCE_SOURCE")
    if reference:
        try:
            other=validate_quote(payload.get("reference"))
            if not feed.corroborate(value,other,reference,time.time_ns()//1000000,MAX_AGE_MS):
                raise ValidationError("reference mismatch")
        except ValidationError:
            invalidate_stream()
            raise
    if not _store.put("quote", value):
        raise ValidationError("out-of-order or conflicting quote")
    _quotes[value["symbol"]] = value
    _counters["quotes_received"] += 1
    if _position_pipeline is not None:
        _position_pipeline.on_quote(value, int(time.time()*1000), MAX_AGE_MS)
    observe_brokers(value["symbol"],time.time_ns()//1000000)
    cost_update(value["symbol"],time.time_ns()//1000000)
    return value


def _number(value: Any, field: str, *, positive: bool = False, nonnegative: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be numeric")
    if abs(value)>10**18:
        raise ValidationError("number out of range")
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValidationError(f"{field} must be finite")
    if positive and value <= 0:
        raise ValidationError(f"{field} must be positive")
    if nonnegative and value < 0:
        raise ValidationError(f"{field} must be nonnegative")
    return value


def _symbol(value: Any) -> str:
    if not isinstance(value, str):
        raise ValidationError("symbol must be text")
    symbol = value.strip().upper()
    if not SYMBOL_RE.fullmatch(symbol):
        raise ValidationError("invalid symbol")
    return symbol


def _timestamps(payload: dict[str, Any]) -> tuple[int, int]:
    exchange_ts = payload.get("exchange_ts_ms")
    received_ts = payload.get("received_ts_ms", int(time.time() * 1000))
    if isinstance(exchange_ts, bool) or not isinstance(exchange_ts, int):
        raise ValidationError("exchange_ts_ms must be an integer")
    if isinstance(received_ts, bool) or not isinstance(received_ts, int):
        raise ValidationError("received_ts_ms must be an integer")
    now = int(time.time() * 1000)
    if exchange_ts > now or received_ts > now + 1000:
        raise ValidationError("future timestamp")
    if now - exchange_ts > MAX_AGE_MS:
        raise ValidationError("stale market data")
    if abs(received_ts - now) > 60_000:
        raise ValidationError("invalid receive timestamp")
    if exchange_ts > received_ts + 1000:
        raise ValidationError("exchange timestamp is later than receive timestamp")
    return exchange_ts, received_ts


def _source(payload):
    value = payload.get("source", "UNVERIFIED")
    if not isinstance(value, str) or not value.strip() or len(value)>40 or value!=value.strip():
        raise ValidationError("invalid source")
    return value


def validate_quote(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("quote must be an object")
    symbol = _symbol(payload.get("symbol"))
    if payload.get("status") != "LIVE":
        raise ValidationError("only LIVE quotes are accepted")
    exchange_ts, received_ts = _timestamps(payload)
    last = _number(payload.get("last"), "last", positive=True)
    bid = _number(payload.get("bid"), "bid", nonnegative=True)
    ask = _number(payload.get("ask"), "ask", nonnegative=True)
    volume = _number(payload.get("volume"), "volume", nonnegative=True)
    if bid and ask and bid > ask:
        raise ValidationError("crossed best bid/ask")
    if bid and ask and (ask - bid) / ((ask + bid) / 2) > 0.10:
        raise ValidationError("spread exceeds 10 percent safety ceiling")
    return {"symbol": symbol, "status": "LIVE", "last": last, "bid": bid, "ask": ask,
            "volume": volume, "exchange_ts_ms": exchange_ts, "received_ts_ms": received_ts,
            "source": _source(payload)}


def validate_book(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("order book must be an object")
    symbol = _symbol(payload.get("symbol"))
    if payload.get("status") != "LIVE":
        raise ValidationError("only LIVE order books are accepted")
    exchange_ts, received_ts = _timestamps(payload)
    bids, asks = payload.get("bids"), payload.get("asks")
    if not isinstance(bids, list) or not isinstance(asks, list) or len(bids) != required_depth() or len(asks) != required_depth():
        raise ValidationError("both sides must match configured depth")
    def side(levels: list[Any], is_bid: bool) -> list[dict[str, float]]:
        result = []
        previous = None
        for item in levels:
            if not isinstance(item, dict):
                raise ValidationError("invalid book level")
            price = _number(item.get("price"), "level price", positive=True)
            quantity = _number(item.get("quantity"), "level quantity", positive=True)
            if previous is not None and ((is_bid and price >= previous) or (not is_bid and price <= previous)):
                raise ValidationError("book levels are not strictly ordered")
            previous = price
            result.append({"price": price, "quantity": quantity})
        return result
    bid_levels, ask_levels = side(bids, True), side(asks, False)
    if bid_levels[0]["price"] >= ask_levels[0]["price"]:
        raise ValidationError("crossed order book")
    return {"symbol": symbol, "status": "LIVE", "bids": bid_levels, "asks": ask_levels,
            "exchange_ts_ms": exchange_ts, "received_ts_ms": received_ts,
            "source": _source(payload)}


def _execution_id(value):
    if value is None: return None
    if not isinstance(value, str) or not value.strip() or len(value)>128:
        raise ValidationError("invalid execution_id")
    return value


def validate_trade(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError("trade must be an object")
    symbol = _symbol(payload.get("symbol"))
    if payload.get("status") != "LIVE":
        raise ValidationError("only LIVE trades are accepted")
    exchange_ts, received_ts = _timestamps(payload)
    side = payload.get("aggressor_side", "UNKNOWN")
    if side not in ("BUY", "SELL", "UNKNOWN"):
        raise ValidationError("invalid aggressor_side")
    return {"symbol": symbol, "status": "LIVE",
            "price": _number(payload.get("price"), "price", positive=True),
            "quantity": _number(payload.get("quantity"), "quantity", positive=True),
            "execution_id": _execution_id(payload.get("execution_id")),
            "aggressor_side": side, "exchange_ts_ms": exchange_ts,
            "received_ts_ms": received_ts, "source": _source(payload)}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("duplicate JSON key")
        result[key] = value
    return result

def _reject_constant(value):
    raise ValidationError("non-finite JSON constant")


def accept_record(record):
    path,payload=record
    with _lock:
        if path == "/internal/v1/feed-status":
            try:
                _availability.receive(payload, time.time_ns()//1000000)
            except ValueError:
                raise ValidationError("invalid feed status") from None
            if not payload['connected'] or payload['session']!='OPEN' or schedule.phase(time.time_ns()//1000000) not in ('OPEN','UNCONFIGURED'):
                invalidate_stream()
            return dict(symbol=None)
        if path=="/internal/v1/depth-parts":
            try:
                payload=assemble(payload)
            except ValueError as exc:
                raise ValidationError("incomplete or mixed depth snapshot") from exc
            path="/internal/v1/order-book"
        if path in ("/internal/v1/quote","/internal/v1/order-book","/internal/v1/depth-parts",
                    "/internal/v1/trade","/internal/v1/akde") and os.getenv('BIST_FEED_SOURCE'):
            state = _availability.state(time.time_ns()//1000000)
            if (not isinstance(payload,dict) or payload.get('source')!=os.getenv('BIST_FEED_SOURCE')
                    or schedule.phase(time.time_ns()//1000000,payload.get('symbol')) not in ('OPEN','UNCONFIGURED')
                    or state['session']!='OPEN' or not state['provider_connected']):
                raise ValidationError("inactive market feed")
        if path in ("/internal/v1/order-book","/internal/v1/trade","/internal/v1/akde","/internal/v1/depth-parts") and not feed.compare_stream(path.split("/")[-1],payload,os.getenv("BIST_REFERENCE_SOURCE"),time.time_ns()//1000000,MAX_AGE_MS):
            invalidate_stream()
            raise ValidationError("reference stream mismatch")
        if path == "/internal/v1/quote":
            value = accept_quote(payload)
        elif path == "/internal/v1/akde":
            if not isinstance(payload,dict) or payload.get("status")!="LIVE":
                raise ValidationError("instant report required")
            stamp,received=_timestamps(payload)
            symbol=_symbol(payload.get("symbol"))
            source=_source(payload)
            entries=payload.get("entries")
            if not isinstance(entries,list) or not 1<=len(entries)<=500 or source=="UNVERIFIED":
                raise ValidationError("missing broker data")
            result={}
            lots={}
            for row in entries:
                if not isinstance(row,list) or len(row)!=3 or not isinstance(row[0],str) or not re.fullmatch(r"[A-Z0-9._-]{1,32}",row[0]) or row[0] in result:
                    raise ValidationError("invalid broker")
                buy=_number(row[1],"buy lots",nonnegative=True)
                sell=_number(row[2],"sell lots",nonnegative=True)
                result[row[0]]=buy-sell
                lots[row[0]]=[buy,sell]
            window=payload.get("window_ms")
            if window is not None and (type(window) is not int or window<=0):
                raise ValidationError("invalid window")
            try:
                leaders=broker_learning.leaders(lots,payload.get("buy_try"))
            except ValueError as exc:
                raise ValidationError("invalid broker amount") from exc
            value=dict(symbol=symbol,source=source,exchange_ts_ms=stamp,received_ts_ms=received,
                       net=sorted(result.items(),key=lambda x:-abs(x[1])))
            value['net']=[list(pair) for pair in value['net']]
            value.update(lots=lots,window_ms=window,buy_try=payload.get("buy_try"),leaders=leaders)
            if not _store.put("akde",value):
                raise ValidationError("conflicting distribution")
            _akde[symbol]=value
            now=time.time_ns()//1000000
            observe_brokers(symbol,now)
            if _analysis.brokers and symbol in _analysis.brokers.latest:
                cost_update(symbol,now)
        elif path == "/internal/v1/research":
            try:
                payload["symbol"] = _symbol(payload["symbol"])
                value = _research.ingest(payload, int(time.time()*1000))
                if value.get('kind') in ('KAP','NEWS','EKAP','ECONOMY') and value['symbol'] in _cost.rows and time.time()*1000<_cost.until:
                    if value['source'] in os.getenv('BIST_NEWS_SOURCES','').split(','):
                        _alerts.news(value,time.time_ns()//1000000,cost_sender())
            except (KeyError, ValueError, TypeError, ArithmeticError) as exc:
                raise ValidationError("invalid research record") from exc
        elif path in ("/internal/v1/order-book","/internal/v1/depth-parts"):
            value = validate_book(payload)
            if not _store.put("book", value):
                raise ValidationError("out-of-order order book")
            _analysis.remember_book(value,_books.get(value["symbol"]))
            _books[value["symbol"]] = value
            _counters["books_received"] += 1
        elif path == "/internal/v1/trade":
            value = validate_trade(payload)
            bucket = _trades.setdefault(value["symbol"], [])
            if len(bucket)>=999:
                cutoff=int(time.time()*1000)-60000
                bucket[:]=[t for t in bucket if t["exchange_ts_ms"]>cutoff]
            if bucket and _stamp(value)<_stamp(bucket[-1]):_unsorted.add(value['symbol'])
            bucket.append(value)
            del bucket[:-1000]
            _counters["trades_received"] += 1
        else:
            return None
        return value


_published = {}
_fi_previews = {}
_fi_snapshots = {}


def load_export():
    now = time.time_ns()//1000000
    symbols = set(feed.universe(now)[0])
    data = json.loads(Path(os.environ['FI_EXPORT']).read_bytes())
    if not 0 <= now-data['updated_ms'] <= 300000:
        raise ValueError('ForInvest aktarımı eski')
    fresh = Research()
    for row in data['rows']:
        if row['symbol'] in symbols and row['kind'] in ('financial','custody'):
            fresh.ingest(row, now)
    with _lock:
        for event in data.get('events',[]):
            if event['symbol'] in symbols and event['kind'] in ('KAP','NEWS'):
                try:
                    _research.ingest(event,now)
                except ValueError:
                    _collector.status['errors'] += 1
        _fi_previews.clear()
        _fi_snapshots.clear()
        _fi_snapshots.update({s:v for s,v in data.get('snapshots',{}).items() if s in symbols
                              and 0<=now-v['exchange_ts_ms']<=7*86400000})
        _fi_previews.update({s:v for s,v in data.get('previews',{}).items() if s in symbols})
        for key, prior in _published.items():
            if key not in fresh.latest and _research.latest.get(key) is prior:
                del _research.latest[key]
        _published.clear()
        for row in data['rows']:
            key = row['symbol'], row['kind']
            if key not in fresh.latest:
                continue
            try:
                _published[key] = _research.ingest(row, now)
            except ValueError:
                _collector.status['errors'] += 1
        accepted={s for s,k in _published if k=='financial'}
        pending=symbols.intersection(data['pending'])-accepted
        rejected=((symbols.intersection(data.get('rejected_financial',[]))) |
                  {s for s,k in fresh.latest if k=='financial' and s not in accepted})-pending-accepted
        _collector.status.update(last_cycle_ms=now, universe=len(symbols),
            financial_missing=len(symbols-accepted-pending-rejected),financial_rejected=len(rejected),
            pending_fields={s:_fi_previews[s].get('required',[]) for s in sorted(pending) if s in _fi_previews},
            accepted=len(_published), metadata_pending=len(pending),
            financial=sum(k[1]=='financial' for k in _published), rejected=data['rejected'],
            custody=sum(k[1]=='custody' for k in _published),
            metadata_fields={key:sum(key in v.get('required',[]) for v in _fi_previews.values())
                             for key in ('currency','unit','calendar_ytd','sector','format')},
            flow_metrics=data.get('flow_metrics',{}),export_ms=data['updated_ms'], export_ok=True)


def follow_export(stop):
    while not stop.wait(30):
        try:
            load_export()
        except (OSError, ValueError, KeyError, TypeError, ArithmeticError):
            with _lock:
                for key, prior in _published.items():
                    if _research.latest.get(key) is prior:
                        del _research.latest[key]
                _published.clear()
                _fi_previews.clear()
                _fi_snapshots.clear()
                _collector.status.update(accepted=0, financial=0, custody=0, pending_fields={}, financial_missing=None, financial_rejected=None, metadata_fields={}, metadata_pending=0, flow_metrics={}, export_ok=False)
                _collector.status['errors'] += 1


def run_adapter(adapter,stop,batch_size):
    def accept(record):
        if accept_record(record) is None:
            raise ValidationError("unsupported adapter event")
    def disconnect():
        with _lock:
            _availability.last=None
            invalidate_stream()
    feed.supervise(adapter,accept,disconnect,stop,batch_size)


class Gateway(ThreadingHTTPServer):
    """Reject excess connections instead of allocating unbounded threads."""
    request_queue_size=64

    def __init__(self,*args,**kwargs):
        self.slots=threading.BoundedSemaphore(32)
        super().__init__(*args,**kwargs)

    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = "BISTAssistantGateway/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Never log request bodies, tokens, or raw market payloads.
        return

    def _json(self, status: int, data: Any) -> None:
        body = json.dumps(data, allow_nan=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self, expected: str) -> bool:
        if hasattr(self.headers,"get_all") and len(self.headers.get_all("Authorization",[]))!=1:
            return False
        supplied = self.headers.get("Authorization", "")
        if not expected:
            return False
        return hmac.compare_digest(supplied.encode("utf-8"), ("Bearer " + expected).encode("utf-8"))

    def _body(self) -> Any:
        if "Transfer-Encoding" in self.headers or (hasattr(self.headers,"get_all") and
                len(self.headers.get_all("Content-Length",[]))!=1):
            raise ValidationError("ambiguous request framing")
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValidationError("invalid content length") from exc
        if length <= 0 or length > MAX_BODY:
            raise ValidationError("body size out of range")
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise ValidationError("truncated request")
        try:
            return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        except (ValueError, RecursionError) as exc:
            raise ValidationError("invalid JSON") from exc

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            result = {"status": "ok", "service": "bist-assistant-gateway"}
            if os.getenv("BIST_RELEASE"):
                result.update(release=os.environ["BIST_RELEASE"], universe=_scan_health.get("universe_size") or self.server.initial_count,
                              scan_ok=not _scan_health["consecutive_errors"],scan_ms=_scan_health['last_success_ms'])
            self._json(200, result)
            return
        if not self._authorized(CLIENT_TOKEN):
            self._json(401, {"error": "unauthorized"})
            return
        if self.path=="/v1/catalog":
            try:return self._json(200,catalog.current())
            except ValueError:return self._json(503,dict(error=catalog.MISSING))
        match = re.fullmatch(r"/v1/research/([A-Za-z0-9.]{2,20})", self.path)
        if match:
            with _lock:
                code=match.group(1).upper()
                result = _analysis.report(code, _quotes, _books, _trades,
                                          int(time.time()*1000), MAX_AGE_MS,_fi_snapshots.get(code))
                if _analysis.brokers and os.getenv('BIST_FEED_SOURCE'):
                    try:
                        isin=catalog.active(code)['isin']
                        archive=_analysis.brokers.archive(isin,os.environ['BIST_FEED_SOURCE'])
                        if archive:result['broker_archive']=archive
                    except Exception:
                        result['broker_archive_unavailable']=True
                if match.group(1).upper() in _fi_previews:
                    result['unverified_statement'] = _fi_previews[match.group(1).upper()]
            self._json(200, result)
            return
        if self.path == "/v1/opportunities":
            now=int(time.time()*1000)
            try:
                symbols,_=feed.universe(now)
                with _lock:
                    result=watchlist.review(_research,symbols,now)
                    result['live']=_analysis.shortlist(symbols,_quotes,_books,_trades,now,MAX_AGE_MS,limit=None)
                if int(time.time()*1000)-now>MAX_AGE_MS:
                    raise ValueError("expired")
                self._json(200,result)
            except (ValueError,TypeError,OSError):
                self._json(503,{"error":"research_unavailable"})
            return
        if self.path == "/v1/status":
            with _lock:
                now=time.time_ns()//1000000
                try:
                    universe=set(feed.universe(now)[0])
                    valid=bool(universe)
                except (ValueError,OSError,TypeError,RecursionError):
                    universe=set()
                    valid=False
                def count(rows):
                    return sum(sym in universe and 0<=now-row['exchange_ts_ms']<=MAX_AGE_MS
                               for sym,row in rows.items())
                try:
                    push.settings()
                    paired=push.token_ok(Path(os.environ['FCM_DEVICE_FILE']).read_text().strip())
                except (ValueError,OSError,KeyError):
                    paired=False
                status={**_availability.state(now), "calendar":schedule.phase(now), "observed_ms":now,
                        "universe_valid":valid, "universe_size":len(universe),
                        "fresh_quotes":count(_quotes), "fresh_books":count(_books),
                        "fresh_akde":count(_akde), "device_registered":paired,
                        "provider_verified":False,"research":dict(_collector.status), "scanner":dict(_scan_health),
                                 "provider_note": "Bağlantı bildirimi veri lisansını veya gecikmesiz yayını kanıtlamaz",
                                 "quotes": len(_quotes), "order_books": len(_books),
                                 "trades_symbols": len(_trades), "counters": dict(_counters)}
            status.update(api_version=1,resources=observability.sample(),
                          broker_history_enabled=bool(_analysis.brokers),broker_windows=sum(r['expires']>now for r in _analysis.brokers.latest.values()) if _analysis.brokers else 0,decision_engine='rules',model_connected=explain.recently_verified(),model_check_window_sec=60,
                          warning_ticks=int(os.getenv('BIST_WARN_TICKS','3')))
            self._json(200,status)
            return
        if self.path == "/v1/scan/history":
            with _lock:
                history = list(_history)
            self._json(200, {"experimental": True, "samples": history})
            return
        if self.path == "/v1/scan/experimental":
            try:
                result = current_scan()
                if int(time.time()*1000)-result["observed_ms"]>MAX_AGE_MS:
                    raise ValueError("expired")
            except (OSError, ValueError, TypeError, RecursionError):
                self._json(503,{"error":"scan_unavailable"})
                return
            self._json(200, result)
            return
        match = re.fullmatch(r"/v1/market/([A-Za-z0-9.]{2,20})", self.path)
        if match:
            try:catalog.active(match.group(1).upper())
            except ValueError as e:return self._json(422,dict(error=str(e)))
        if match:
            symbol = match.group(1).upper()
            with _lock:
                now = int(time.time() * 1000)
                result = {"quote": _store.get("quote", symbol, now, MAX_AGE_MS),
                          "order_book": _store.get("book", symbol, now, MAX_AGE_MS),
                          "recent_trades": [t for t in _trades.get(symbol, []) if 0 <= now-t["exchange_ts_ms"] <= MAX_AGE_MS][-100:]}
                quote=result['quote']
                dist=_store.get("akde",symbol,now,MAX_AGE_MS)
                book=result['order_book']
                aligned=bool(quote and book and dist and quote['source']==book['source']==dist['source']
                    and max(x['exchange_ts_ms'] for x in (quote,book,dist))-min(x['exchange_ts_ms'] for x in (quote,book,dist))<=min(MAX_AGE_MS,1000))
                result.update(observed_ms=now,depth_levels=required_depth(),max_age_ms=MAX_AGE_MS,provider_verified=False,akde=dist if aligned else None)
                for key in ('quote','order_book'):
                    if result[key]:
                        result[key]=dict(result[key],status='UNVERIFIED')
                result['recent_trades']=[dict(t,status='UNVERIFIED') for t in result['recent_trades']]
            self._json(200, result)
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path in ('/v1/vault','/v1/cost','/v1/sync','/v1/assistant'):
            secret=os.getenv('BIST_VAULT_TOKEN','')
            if len(secret)<32 or secret in (CLIENT_TOKEN,INGEST_TOKEN,os.getenv('PAIR_TOKEN')) or not self._authorized(secret):
                return self._json(401,dict(error='unauthorized'))
            try:
                data=self._body()
                if self.path=='/v1/assistant':
                    with _lock:
                        at=time.time_ns()//1000000
                        question=data['question']
                        if not isinstance(question,str) or not 1<=len(question.strip())<=320:raise ValueError()
                        revision=_generation
                        snapshot=copy.copy(_cost)
                        snapshot.rows=copy.deepcopy(_cost.rows)
                        snapshot.latest=copy.deepcopy(_cost.latest)
                        state=_availability.state(at)
                        if not state['provider_connected'] or state['session']!='OPEN':
                            snapshot.latest={}
                        try:universe=set(feed.universe(at)[0])
                        except (OSError,ValueError,KeyError):universe=set()
                        facts=explain.context(question,at,snapshot.rows,universe,_quotes,_history,
                              _analysis.brokers.latest if _analysis.brokers else {},_persistent,MAX_AGE_MS,state)
                        initial_facts=facts.copy()
                        archives={}
                        summary=_persistent.session.get('summary','') if _persistent else ''
                        if _persistent:summary+="\n"+_persistent.recall(data["question"])
                        requested=set(re.findall('[A-Z0-9]+',question.upper().replace('İ','I')))
                        for code in sorted(requested & (universe|set(snapshot.rows))):
                            sample=_fi_snapshots.get(code)
                            if not sample:continue
                            elapsed=time.time_ns()//1000000-sample['exchange_ts_ms']
                            if not 0<=elapsed<=300000:continue
                            archive=f"{code} ForInvest arşivi · {elapsed//1000} saniye önceki veri. Gecikme doğrulanmadı. Fiyat {sample['last']}, hacim {sample['volume']}."
                            flow=sample.get('active')
                            if flow:
                                archive+=f" {flow['minutes']} dk aktif alış {flow['buy']}, satış {flow['sell']} {flow['unit']}. Kademe ve AKDE bu özette yok."
                            archives[code]=sample
                            facts.append((archive,sample['exchange_ts_ms']+300000))
                    status,reply=200,explain.answer(question,snapshot,summary,at,facts)
                    with _lock:
                        finished=time.time_ns()//1000000
                        state_now=_availability.state(finished)
                        # A fallback can contain the same time-sensitive evidence as a model answer.
                        refreshed=explain.context(question,finished,snapshot.rows,universe,_quotes,_history,
                            _analysis.brokers.latest if _analysis.brokers else {},_persistent,MAX_AGE_MS,state_now)
                        changed=refreshed!=initial_facts or any(
                            _fi_snapshots.get(k)!=v or not 0<=finished-v['exchange_ts_ms']<300000
                            for k,v in archives.items())
                        if (changed or revision!=_generation or snapshot.rows!=_cost.rows or state_now!=state
                                or any(_cost.latest.get(k)!=v for k,v in snapshot.latest.items())):
                            reply=dict(model=False,text='Veriler yanıt sırasında değişti. Önceki değerlendirme geçersiz.')
                elif self.path=='/v1/cost' and data.get('op')=='alert':
                    if not _persistent:raise RuntimeError()
                    with _lock:_persistent.configure_alert(data)
                    status,reply=200,dict(saved=True,enabled=bool(cost_sender()))
                elif self.path=='/v1/sync':
                    if not _persistent:raise RuntimeError()
                    with _lock:
                        previous=_persistent.book.get('revision')
                        status,reply=_persistent.sync(data,time.time_ns()//1000000)
                        if previous!=_persistent.book.get('revision'):
                            _alerts.active={}
                elif self.path=='/v1/vault':
                    status,reply=vault.handle(data)
                else:
                    op=data['op']
                    if op not in ('watch','stop','read'):
                        raise ValueError()
                    rows=cost_cycle.portfolio(data) if op=='watch' else {}
                    ticks=data.get("ticks",3)
                    if type(ticks)!=int or not 3<=ticks<=6:raise ValueError()
                    now=time.time_ns()//1000000
                    with _lock:
                        if op!='read':
                            if _persistent:
                                _persistent.replace(rows,ticks,now)
                                _persistent.save()
                            else:
                                _cost.set(rows,now)
                                _cost.ticks=ticks
                        if now>=_cost.until:
                            _cost.set({},now)
                        for symbol in list(_cost.rows):
                            cost_update(symbol,now)
                        if op!='read':_alerts.active.clear()
                        active={k:v for k,v in _alerts.active.items() if now<v['expires_ms']}
                        status,reply=200,dict(summary=_persistent.session.get('summary','')+_persistent.performance()+_persistent.nav_summary() if _persistent else '',outside=active,holdings=_cost.rows.copy(),until=_cost.until,rows=_cost.latest.copy(),alerts=os.getenv('BIST_COST_PUSH')=='1')
            except (KeyError,TypeError,ValueError,OverflowError):
                return self._json(400,dict(error='invalid'))
            except Exception:
                return self._json(503,dict(error='unavailable'))
            return self._json(status,reply)
        if self.path in ("/v1/pair/config","/v1/pair/register","/v1/pair/renew"):
            secret=os.getenv("PAIR_TOKEN","")
            if len(secret)<32 or secret in (CLIENT_TOKEN,INGEST_TOKEN) or not self._authorized(secret):
                self._json(401,{"error":"unauthorized"})
                return
            try:
                data=self._body()
                if self.path.endswith("/config"):
                    self._json(200,push.settings())
                else:
                    with _lock:
                        if self.path.endswith("/renew"):push.renew(data)
                        else:push.register(data)
                    self._json(200,{"registered":True})
            except (ValueError,ValidationError):
                self._json(422,{"error":"invalid pairing"})
            except (KeyError,OSError):
                self._json(503,{"error":"pairing disabled"})
            return
        if not self._authorized(INGEST_TOKEN):
            self._json(401, {"error": "unauthorized"})
            return
        try:
            payload = self._body()
            if self.path in ("/internal/v1/quote","/internal/v1/order-book","/internal/v1/trade","/internal/v1/akde","/internal/v1/depth-parts") and isinstance(payload,dict):
                try:catalog.active(_symbol(payload.get("symbol")))
                except ValueError as e:return self._json(422,dict(error=str(e)))
            if self.path=="/internal/v1/depth-parts" and isinstance(payload,list):
                for part in payload:
                    if not isinstance(part,dict):return self._json(422,dict(error='invalid'))
                    try:catalog.active(_symbol(part.get('symbol')))
                    except ValueError as e:return self._json(422,dict(error=str(e)))
            value=accept_record((self.path,payload))
            if value is None:
                self._json(404,{"error":"not_found"})
                return
            self._json(202, {"accepted": True, "symbol": value["symbol"]})
        except ValidationError as exc:
            with _lock:
                _counters["rejected"] += 1
            self._json(422, {"error": str(exc)})
        except Exception:
            self._json(500, {"error": "internal_error"})


def main(decoder=None) -> None:
    os.umask(0o077)
    required_depth()
    global _persistent
    if os.getenv("BIST_SHARE_CATALOG"):os.environ["BIST_DYNAMIC_CATALOG"]="verified"
    if os.getenv('BIST_VAULT_DIR'):
        _persistent=continuity.Store(os.environ['BIST_VAULT_DIR'],os.environ['BIST_VAULT_TOKEN'],_cost)
    if decoder is not None and callable(getattr(decoder,'verify_evidence',None)):
        _analysis.verify=decoder.verify_evidence
    if os.getenv('BIST_BROKER_HISTORY')=='1' and _persistent:
        _analysis.brokers=broker_learning.Engine(_persistent)
    if not CLIENT_TOKEN or not INGEST_TOKEN:
        raise SystemExit("CLIENT_API_TOKEN and INGEST_API_TOKEN must be set; refusing insecure startup")
    if CLIENT_TOKEN == INGEST_TOKEN:
        raise SystemExit("Client and ingest credentials must differ")
    if not 1<=int(os.getenv('BIST_WARN_TICKS','3'))<=20:
        raise SystemExit('BIST_WARN_TICKS 1–20 olmalı')
    interval = int(os.getenv("SCAN_INTERVAL_SECONDS", "0"))
    if not 1<=MAX_AGE_MS<=60000 or interval < 0 or (interval and not (os.getenv("BIST_UNIVERSE_FILE") or os.getenv("BIST_SYMBOLS", "").strip())):
        raise SystemExit("Check SCAN_INTERVAL_SECONDS and BIST_SYMBOLS")
    if min(len(CLIENT_TOKEN),len(INGEST_TOKEN))<32:
        raise SystemExit("Generate distinct tokens of at least 32 characters")
    if _analysis.db:
        PositionState(_analysis.db).close()
    if os.getenv("FI_EXPORT"):
        load_export()
    if os.getenv("BIST_RELEASE"):
        initial_count = len(feed.universe(int(time.time()*1000))[0])
        if not 0<initial_count<=10000 or not scan_cycle():
            raise SystemExit("İlk hisse taraması başarısız")
    if decoder is not None:
        if not os.getenv("BIST_SHARE_CATALOG"):
            raise SystemExit("Doğrulanmış pay kataloğu gerekli")
        stream=feed.LicensedStream(decoder,os.getenv("BIST_FEED_SOURCE"),int(os.environ["BIST_SUBSCRIPTION_LIMIT"]))
        batch=int(os.environ["BIST_SUBSCRIPTION_BATCH"])
        if not 1<=batch<=stream.limit:raise SystemExit("Abonelik sınırı geçersiz")
    httpd = Gateway((HOST, PORT), Handler)
    if os.getenv("BIST_RELEASE"):
        httpd.initial_count = initial_count
    print(f"BIST Assistant gateway listening on {HOST}:{PORT}")
    stop=threading.Event()
    if decoder is not None:
        threading.Thread(target=run_adapter,args=(stream,stop,batch),daemon=True).start()
    if _persistent:
        threading.Thread(target=continuity.worker,args=(stop,_persistent,_lock,(lambda text:push.Firebase()(text)) if cost_sender() else None,_availability.state),daemon=True).start()
    if os.getenv('FI_EXPORT'):
        threading.Thread(target=follow_export,args=(stop,),daemon=True).start()
    elif os.getenv('FI_TOKEN_FILE') or os.getenv('FI_CACHE'):
        threading.Thread(target=_collector.run,args=(stop,feed.universe,accept_record),daemon=True).start()
    if interval:
        threading.Thread(target=periodic_scan, args=(interval,stop), daemon=True).start()
    try:
        httpd.serve_forever()
    finally:
        stop.set()
        httpd.server_close()


if __name__ == "__main__":
    main()
