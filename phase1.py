"""FundScope Phase 1. Python 3.12, standard library only."""
import re, csv, sqlite3, sys, time
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen
from http.client import IncompleteRead

ROOT = Path(__file__).resolve().parent
with (ROOT/'funds.csv').open() as f:
    funds = {r['code']: r for r in csv.DictReader(f)}
anchor = date(2026,12,31)
start = date(2013,1,1)
peers = ['118668','118989','119775','127042']
index = 'NIFTY Midcap 150 TRI'

def parse_date(s):
    for fmt in ('%d-%b-%Y','%d-%m-%Y','%Y-%m-%d','%d %b %Y','%d/%m/%Y'):
        try:
            return datetime.strptime(s.strip(),fmt).date()
        except ValueError:
            pass
    raise ValueError(s)

def put(db, code, day, value):
    n = Decimal(value.strip().replace(',',''))
    if not n.is_finite() or n <= 0:
        raise ValueError((code, day, value))
    key = (code,day.isoformat())
    old = db.execute('select value from prices where code=? and day=?',key).fetchone()
    if old and Decimal(old[0]) != n:
        raise ValueError(f'Conflicting data {key}: {old[0]} vs {n}')
    db.execute('insert or ignore into prices values(?,?,?)',(*key,str(n)))

def ingest(db, lines, lo, hi, header):
    seen = set()
    rejected = []
    identifiers = [i for i,h in enumerate(header) if 'isin' in h]
    for line in lines:
        cells = [s.strip() for s in line.split(';')]
        code = cells[0]
        if code not in funds:
            continue
        if len(cells) < len(header):
            rejected.append((code,'short row',line))
            continue
        ids = {cells[i].upper() for i in identifiers} - {'','-','NA','N/A','NULL','N.A.'}
        if ids and funds[code]['isin'] not in ids:
            rejected.append((code,'different ISIN',line))
            continue
        day = parse_date(cells[header.index('date')])
        if not lo <= day <= hi:
            raise ValueError('Unexpected date '+str(day))
        value = cells[header.index('net asset value')]
        if not ids:
            # Older reports sometimes lack ISINs. Require plan and AMC evidence too.
            name = ' '.join(cells[i] for i,h in enumerate(header)
                            if h in ('scheme name','plan','option')).lower()
            amc = funds[code]['name'].split()[0].lower()
            aliases = {'nippon':('nippon','reliance'),'motilal':('motilal','most')}
            words = set(re.findall('[a-z]+',name))
            if (not words.intersection(aliases.get(amc,(amc,))) or
                not {'direct','growth'} <= words or
                words.intersection({'regular','dividend','idcw','bonus'})):
                rejected.append((code,'missing ISIN and unclear plan',line))
                continue
        if value.upper() in ('','-','NA','N/A','N.A.'):
            rejected.append((code,'missing NAV',line))
            continue
        try:
            nav = Decimal(value.replace(',',''))
        except InvalidOperation:
            rejected.append((code,'malformed NAV',line))
            continue
        if not nav.is_finite() or nav <= 0:
            rejected.append((code,'invalid NAV (nonpositive or nonfinite)',line))
            continue
        put(db,code,day,value)
        seen.add(code)
    if rejected:
        folder = ROOT/'review'
        folder.mkdir(exist_ok=True)
        path = folder/f'{lo}_{hi}.csv'
        with path.open('w',newline='',encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['code','reason','source row'])
            writer.writerows(rejected)
        print(f'{len(rejected)} rows held for review: {path}',flush=True)
    if not seen:
        raise ValueError('No matching AMFI records')
    return not rejected

def history(db, text, lo, hi):
    lines = iter(text.splitlines())
    cols = next((line.lower().split(';') for line in lines if 'net asset value' in line.lower()),[])
    header = [s.strip() for s in cols]
    if 'net asset value' not in header:
        raise ValueError('Missing AMFI header')
    return ingest(db,lines,lo,hi,header)

