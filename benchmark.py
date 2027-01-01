"""Download only the NIFTY Midcap 150 total return series."""
import json, ast, gzip, time
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor
from http.client import IncompleteRead
from decimal import InvalidOperation
from urllib.request import Request, urlopen
from phase1 import ROOT, sqlite3, start, anchor, parse_date, put, peers, index, shared, report, timedelta

NAME = 'NIFTY MIDCAP 150'
SITE = 'https://www.niftyindices.com'

def decode(raw):
    if raw.startswith(bytes.fromhex('1f8b')):
        raw = gzip.decompress(raw)
    data = raw.decode('utf-8-sig',errors='replace').strip()
    for _ in range(5):
        if isinstance(data,dict) and 'd' in data:
            data = data['d']
        elif isinstance(data,str):
            text = data.strip().lstrip(chr(65279))
            if not text or text.startswith('<'):
                raise ValueError('Website returned HTML or an empty reply instead of index data')
            try:
                data = json.loads(text)
            except ValueError:
                try:
                    data = ast.literal_eval(text)
                except (SyntaxError,ValueError):
                    raise ValueError(f'Unexpected index response beginning {text[:90]!r}') from None
        else:
            break
    if not isinstance(data,list) or not data or not all(isinstance(x,dict) for x in data):
        raise ValueError('No index rows returned')
    return data

def request_rows(client,lo,hi):
    params = dict(name=NAME, startDate=lo.strftime('%d-%b-%Y'),
                  endDate=hi.strftime('%d-%b-%Y'), indexName=NAME)
    payload = json.dumps(params,separators=(',',':')).replace('"',"'")
    req = Request(SITE+'/Backpage.aspx/getTotalReturnIndexString',
                  json.dumps({'cinfo':payload}).encode(),
                  headers={'Content-Type':'application/json; charset=utf-8',
                           'Origin':SITE,'Referer':SITE+'/reports/historical-data',
                           'X-Requested-With':'XMLHttpRequest','Accept':'application/json'})
    with client.open(req,timeout=35) as response:
        return decode(response.read())

def download():
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    client.addheaders = [('User-Agent','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36')]
    with client.open(SITE+'/reports/historical-data',timeout=20) as page:
        page.read()
    try:
        return request_rows(client,start,anchor)
    except (ValueError,IncompleteRead,TimeoutError) as exc:
        print(f'Full range unavailable ({exc}). Trying annual downloads.',flush=True)
    rows = []
    for year in range(start.year,anchor.year+1):
        print('Year',year,flush=True)
        rows.extend(request_rows(client,start.replace(year=year),anchor.replace(year=year)))
        time.sleep(0.5)
    return rows

def save(db,rows):
    with db:
        dates = set()
        for row in rows:
            fields = {k.replace(' ','').lower():v for k,v in row.items()}
            if fields['indexname'].strip().upper() != NAME:
                raise ValueError('Unexpected index')
            day = parse_date(fields['date'])
            if start <= day <= anchor:
                put(db,index,day,str(fields['totalreturnsindex']))
                dates.add(day)
        ordered = sorted(dates)
        if not dates or ordered[0]>start+timedelta(days=7) or ordered[-1]<anchor-timedelta(days=7):
            raise ValueError('Incomplete benchmark date range')
        if any((b-a).days>7 for a,b in zip(ordered,ordered[1:])):
            raise ValueError('Gap over seven days in benchmark')
    return len(dates)

def official_reports():
    # NSE Indices > Historical Data > Total returns Index Values, annual tables.
    path = ROOT/'NSE_Midcap150_2013_2026.txt'
    rows = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        day,value = line.split('\t')
        rows.append({'Index Name':NAME,'Date':day,'TotalReturnsIndex':value})
    if len({parse_date(r['Date']) for r in rows}) != 3467 or len(rows)!=3467:
        raise ValueError('Unexpected local report size')
    return rows

if __name__ == '__main__':
    print('Using saved annual NSE reports | NIFTY Midcap 150 TRI for 2013-2026...',flush=True)
    db = sqlite3.connect((ROOT/'fundscope.sqlite').as_uri()+'?mode=rw',uri=True)
    try:
        print('Benchmark dates checked:',save(db,official_reports()))
        report(db)
        missing = sorted(set(shared(db,peers))-set(shared(db,[index])))
        print('Fund dates without benchmark:',len(missing),*missing[:10])
    except (OSError,ValueError,KeyError,TypeError,InvalidOperation,IncompleteRead,AttributeError) as error:
        raise SystemExit(f'Benchmark import failed: {error}')
    finally:
        db.close()
