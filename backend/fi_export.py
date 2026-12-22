"""Local root worker. Never copy provider responses or authentication files."""
import json
import os
from pathlib import Path
import pwd
import re
import stat
import sys
import tempfile
import time

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from forinvest import Client, QuotaExceeded, measure, paired, raw_record, lines, headlines, market_snapshot
from research import Research, require, number

BASE = Path('/opt/bist/forinvest-test')
NAME = re.compile(r'([A-Z0-9][A-Z0-9.]{1,19})\.(financial|takas)\.json')
SECTOR = re.compile(r'[A-Za-zÇĞİÖŞÜçğıöşü0-9 &.,()/\-]{1,80}')


def checked(st):
    require(st.st_uid == os.geteuid() and not st.st_mode & 0o022)


def read_json(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(fd)
        checked(st)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= 4194304)
        raw = f.read(4194305)
        require(len(raw) <= 4194304)
        result = json.loads(raw)
        require(isinstance(result, dict))
        return result


def metadata(record, catalog, symbol):
    # Only explicit provider attributes or a locally confirmed symbol entry.
    supplied = record.get('metadata', record['data'].get('metadata', {}))
    if isinstance(supplied, dict):
        supplied = supplied.get(symbol, supplied)
    local = catalog.get(symbol, {})
    keys = ('currency', 'unit', 'calendar_ytd', 'sector')
    for source in (local, supplied):
        require(isinstance(source, dict))
        if 'unit' in source:
            require(type(source['unit']) is int)
        if 'calendar_ytd' in source:
            require(type(source['calendar_ytd']) is bool)
    require(all(local[k] == supplied[k] for k in keys if k in local and k in supplied))
    m = {k: local.get(k, supplied.get(k)) for k in keys}
    require(m['currency']=='TRY' and m['unit'] in (1,1000,1000000) and m['calendar_ytd'] is True)
    require(isinstance(m['sector'], str) and SECTOR.fullmatch(m['sector']) and m['sector'].strip())
    for key in ('published_ms','inflation_adjusted','sector_type'):
        if key in local or key in supplied:
            if key in local and key in supplied:
                require(local[key]==supplied[key])
            m[key]=local.get(key,supplied.get(key))
    if 'published_ms' in m:
        require(type(m['published_ms']) is int and 0<m['published_ms']<=record['observed_ms'])
    if 'inflation_adjusted' in m:
        require(type(m['inflation_adjusted']) is bool)
    if 'sector_type' in m:
        require(m['sector_type'] in ('bank','insurance','holding','industry','other'))
    return m


def incomplete(record, catalog, symbol):
    supplied = record.get('metadata',record['data'].get('metadata',{}))
    if isinstance(supplied,dict):
        supplied = supplied.get(symbol,supplied)
    local = catalog.get(symbol,{})
    if not isinstance(supplied,dict) or not isinstance(local,dict):
        return ['format']
    checks = dict(currency=lambda x:x=='TRY', unit=lambda x:type(x) is int and x in (1,1000,1000000),
                  calendar_ytd=lambda x:x is True,
                  sector=lambda x:isinstance(x,str) and bool(SECTOR.fullmatch(x) and x.strip()))
    return [k for k,valid in checks.items() if not valid(local.get(k,supplied.get(k))) or
            (k in supplied and (not valid(supplied[k]) or supplied[k]!=local.get(k,supplied[k])))]


def preview(record, symbol, now):
    """Keep original units separate from all valuation and scoring inputs."""
    observed = record['observed_ms']
    require(type(observed) is int and 0 < observed <= now)
    result = dict(observed_ms=observed, status='METADATA_REQUIRED', eligible=False,
                  unit=None, currency=None, sector=None, calendar_ytd=None, sections={})
    for section, labels in (
        ('balance', {'cash':'nakit ve nakit benzerleri','liabilities':'toplam yükümlülükler'}),
        ('income', {'revenue':'hasilat','income':'dönem kari/zarari'}),
        ('cashFlow', {'operating_cash':'işletme faaliyetlerinden nakit akişlari'})):
        part = record['data'][section][symbol]
        periods = part['periods']
        require(periods and all(re.fullmatch(r'[12][0-9]{3}-(?:0?[369]|12)', p) for p in periods))
        period = max(periods,key=lambda p:tuple(map(int,p.split('-'))))
        values = lines(part['statements'][period])
        result['sections'][section] = dict(period=period, source_values={
            key:values[label] for key,label in labels.items() if number(values.get(label))})
    return result


