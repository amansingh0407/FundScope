"""FundScope comparison API and JSON export for the dashboard."""
import argparse
import json
import sqlite3
from datetime import date
from phase1 import ROOT, funds, index, peers
from investment import schedule, simulate
from performance import returns
from risk import drawdown
from insights import findings


def load():
    db = sqlite3.connect((ROOT/'fundscope.sqlite').as_uri()+'?mode=ro',uri=True)
    try:
        data = {code:{} for code in [*funds,index]}
        for code,day,value in db.execute('select code,day,value from prices'):
            data[code][date.fromisoformat(day)] = float(value)
        return data
    finally:
        db.close()


def compare(codes=peers, start=None, end=None, amount=100000, strategy='lump',
            step=0, benchmark=False, data=None):
    if not 1<=len(codes)<=4 or len(set(codes))!=len(codes) or not set(codes)<=funds.keys():
        raise ValueError('Select one to four distinct fund codes from funds.csv')
    categories = {funds[c]['category'] for c in codes}
    if benchmark and categories != {'Mid Cap'}:
        raise ValueError('NIFTY Midcap 150 TRI is only available for mid-cap funds')
    data = load() if data is None else data
    keys = list(codes)+([index] if benchmark else [])
    shared = sorted(set.intersection(*(set(data[c]) for c in keys)))
    if not shared:
        raise ValueError('No common history')
    first = date.fromisoformat(start) if start else shared[0]
    last = date.fromisoformat(end) if end else shared[-1]
    days = [d for d in shared if first<=d<=last]
    if len(days)<2:
        raise ValueError('Select a period with at least two common dates')
    clipped = first<shared[0] or last>shared[-1]
    anchor = days[0] if first<shared[0] else first
    cash = schedule(days,amount,strategy,step,anchor)
    calendar_end = {d.year:d for d in shared}
    rows = {}
    for key in keys:
        nav = data[key]
        rows[key] = dict(name=index if key==index else funds[key]['name'],
                         nav=[nav[d] for d in days],
                         growth=[nav[d]/nav[days[0]]-1 for d in days],
                         **simulate(days,nav,cash), **drawdown(days,nav),
                         **returns(days,nav,calendar_end))
    ref = rows.pop(index,None)
    return dict(start=str(days[0]),end=str(days[-1]),clipped=clipped,
                dates=list(map(str,days)),mixed_categories=len(categories)>1,
                strategy=strategy, amount=amount, annual_step=step,
                payments={str(k):v for k,v in cash.items()},funds=rows,
                benchmark=ref,findings=findings(rows,ref))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--codes',nargs='+',default=peers)
    p.add_argument('--start')
    p.add_argument('--end')
    p.add_argument('--amount',type=float,default=100000)
    p.add_argument('--strategy',choices=['lump','sip'],default='lump')
    p.add_argument('--step',type=float,default=0,help='Annual SIP increase in percent')
    p.add_argument('--benchmark',action='store_true')
    args = vars(p.parse_args())
    args['step'] /= 100
    try:
        result = compare(**args)
    except ValueError as exc:
        p.error(str(exc))
    output = ROOT/'comparison.json'
    output.write_text(json.dumps(result,allow_nan=False,separators=(',',':')),encoding='utf8')
    print(result['start'], 'to',result['end'],len(result['payments']),'payments')
    if result['clipped']:
        print('Period shortened to common history')
    if result['mixed_categories']:
        print('Different categories may have different risks')
    for r in [*result['funds'].values(),result['benchmark']]:
        if r:
            print(r['name'], 'INR',format(r['final'],',.2f'))
    print(output)
