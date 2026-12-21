"""Local adapter contract. No remote URLs, credentials or self-asserted trust."""
from collections import deque
from math import isfinite
from statistics import median

DAY = 86400000
KINDS = {'custody','financial', 'candles', 'context', 'KAP', 'EKAP', 'NEWS', 'ECONOMY',
         'AKD', 'AKDE', 'MKK'}


def number(x):
    return type(x) in (float, int) and abs(x) < 10**18 and isfinite(x) and (x==0 or abs(x)>=1e-12)


def word(s, limit=80):
    return isinstance(s, str) and 0 < len(s) <= limit and s.isprintable() and s == s.strip()


def require(test):
    if not test:
        raise ValueError('invalid research input')


def topics(title):
    # Literal topic tags, not sentiment or a prediction of the price response.
    import re
    terms = set(re.findall(r"\w+",title.replace("İ","i").lower()))
    groups = {
        "finansman":{"borçlanma","kredi","tahvil","finansman"},
        "sermaye":{"sermaye","bedelli","bedelsiz","temettü"},
        "ihale":{"ihale","sözleşme","sipariş","ihalesi"},
        "hukuk":{"dava","ceza","yaptırım","tedbir"},
        "makro":{"faiz","enflasyon","kur","tüfe"},
        "finansal sonuç":{"bilanço","kâr","zarar","ciro"},
        "işlem riski":{"durdurma","durdurulması","yasak","kısıtlama","iptal","iptali","konkordato"},
        "yönetim":{"atama","istifa","yönetim","denetçi"},
        "operasyon":{"üretim","kapasite","tesis","yatırım","ihracat"},
    }
    return [topic for topic,words in groups.items() if words & terms]


def technical(rows, stamp):
    require(isinstance(rows, list) and 35 <= len(rows) <= 500)
    days, highs, lows, closes, volumes, ranges = [], [], [], [], [], []
    for bar in rows:
        require(isinstance(bar, list) and len(bar) == 6)
        ts, op, high, low, close, volume = bar
        require(type(ts) is int and 0 < ts <= stamp and (not days or ts-days[-1] >= 20*3600000))
        require(all(number(x) and x > 0 for x in bar[1:]))
        require(low <= min(op,close) <= max(op,close) <= high)
        previous = closes[-1] if closes else close
        ranges.append(max(high, previous)-min(low, previous))
        days.append(ts)
        closes.append(close)
        highs.append(high)
        lows.append(low)
        volumes.append(volume)
    require(stamp-days[-1] <= 7*DAY)
    turnover=sum(v*(h+l+c)/3 for v,h,l,c in zip(volumes[-20:],highs[-20:],lows[-20:],closes[-20:]))
    typical_weighted=turnover/sum(volumes[-20:])
    atr = sum(ranges[:14])/14
    for r in ranges[14:]:
        atr = (13*atr+r)/14
    resistance, support = max(highs[-21:-1]), min(lows[-21:-1])
    last = closes[-1]
    avg = sum(closes[-20:])/20
    direction = 1 if last > avg and last > closes[-21] else -1 if last < avg and last < closes[-21] else 0
    volume_ratio = volumes[-1]/(sum(volumes[-21:-1])/20)
    return dict(as_of=days[-1], atr=atr, typical_volume_weighted_20=typical_weighted, price_volume_divergence=last>closes[-2] and volumes[-1]<volumes[-2], sma20=avg, trend=direction, support=support,
                resistance=resistance, momentum=100*(last/closes[-11]-1),
                volume_ratio=volume_ratio, failed_breakout=highs[-1]>resistance>=last,
                bottom_reversal=lows[-1]<support<last and last>closes[-2] and volume_ratio>1)


