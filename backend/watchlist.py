"""No portfolio data leaves the phone. Return all matching rows before filtering."""
from research import DAY


def review(store,symbols,now):
    rows=[]
    counts=dict(financial=0,custody=0,kap=0,combined=0)
    announcements={}
    for e in store.news:
        if e['kind']=='KAP' and 0<=now-e['available_ms']<=30*DAY:
            announcements[e['symbol']]=max(e['available_ms'],announcements.get(e['symbol'],0))
    for code in symbols:
        f=store.latest.get((code,'financial'))
        c=store.latest.get((code,'custody'))
        if not (f and 0<=now-f['available_ms']<=180*DAY and now-f['period_ms']<=180*DAY):
            f=None
        if not (c and 0<=now-c['as_of']<=7*DAY and c['available_ms']<=now):
            c=None
        counts['financial']+=bool(f)
        counts['custody']+=bool(c)
        counts['kap']+=code in announcements
        if not f or not c or len(c['days'])<2:
            continue
        old,new=c['days'][0][1],c['days'][-1][1]
        shared=old.keys() & new.keys()
        if not shared:
            continue
        counts['combined']+=1
        if f.get('sector_type') in ('bank','insurance','holding'):
            continue
        if min(f['free_cash'],f['margin'],f['equity'])<=0:
            continue
        rows.append(dict(symbol=code,margin=f['margin'],cash_margin=f['cash_margin'],
                         matched=len(shared),increased=sum(new[k]>old[k] for k in shared),
                         kap_ms=announcements.get(code),as_of=c['as_of']))
    rows.sort(key=lambda x:(-x['cash_margin'],-x['margin'],x['symbol']))
    return dict(universe_size=len(symbols),coverage=counts,research=rows,
                observed_ms=now,provider_verified=False)