def publish(base, dest, gid):
    raw = base/'research_raw'
    for folder in (base, raw, dest.parent):
        st = folder.lstat()
        checked(st)
        require(stat.S_ISDIR(st.st_mode))
    try:
        catalog = read_json(base/'metadata.json')
    except FileNotFoundError:
        catalog = {}
    now = time.time_ns()//1000000
    result = dict(updated_ms=now, rows=[], pending=[], previews={}, metadata={}, rejected=0)
    result['snapshots'] = {}
    # Opt-in only. Keep the token and unfiltered MCP payloads inside the private worker.
    profile=base/'flow-profile.json'
    if os.getenv('FI_PAIRED_READ')=='1':
        try:
            spec=read_json(profile)
            token=read_json(Path(os.environ['FI_TOKEN_FILE']))['access_token']
            require(isinstance(token,str) and token)
            result['snapshots'],result['flow_metrics']=measure(Client(token),spec['symbols'],spec)
            result['updated_ms']=time.time_ns()//1000000
        except QuotaExceeded as exc:
            result['rejected']+=1
            result['flow_metrics']={'unavailable':True,'http_status':429,'retry_after_seconds':exc.seconds}
        except Exception:
            result['rejected']+=1
            result['flow_metrics']={'unavailable':True}
    else:
        try:
            market=read_json(raw/'market.json')['result']
            result['snapshots']=market_snapshot(market,now)
            if (raw/'flow.json').exists():
                result['snapshots']=paired(market,read_json(raw/'flow.json')['result'],read_json(profile)['fields'],now)
        except FileNotFoundError:
            if result['snapshots']:result['rejected']+=1
        except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError,RecursionError):
            result['rejected'] += 1
    result['rejected_financial']=[]
    result['events'] = []
    for channel in ('KAP','FRKS'):
        try:
            wrapper = read_json(raw/(channel.lower()+'.json'))
            items = wrapper['result']
            require(isinstance(items,list) and len(items)<=500)
            result['events'].extend(headlines(items,now,channel)[:1000])
        except FileNotFoundError:
            continue
        except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError,RecursionError):
            result['rejected'] += 1
    for path in sorted(raw.iterdir()):
        match = NAME.fullmatch(path.name)
        if not match:
            continue
        symbol, kind = match.groups()
        try:
            record = read_json(path)
            require(record['kind']==kind and record['source']=='FORINVEST')
            if kind == 'financial':
                try:
                    meta = metadata(record, catalog, symbol)
                except (ValueError, TypeError, KeyError, AttributeError):
                    result['previews'][symbol] = preview(record, symbol, now)
                    result['previews'][symbol]['required'] = incomplete(record,catalog,symbol) or ['format']
                    result['pending'].append(symbol)
                    continue
                result['metadata'][symbol] = meta
            row = raw_record(record, symbol, result['metadata'])
            Research().ingest(row, now)
            result['rows'].append(row)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, ArithmeticError, RecursionError):
            result['rejected'] += 1
            if kind=='financial':
                result['rejected_financial'].append(symbol)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(json.dumps(result, allow_nan=False, separators=(',',':')).encode())
            f.flush()
            os.fsync(f.fileno())
            os.fchown(f.fileno(), -1, gid)
            os.fchmod(f.fileno(), 0o640)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)
    print('Finansal:',sum(r['kind']=='financial' for r in result['rows']),
          'Metadata bekleyen:',len(result['pending']), 'Reddedilen:',result['rejected'], flush=True)


if __name__ == '__main__':
    try:
        gid = pwd.getpwnam('bist').pw_gid
        require(gid != 0 and os.geteuid()==0)
        while True:
            publish(BASE, Path(sys.argv[1]), gid)
            if '--once' in sys.argv:
                break
            time.sleep(60)
    except Exception:
        sys.exit('ForInvest güvenli aktarım başarısız. Kaynak izinleri ve biçimi kontrol edilmeli.')