class Research:
    def __init__(self):
        self.latest = {}
        self.news = deque(maxlen=5000)

    def ingest(self, row, now):
        require(isinstance(row,dict))
        symbol, source, kind, ts = (row[k] for k in ('symbol','source','kind','available_ms'))
        require(word(source,40) and kind in KINDS and type(ts) is int and 0 < ts <= now)
        key = symbol, kind
        item = dict(symbol=symbol, source=source, kind=kind, available_ms=ts)
        if kind == 'financial':
            require(word(row['sector']) and row['currency']=='TRY')
            period = row['period_ms']
            require(type(period) is int and 0 < period <= ts and ts-period <= 180*DAY)
            if 'published_ms' in row:
                require(type(row['published_ms']) is int and period<=row['published_ms']<=ts)
                item['published_ms']=row['published_ms']
            if row.get('inflation_adjusted') is not None:
                require(type(row['inflation_adjusted']) is bool)
                item['inflation_adjusted']=row['inflation_adjusted']
            if 'sector_type' in row:
                require(row['sector_type'] in ('industry','bank','insurance','holding','other'))
                item['sector_type']=row['sector_type']
            fields = ('revenue','income','equity','debt','cash','operating_cash','capex')
            require(all(number(row[k]) for k in fields))
            require(row['revenue']>0 and min(row['cash'],row['debt'],row['capex'])>=0)
            duration=row.get('months')
            require(duration is None or (type(duration) is int and duration in (3,6,9,12)))
            if 'prior_revenue' in row:
                prior=row['prior_revenue']
                require(number(prior) and prior>0 and duration is not None)
                item['growth_pct']=100*(row['revenue']/prior-1)
            if row['equity']>0:
                item['net_debt_equity']=(row['debt']-row['cash'])/row['equity']
            item.update(months=duration,revenue=row['revenue'],
                        cash_divergence=row['income']>0 and row['operating_cash']<0,
                        cash_margin=100*(row['operating_cash']-row['capex'])/row['revenue'])
            item.update(sector=row['sector'], period_ms=period, equity=row['equity'],
                        margin=100*row['income']/row['revenue'], net_debt=row['debt']-row['cash'],
                        free_cash=row['operating_cash']-row['capex'])
            # Canonical local fields only. Missing regulatory inputs never become zero.
            rules={'bank':('nonperforming_loans','gross_loans','Takipteki kredi oranı'),
                   'insurance':('claims_and_expenses','earned_premiums','Bileşik oran'),
                   'holding':('market_value','net_asset_value','Net aktif değer iskontosu'),
                   'industry':('operating_cash','revenue','Faaliyet nakdi / satış')}
            kind_name=item.get('sector_type')
            if kind_name in rules:
                x,y,label=rules[kind_name]
                missing=[key for key in (x,y) if key not in row]
                item['sector_missing']=missing
                if not missing:
                    require(number(row[x]) and number(row[y]) and row[y]>0 and (kind_name=='industry' or row[x]>=0))
                    require(kind_name!='bank' or row[x]<=row[y])
                    ratio=row[x]/row[y]
                    item.update(sector_label=label,sector_pct=100*(1-ratio if kind_name=='holding' else ratio))
            if 'valuation_ms' in row:
                valuation=row['valuation_ms']
                require(type(valuation) is int and 0<=ts-valuation<=7*DAY and number(row.get('market_value')) and row['market_value']>0)
                cap=row['market_value']
                item['valuation_ms']=valuation
                if row['equity']>0:item['price_book']=cap/row['equity']
                if duration==12:
                    if row['income']>0:item['price_earnings']=cap/row['income']
                    if kind_name=='industry' and number(row.get('ebitda')) and row['ebitda']>0:
                        item['ev_ebitda']=(cap+item['net_debt'])/row['ebitda']
        elif kind == 'custody':
            rows=row['days']
            require(isinstance(rows,list) and 1<=len(rows)<=260)
            prev=self.latest.get(key)
            history=dict(prev['days']) if prev and prev['source']==source else {}
            seen=set()
            for day,entries in rows:
                require(type(day) is int and 0<day<=ts and day not in seen)
                seen.add(day)
                require(isinstance(entries,list) and 1<=len(entries)<=500)
                require(all(word(k) and number(v) and v>=0 for k,v in entries))
                require(len(dict(entries))==len(entries))
                history[day]=dict(entries)
            if prev:
                require(max(seen)>=prev['as_of'])
            item.update(days=sorted(history.items())[-260:],as_of=max(history))
        elif kind == 'candles':
            item.update(technical(row['bars'],ts))
        elif kind == 'context':
            levels = row['levels']
            require(isinstance(levels,list) and 4<=len(levels)<=5000)
            require(all(number(x) and x>0 for x in levels) and all(a<b for a,b in zip(levels,levels[1:])))
            require(type(row['continuous']) is bool and word(row['session']))
            require(number(row['multiplier']) and 0<row['multiplier']<=20)
            item.update(levels=levels,session=row['session'],continuous=row['continuous'],
                        multiplier=row['multiplier'],as_of_ms=ts)
        elif kind in ('AKD','AKDE','MKK'):
            entries = row['entries']
            require(isinstance(entries,list) and 1<=len(entries)<=500)
            require(all(isinstance(x,list) and len(x)==2 and word(x[0]) and number(x[1]) for x in entries))
            require(len({x[0] for x in entries})==len(entries))
            if kind=='MKK':
                require(all(x[1]>=0 for x in entries))
            item['entries']=sorted(entries,key=lambda x:-abs(x[1]))[:10]
        else:
            require(word(row['title'],250) and word(row['event_id']))
            item.update(title=row['title'],event_id=row['event_id'],topics=topics(row['title']))
            if kind in ('KAP','EKAP') and 'amount_try' in row:
                require(number(row['amount_try']) and row['amount_try']>=0)
                require(row.get('stage') in ('bid','award','signed','cancelled','revision'))
                item.update(amount_try=row['amount_try'],stage=row['stage'])
            if kind=='ECONOMY' and 'actual' in row:
                require(number(row['actual']) and number(row.get('consensus')) and word(row.get('unit'),20))
                item.update(unit=row['unit'],surprise=row['actual']-row['consensus'])
            for old in self.news:
                if (old['symbol'],old['source'],old['kind'],old['event_id'])==(symbol,source,kind,row['event_id']):
                    require(old==item)
                    return old
            self.news.append(item)
            return item
        old=self.latest.get(key)
        require(not old or old==item or old['available_ms']<ts)
        if kind=='financial' and old:
            require(period>=old['period_ms'])
        if kind=='candles' and old:
            require(item['as_of']>=old['as_of'])
        self.latest[key]=item
        return item

    def context(self,symbol,source,ts,max_age):
        c=self.latest.get((symbol,'context'))
        t=self.latest.get((symbol,'candles'))
        if not c or not t or c['source']!=source or t['source']!=source or not c['continuous']:
            return None
        if not (0<=ts-c['available_ms']<=max_age and t['available_ms']<=ts and 0<=ts-t['as_of']<=7*DAY and t['atr']>0):
            return None
        return dict(c,atr=t['atr'])

    def report(self,symbol,now):
        out={'symbol':symbol,'provider_verified':False,'status':'BEKLE',
             'reason':'Lisanslı akış doğrulanmadı','events':[]}
        for kind in ('financial','candles','MKK','AKD','AKDE'):
            row=self.latest.get((symbol,kind))
            if not row:
                continue
            age=180*DAY if kind=='financial' else 7*DAY if kind in ('MKK','candles') else DAY
            if kind=='financial' and now-row['period_ms']>age:
                continue
            if row['available_ms']>now or not 0<=now-row.get('as_of',row['available_ms'])<=age:
                continue
            out[kind]=dict(row)
            if kind=='financial':
                peers=[v for (s,k),v in self.latest.items() if k==kind and s!=symbol
                       and v['months']==row['months'] and v['sector']==row['sector'] and v['period_ms']==row['period_ms']
                       and v.get('inflation_adjusted')==row.get('inflation_adjusted')
                       and v.get('sector_type')==row.get('sector_type')
                       and v['source']==row['source'] and 0<=now-v['available_ms']<=age]
                if row.get('sector_label'):
                    ratios=[v['sector_pct'] for v in peers if v.get('sector_label')==row['sector_label'] and 'sector_pct' in v]
                    if len(ratios)>=3 and row.get('inflation_adjusted') is not None and row.get('months'):
                        out[kind]['sector_median']=median(ratios)
                        out[kind]['sector_gap']=row['sector_pct']-median(ratios)
                out[kind]['peer_count']=len(peers)
                if len(peers)>=3:
                    out[kind]['median_margin']=median(v['margin'] for v in peers)
                    out[kind]['median_cash_margin']=median(v['cash_margin'] for v in peers)
                    out[kind]['margin_gap']=row['margin']-out[kind]['median_margin']
        custody=self.latest.get((symbol,'custody'))
        if custody and 0<=now-custody['available_ms']<=7*DAY and 0<=now-custody['as_of']<=7*DAY:
            days=custody['days']
            first,last=days[0][1],days[-1][1]
            common=sorted(first.keys() & last.keys()) if len(days)>1 else []
            changes=[[k,last[k]-first[k]] for k in common]
            out['custody']=dict(source=custody['source'],start_ms=days[0][0],end_ms=days[-1][0],
                observations=len(days),matched=len(common),
                changes=sorted(changes,key=lambda x:-abs(x[1]))[:10],
                latest=sorted(last.items(),key=lambda x:-x[1])[:10])
        events=(e for e in self.news if (e['symbol']==symbol or e['kind']=='ECONOMY')
                and 0<=now-e['available_ms']<=30*DAY)
        recent=sorted(events,key=lambda e:-e['available_ms'])
        # Reserve space for company disclosures even during a macro news burst.
        selected=[x for x in recent if x['kind']=='KAP'][:3]
        selected.extend(x for x in recent if len(selected)<10 and x not in selected)
        out['events']=[dict(x) for x in sorted(selected,key=lambda e:-e['available_ms'])]
        out['event_count']=len(recent)
        out['risk_headline_count']=sum('işlem riski' in e.get('topics',[]) for e in recent)
        f=out.get('financial')
        for e in out['events']:
            if (f and f['months']==12 and e.get('stage')=='signed'
                    and f['available_ms']<=e['available_ms']):
                e['contract_to_revenue_pct']=100*e['amount_try']/f['revenue']
        out['research_flags']=[]
        if f and 'margin_gap' in f:
            out['research_flags'].append(f"Sektör medyanına göre marj farkı {f['margin_gap']:+.2f} puan · {len(peers)} karşılaştırma")
        if out['risk_headline_count']:
            out['research_flags'].append('Başlıkta risk terimi var. Güncel resmî durumu doğrulayın.')
        if f and f['cash_divergence']:
            out['research_flags'].append('Kâr ve nakit akışı ayrışıyor')
        if any(e['kind']=='KAP' for e in recent):
            out['research_flags'].append('KAP açıklamalarını inceleyin')
        if out.get('custody',{}).get('matched'):
            out['research_flags'].append('Takas değişimleri yalnız ortak kurumlar için hesaplandı')
        return out
