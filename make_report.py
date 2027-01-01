"""Recreate the five-page research note with ReportLab."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from comparison import ROOT,compare,load,peers,index
from statistics import median

c=canvas.Canvas(str(ROOT/'FundScope-Report.pdf'),pagesize=(595,842))
c.setTitle('FundScope | When the payment date matters')
c.setAuthor('Aman Singh')
ink='#102d38'; green='#006c64'; muted='#465f68'; pale='#edf4f3'
def txt(x,y,s,size=11,col=ink,font='Helvetica',right=False):
    assert 0<=x<=595 and 0<=y<=842
    w=c.stringWidth(s,font,size)
    assert (x-w>=0 if right else x+w<=595),s
    c.setFillColor(HexColor(col));c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,842-y,s)
def box(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,842-y-h,w,h,fill=1,stroke=0)
def para(y,s):
    for line in simpleSplit(s,'Helvetica',12,495):
        txt(46,y,line,12,muted); y+=18
    return y
def title(n,section,heading,sub):
    box(0,0,595,6,green)
    txt(46,50,'FUNDSCOPE     /     '+section.upper(),10,green,'Helvetica-Bold')
    txt(549,50,'INDIAN EQUITY FUNDS',9,muted,right=True)
    txt(46,108,heading,26,ink,'Helvetica-Bold')
    assert para(143,sub)<=220
    box(46,784,503,1,'#cbdedc')
    txt(46,805,'Aman Singh    /    FundScope research note    /    January 2027',9,muted)
    txt(549,805,f'{n}  /  5',10,green,right=True)
def table(y,cols,rows):
    for i,row in enumerate([cols]+rows):
        box(46,y,503,33,ink if not i else pale if i%2 else '#f9fbfa')
        for j,item in enumerate(row):
            x=[57,321,432,538][j]
            assert c.stringWidth(item,'Helvetica-Bold',10)<[152,106,104,100][j],item
            txt(x,y+21,item,10,'#ffffff' if not i else ink,'Helvetica-Bold' if not i or j==0 else 'Helvetica',j>0)
        y+=33
def note(y,h,s):
    txt(46,y,h,15,green,'Helvetica-Bold')
    assert para(y+25,s)<783
def pct(n):return f'{n:.2%}'
def cash(n):return f'{n:,.0f}'
data=load()
def sample(kind,amount,step=0):
    a=compare(peers,'2017-01-01','2026-12-31',amount,kind,step,True,data)
    return [*a['funds'].values(),a['benchmark']]
sip=sample('sip',10000);lump=sample('lump',100000);step=sample('sip',10000,.1)
names=['Nippon India Growth','HDFC Mid Cap','Kotak Mid Cap','Motilal Oswal Midcap','NIFTY Midcap 150 TRI']
title(1,'Findings','The leader changed with the schedule','Four mid-cap funds, one benchmark and the same ten calendar years. Nippon led for a single purchase. Motilal Oswal led for monthly purchases. The timing of the cash flows explains why these rankings can differ.')
txt(46,219,'Ending value of 120 monthly payments of INR 10,000',13,ink,'Helvetica-Bold')
for i,r in enumerate(sip):
    y=252+i*48
    txt(46,y,names[i],10)
    box(190,y-10,252*r['final']/max(f['final'] for f in sip),13,green if i==3 else '#789ca3')
    txt(549,y,cash(r['final']),11,ink,'Helvetica-Bold',True)
txt(46,490,'INR invested per series    1,200,000       /       First purchase    2 January 2017',10,muted)
note(546,'The monthly result','Motilal Oswal finished INR '+cash(sip[3]['final']-sip[-1]['final'])+' ahead of the hypothetical index investment. Each series used the same deposit dates and the same final valuation date of 31 December 2026.')
note(670,'What the comparison establishes','The ranking describes four selected Direct Growth plans over one period. It does not establish which fund will perform best in the future. This note is for education only.')
c.showPage()
title(2,'Investment method','Equal dates, different cash flows','Each column below shows an annualised return. A lump sum purchases units once. A monthly plan buys more units when the price is lower. The third plan increases its monthly payment by 10% after every 12 instalments.')
table(212,['Series','Lump sum','Monthly','Step-up'],[[n,pct(a['annualized']),pct(b['annualized']),pct(d['annualized'])] for n,a,b,d in zip(names,lump,sip,step)])
note(464,'What went in','The lump sum was INR 100,000. The fixed monthly schedule invested INR 1,200,000. The step-up schedule started at INR 10,000 per month and invested INR '+cash(step[0]['invested'])+'. Compare ending values only within a schedule.')
note(595,'How the numbers work','Units purchased equal each payment divided by that day’s unit price. The ending value equals total units multiplied by the last price. The annual return is the rate at which the dated payments would grow to that value, using a 365-day year.')
para(738,'The calculation allows fractional units and excludes exit loads, taxes and execution delays.')
c.showPage()
title(3,'Risk','How far did the funds fall?','A drawdown measures the fall from the highest unit price reached so far. Using unit prices keeps fresh deposits from masking a loss. Recovery starts at the lowest point and ends on the first date back at the old high.')
table(214,['Series','Fall','Low point','Days back'],[[n,pct(r['deepest']),r['trough'],str(r['recovery_days'])] for n,r in zip(names,sip)])
note(462,'A smaller fall can still take months to recover','Nippon had the smallest peak-to-trough decline among the four funds. It took 224 calendar days after its low to recover. Motilal Oswal took 268 days even though it delivered the highest ending value for monthly investors.')
note(596,'Interpreting the time period','Each series uses its own peak and trough within the shared period. The timing differs across funds. When a prior high has not been regained, the dashboard leaves recovery time open. A comparison ending earlier could therefore give a different result.')
c.showPage()
title(4,'Verification','Checking the payment date','Nippon’s February 2026 report uses a monthly investment of INR 10,000 on the tenth. FundScope used the next available NAV when needed and valued the units on 27 February 2026. Values below are rounded to the nearest rupee.')
rows=[]
for y,amount,rate in [(1,128667,14.56),(3,469600,18.42),(5,1013607,21.35),(10,3682515,21.35)]:
    r=compare(['118668'],f'{2026-y}-03-10','2026-02-27',10000,'sip',data=data)['funds']['118668']
    assert round(r['final'])==amount and round(100*r['annualized'],2)==rate
    rows.append([str(y)+' year'+('s' if y>1 else ''),cash(amount),cash(r['final']),pct(r['annualized'])])
table(217,['Horizon','Published INR','FundScope INR','Annual return'],rows)
note(435,'Why the first of the month gives another result','For the one-year check, moving purchases to the first available date of each month produced INR 129,461 instead of INR 128,667. A valid replication must match both the payment amount and the schedule.')
note(576,'Scope of the check','All four ending values and annual returns matched the published precision. This is a check of one Direct Growth plan, not a factsheet audit of all 22 funds. Python and JavaScript were also compared against each other across the fund universe.')
url='https://mf.nipponindiaim.com/FundsAndPerformance/ProductNotes/NipponIndia-Growth-Mid-Cap-Fund-Feb-2026.pdf'
txt(46,732,'Source: Nippon India Growth Mid Cap Fund, February 2026, direct plan SIP table',11,green)
c.linkURL(url,(46,100,531,128))
c.showPage()
title(5,'Data and limitations','What the dashboard compares','FundScope aligns every selected fund and optional index on common dates. It never substitutes a zero for a missing price. The benchmark is available only for mid-cap selections.')
table(213,['Data series','Start','End','Observations'],[
['Fund records','2013-01-01','2027-01-01','67,007'],['Midcap 150 TRI','2013-01-01','2026-12-31','3,467'],['Four mid-cap peers','2014-02-25','2026-12-31','3,159'],['Peers with index','2014-02-25','2026-12-31','3,156']])
note(425,'Three dates differ','The funds had unit prices on 31 March in 2024, 2025 and 2026 without a matching index value. Turning on the benchmark excludes those dates and can change the purchase date.')
note(542,'Limits on interpretation','The fund sample was selected from current schemes. It excludes many closed or merged funds, and earlier mandates may differ from today’s category. Rolling windows overlap, so the share of profitable windows is not a forecast.')
for i,(label,url) in enumerate([('AMFI  /  Historical NAVs','https://www.amfiindia.com/net-asset-value/nav-download'),('NSE Indices  /  Total returns index values','https://www.niftyindices.com/reports/historical-data'),('NSE Indices  /  Terms of use','https://www.niftyindices.com/terms-of-use')]):
    y=687+i*24
    txt(46,y,label,11,green,'Helvetica-Bold')
    c.linkURL(url,(46,840-y,480,856-y))
c.save()
