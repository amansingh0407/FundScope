"""Rebuild the private comparison and a self-contained fictional demo."""
import json
import random
from datetime import date, timedelta
from pathlib import Path
from comparison import funds, load, index, peers
ROOT = Path(__file__).resolve().parent


def fictional():
    rng = random.Random(426)
    rows = {}
    for i,name in enumerate(['Cedar','Maple','Willow','Birch','Ash','Pine','Elm','Oak']):
        category = ['Mid Cap']*4+['Small Cap','Flexi Cap','Large Cap','Large & Mid Cap']
        rows['demo'+str(i)] = dict(name=name+' '+category[i]+' Fund',category=category[i],prices={})
    rows['Sample Index'] = dict(name='Sample Index',category='Index',prices={})
    levels = [100.]*len(rows)
    day = date(2013,1,1)
    while day<=date(2026,12,31):
        if day.weekday()<5:
            move = rng.gauss(.00045,.009)
            for i,row in enumerate(rows.values()):
                levels[i] *= 1+move+(rng.gauss(.00002,.005) if i<8 else 0)
                row['prices'][str(day)] = round(levels[i],4)
        day += timedelta(days=1)
    return rows


def render(payload, demo=False):
    html = (ROOT/'web/template.html').read_text(encoding='utf8')
    for filename in ['style.css','engine.js','export.js','app.js']:
        html = html.replace('@@'+filename+'@@',(ROOT/'web'/filename).read_text(encoding='utf8'))
    if demo:
        for i,k in enumerate(peers):
            html=html.replace("'"+k+"'", "'demo"+str(i)+"'")
        html=html.replace(".replace('Nippon India','Nippon')",'').replace(index,'Sample Index').replace('AMFI · NSE Indices','Synthetic data')
        html=html.replace('<body>','<body><div class="notice">DEMO &nbsp; / &nbsp; All funds, dates of simulated trades and index values are fictional. No actual performance is shown.</div>')
        html=html.replace("FundScope-","FundScope-DEMO-").replace("FundScope   ","FundScope DEMO   ")
        html=html.replace("The benchmark includes reinvested dividends","The fictional index")
        html=html.replace("The fictional index and is","The fictional index is")
        html=html.replace("FundScope ·","FundScope Demo ·")
    return html.replace('@@data@@',json.dumps(payload,separators=(',',':')).replace('<',r'\u003c'))


def build():
    payload={}
    for key,series in load().items():
        info = funds.get(key,dict(name=index,category='Index'))
        payload[key] = dict(name=info['name'],category=info['category'],
                            prices={str(d):series[d] for d in sorted(series)})
    for folder,body in [('docs',render(payload)),('demo',render(fictional(),True))]:
        out=ROOT/folder/'index.html'
        out.parent.mkdir(exist_ok=True)
        out.write_text(body,encoding='utf8')
        print('Built',out)

if __name__=='__main__':
    build()
