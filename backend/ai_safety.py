"""Local evidence checks. An estimated sale is never a confirmed trade."""
import math
import re
import unicodedata


def normalize(text):
    return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',
        text.casefold().replace('ı','i')).encode('ascii','ignore').decode()))


def sale_amount_query(question):
    words = normalize(question)
    return bool(re.search(r'\b(sat(is|tim|ildi|tig|ilan|ip|tiniz|tik|ti|mis|ilmis))\w*\b',words)
                and re.search(r'\b(tutar|hasilat|gelir|bedel|kac lira|kac tl|para|ne kadar|net tutar|elime|nakit)\w*\b',words))


def confirmed_amount(records, symbol, now):
    """Use a single reconciled amount computed upstream. No free-text price inference."""
    matches = [r for r in records if r.get('symbol')==symbol and r.get('metric')=='sale_proceeds']
    if len(matches)!=1 or not symbol:
        return None
    r=matches[0]
    value=r.get('value')
    if (r.get('verified') is True and r.get('confirmed') is True and r.get('source')
            and r.get('id') and r.get('currency')=='TRY'
            and type(r.get('observed_ms')) is type(r.get('expires_ms')) is int
            and 0<r['observed_ms']<=now<r['expires_ms']
            and type(value) in (float,int) and 0<value<math.inf):
        return value
    return None


def preflight(question, records=(), symbol=None, now=0):
    if sale_amount_query(question) and confirmed_amount(records,symbol,now) is None:
        return 'Doğrulanmış satış tutarı yok. Fiyat veya senaryodan tutar çıkarılamaz.'
    return None


def valid_plan(p):
    """Reject malformed engine snapshots. Never recompute a financial amount."""
    if not isinstance(p,dict):
        return False
    for k in ('sell_lots','buy_lots','gain_lots'):
        if type(p.get(k)) is not int or p[k]<0:
            return False
    if not p['sell_lots'] or p['buy_lots']-p['sell_lots']!=p['gain_lots']:
        return False
    for k in ('extra','effective_cost','accounting_cost','advantage'):
        if type(p.get(k)) not in (int,float) or not 0<=p[k]<math.inf:
            return False
    return p['advantage']>0 and p['accounting_cost']>0