def fetch_range(db, lo, hi, end):
    key = (str(lo),str(hi))
    if db.execute('select 1 from batches where lo=? and hi=?',key).fetchone():
        return []
    mid = lo + timedelta(days=(hi-lo).days//2)
    if (hi-lo).days >= 15 and db.execute(
        'select 1 from batches where lo>=? and hi<=?',key).fetchone():
        return (fetch_range(db,lo,mid,end) +
                fetch_range(db,mid+timedelta(days=1),hi,end))
    url = ('https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx'
           f'?frmdt={lo:%d-%b-%Y}&todt={hi:%d-%b-%Y}')
    print(url,flush=True)
    for attempt in range(3):
        try:
            with urlopen(url,timeout=120) as response:
                raw = response.read().decode('utf-8-sig',errors='replace')
            break
        except (IncompleteRead, OSError) as exc:
            print(f'Transfer interrupted: {exc}',flush=True)
            if attempt < 2:
                time.sleep(3 * (attempt+1))
                print(f'Retrying ({attempt+2}/3)',flush=True)
    else:
        if (hi-lo).days >= 15:
            mid = lo + timedelta(days=(hi-lo).days//2)
            print('Trying smaller date ranges',flush=True)
            return (fetch_range(db,lo,mid,end) +
                    fetch_range(db,mid+timedelta(days=1),hi,end))
        print('Pending:',*key,flush=True)
        return [key]
    with db:
        complete = history(db,raw,lo,hi)
        if hi < end-timedelta(days=7):
            db.execute('insert into batches values(?,?)',key)
    print('Batch processed' if complete else 'Processed with exclusions - see review',flush=True)
    time.sleep(1)
    return []

def update(db):
    lo = start
    end = date.today()
    pending = []
    while lo <= end:
        hi = min(lo+timedelta(days=59),end)
        pending.extend(fetch_range(db,lo,hi,end))
        lo = hi+timedelta(days=1)
    if pending:
        raise SystemExit(f'Incomplete download. Run --update again for {pending}')

def benchmark(db,path):
    with open(path,encoding='utf-8-sig') as f, db:
        rows = csv.DictReader(f)
        count = 0
        for row in rows:
            r = {k.strip().lower():v for k,v in row.items()}
            if 'index name' in r and r['index name'].strip().lower() not in ('nifty midcap 150',index.lower()):
                raise ValueError('Wrong index')
            put(db,index,parse_date(r['date']),r['total returns index'])
            count += 1
        if not count:
            raise ValueError('Empty index file')

def shared(db,codes):
    dates = [{r[0] for r in db.execute('select day from prices where code=?',(c,))} for c in codes]
    return sorted(set.intersection(*dates))

def report(db):
    with (ROOT/'coverage.csv').open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow(['series','first','last','observations','gaps_over_7_days'])
        for code in [*funds,index]:
            days = shared(db,[code])
            gaps = sum((date.fromisoformat(b)-date.fromisoformat(a)).days>7 for a,b in zip(days,days[1:]))
            out.writerow([code,days[0] if days else '',days[-1] if days else '',len(days),gaps])
        for label,codes in [('Four peers',peers),('Peers with benchmark',peers+[index])]:
            days = shared(db,codes)
            print(label,len(days),'shared dates',days[:1],days[-1:])
            out.writerow([label,days[0] if days else '',days[-1] if days else '',len(days),''])

def init(db):
    with db:
        db.execute('create table if not exists prices(code text, day text, value text, primary key(code,day))')
        db.execute('create table if not exists batches(lo text, hi text, primary key(lo,hi))')
        for code,fund in funds.items():
            put(db,code,anchor,fund['nav_20261231'])

if __name__ == '__main__':
    db = sqlite3.connect(ROOT/'fundscope.sqlite')
    init(db)
    try:
        if '--update' in sys.argv:
            print('FundScope v1.3 | Automatic retries active', flush=True)
            update(db)
        for path in sys.argv[1:]:
            if path.endswith('.csv'):
                benchmark(db,path)
            elif path.endswith('.txt'):
                with db:
                    history(db,Path(path).read_text(encoding='utf-8-sig'),start,date.today())
    finally:
        report(db)
        db.close()
