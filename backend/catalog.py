"""Internal instrument master. Import only an operator-reviewed official bulletin."""
import hashlib,json,os,re,time,threading
from pathlib import Path

_cache=None
_lock=threading.Lock()
MISSING='Resmî pay kataloğu doğrulanamadı'
UNKNOWN="BIST'te böyle bir hisse bulunamadı"
STATES={'ACTIVE','IPO_PENDING','HALTED','DELISTED','RENAMED','RESTRICTED'}


def parse(raw,pin,now):
    if len(raw)>500000 or hashlib.sha256(raw).hexdigest()!=pin:raise ValueError(MISSING)
    data=json.loads(raw)
    if (not re.fullmatch(r'https://(?:www\.)?(?:borsaistanbul\.com|kap\.org\.tr)/[^\s]+',data['source'])
            or data['complete'] is not True or type(data['as_of_ms'])!=int or type(data['expires_ms'])!=int
            or not data['as_of_ms']<=now<data['expires_ms']<=data['as_of_ms']+7*86400000
            or not isinstance(data['shares'],list) or not 0<len(data['shares'])==data['count']<=10000):
        raise ValueError(MISSING)
    result={}
    for row in data['shares']:
        code=row['code']
        if (not re.fullmatch('[A-Z][A-Z0-9]{1,11}',code) or code in result or row['state'] not in STATES
                or not isinstance(row['name'],str) or not 1<=len(row['name'].strip())<=160
                or not row['name'].isprintable() or not re.fullmatch('TR[A-Z0-9]{9}[0-9]',row['isin'])):
            raise ValueError(MISSING)
        result[code]={k:row[k] for k in ('code','isin','name','state')}
    return dict(source=data['source'],as_of_ms=data['as_of_ms'],expires_ms=data['expires_ms'],shares=result)


def current():
    global _cache
    now=time.time_ns()//1000000
    try:
        path=Path(os.environ['BIST_SHARE_CATALOG'])
        pin=os.environ['BIST_SHARE_SHA256']
        with _lock:
            st=path.stat()
            key=(path,pin,st.st_ino,st.st_mtime_ns,st.st_size)
            if not _cache or _cache[0]!=key:
                with path.open('rb') as f:
                    _cache=(key,parse(f.read(500001),pin,now))
            item=_cache[1]
            if not item['as_of_ms']<=now<item['expires_ms']:raise ValueError()
            return item
    except (ValueError,KeyError,OSError,TypeError,RecursionError):
        raise ValueError(MISSING) from None


def active(code):
    row=current()['shares'].get(code)
    if not row:raise ValueError(UNKNOWN)
    if row['state']!='ACTIVE':raise ValueError('Pay sürekli işleme açık değil')
    return row
