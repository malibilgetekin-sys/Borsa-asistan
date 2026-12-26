"""Read-only candidate validator. No live route, generated numbers or order tools."""
from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class Record:
    key: str
    symbol: str
    source: str
    observed_ms: int
    expires_ms: int
    metric: str
    value: float
    result: str
    verified: bool

    def valid(self, now, symbol):
        return (self.verified is True and self.symbol == symbol
                and re.fullmatch('[A-Z0-9]{3,12}', self.symbol)
                and self.key and self.source and self.metric and self.result
                and type(self.observed_ms) is type(self.expires_ms) is int
                and 0 < self.observed_ms <= now < self.expires_ms
                and type(self.value) in (int, float) and math.isfinite(self.value))


def resolve(original, current, symbol, now, indices, required, relation):
    """Recheck the entire snapshot, including omitted counterevidence.

    required is a trusted mapping of metric to allowed engine results,
    never derived from model output. Only the server supplies the values.
    """
    if not (1 <= len(original) <= 32 and original == current and required
            and len({r.key for r in current}) == len(current)
            and all(r.valid(now, symbol) for r in current)
            and all(type(i) is int and 0 <= i < len(original) for i in indices)
            and len(indices) == len(set(indices)) == len(required)):
        return None
    selected = tuple(current[i] for i in indices)
    if ({r.metric for r in selected} != set(required)
            or any(r.result not in required[r.metric] for r in selected)
            or any(sum(r.metric == m for r in current) != 1 for m in required)):
        return None
    directions = {r.result for r in selected}
    expected = ('çelişki' if {'yukarı', 'aşağı'} <= directions else
                'uyum' if len(selected)>1 and directions in ({'yukarı'}, {'aşağı'}) else
                'birlikte')
    return selected if relation == expected else None


def market_records(symbol, now, age, quote, book, report, scan, verify):
    """Read a copy from the local engines. Authentication is not export consent.

    verify is supplied by the provider adapter, never by a request. Each separate
    evidence object needs its own positive verification, including AKD and AKDE.
    """
    import depth
    from research import number, word
    if not callable(verify):
        return ()
    try:
        stamp=quote['exchange_ts_ms']
        source=quote['source']
        until=min(stamp+age,report['expires_ms'],book['exchange_ts_ms']+age)
        if (not word(source) or not 0<stamp<=now<until
                or not 0<book['exchange_ts_ms']<=now
                or abs(stamp-book['exchange_ts_ms'])>1000
                or report['provider_verified'] is not True or report['depth_confirmed'] is not True
                or report['evidence_ms']!=stamp or report.get('pending_review')
                or any(r['source']!=source or r['symbol']!=symbol for r in (quote,book,report))
                or any(verify(r) is not True for r in (quote,book,report))
                or not number(quote['last']) or quote['last']<=0
                or not number(quote['volume']) or quote['volume']<0):
            return ()
        levels=depth.required()
        for side,sign in (('bids',-1),('asks',1)):
            rows=book[side]
            if (len(rows)!=levels or rows[0]['price']!=quote[side[:-1]]
                    or any(not number(r[k]) or r[k]<=0 for r in rows for k in ('price','quantity'))
                    or any(sign*(b['price']-a['price'])<=0 for a,b in zip(rows,rows[1:]))):
                return ()
        if not 0<quote['bid']<quote['ask'] or not quote['bid']<=quote['last']<=quote['ask']:
            return ()
        records=[]
        def add(metric,value,result,ts=stamp,expires=until):
            if not number(value) or not 0<ts<=now<expires:
                raise ValueError()
            records.append(Record(f'{symbol}/{ts}/{metric}',symbol,source,ts,expires,
                                  metric,value,result,True))
        add('fiyat TL',quote['last'],'gözlem')
        add('hacim',quote['volume'],'gözlem')
        add('çift taraflı kademe',levels,'gözlem')
        if (scan and scan.get('provider_verified') is True and verify(scan) is True
                and stamp<=scan['observed_ms']<=now):
            sides=[k for k in ('up','down') if any(x['symbol']==symbol for x in scan['candidates'][k])]
            if len(sides)>1:
                return ()
            if sides:
                add('BIST tarama adayı',1 if sides[0]=='up' else -1,
                    'yukarı' if sides[0]=='up' else 'aşağı',scan['observed_ms'])
        for kind in ('AKD','AKDE','candles','broker_behavior'):
            row=report.get(kind)
            if not row or row.get('source')!=source or verify(row) is not True:
                continue
            ts=row.get('ts',row.get('available_ms',0))
            expiry=min(until,ts+age,row.get('expires',until))
            if not 0<ts<=now<expiry or abs(stamp-ts)>1000:
                continue
            if kind=='candles':
                if not 0<row['as_of']<=now or now-row['as_of']>=age:
                    continue
                v=row['trend']
                add('teknik trend',v,'yukarı' if v>0 else 'aşağı' if v<0 else 'yatay',ts,expiry)
                continue
            entries=( [(r['code'],r['net']) for r in row['leaders'][:5]]
                      if kind=='broker_behavior' else row['entries'][:5])
            for name,net in entries:
                if not word(name) or not number(net):
                    return ()
                add(f'{kind} {name} net',net,'yukarı' if net>0 else 'aşağı' if net<0 else 'yatay',ts,expiry)
            if kind=='broker_behavior' and row.get('tested'):
                if not 0<=row['hits']<=row['tested']:
                    return ()
                add('geçmiş yön isabet sayısı',row['hits'],'geçmiş',ts,expiry)
                add('ölçülen yön sayısı',row['tested'],'geçmiş',ts,expiry)
        if len({r.metric for r in records})!=len(records):
            return ()
        return tuple(records)
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OverflowError):
        return ()
