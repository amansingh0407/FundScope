import unittest
from datetime import date, timedelta
import json
from comparison import compare, load, funds, peers, index
from investment import schedule, shift, xirr, simulate
from risk import drawdown
from performance import returns
from insights import findings


class Engine(unittest.TestCase):
    def test_flat_and_step(self):
        days = [shift(date(2020,1,31),i) for i in range(25)]
        cash = schedule(days,1000,'sip',.1)
        self.assertEqual(len(cash),24)
        self.assertEqual(sum(cash.values()),25200)
        self.assertEqual(days[1],date(2020,2,29))
        self.assertEqual(days[2].day,31)
        self.assertAlmostEqual(simulate(days,dict.fromkeys(days,10),cash)['annualized'],0)

    def test_weekend(self):
        days = [date(2024,1,5),date(2024,2,5),date(2024,3,4)]
        self.assertEqual(len(schedule(days,500,'sip',0,date(2024,1,4))),2)

    def test_returns(self):
        d = date(2022,1,1)
        b,c = d+timedelta(days=365),d+timedelta(days=730)
        self.assertAlmostEqual(xirr({d:100,b:100},c,231),.1)
        self.assertAlmostEqual(xirr({d:100},b,70),-.3)
        self.assertAlmostEqual(returns([d,b,c],{d:100,b:110,c:121})['trailing'][1],.1)

    def test_recovery(self):
        days = [date(2021,1,i) for i in range(1,6)]
        nav = dict(zip(days,[100,80,90,100,95]))
        self.assertAlmostEqual(drawdown(days,nav)['deepest'],-.2)
        self.assertEqual(drawdown(days,nav)['recovery_days'],2)
        self.assertIsNone(drawdown(days[:3],nav)['recovery_days'])

    def test_invalid(self):
        for codes in ([],peers*2,peers[:1]*2,['fake']):
            with self.assertRaises(ValueError):
                compare(codes)
        with self.assertRaises(ValueError):
            compare(['118632'],benchmark=True)
        for cash,step in [(0,0),(-5,0),(float('nan'),0),(1,.3)]:
            with self.assertRaises(ValueError):
                schedule([],cash,'sip',step)


class Historical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()

    def test_all_funds(self):
        self.assertEqual(len(funds),22)
        for key in funds:
            series = self.data[key]
            days = sorted(series)
            for kind,step in [('lump',0),('sip',0),('sip',.1)]:
                cash = schedule(days,10000,kind,step)
                r = simulate(days,series,cash)
                expected = sum(v*series[days[-1]]/series[d] for d,v in cash.items())
                self.assertAlmostEqual(expected,r['final'],places=5)
                rate = r['annualized']
                fv = sum(v*(1+rate)**((days[-1]-d).days/365) for d,v in cash.items())
                self.assertAlmostEqual(fv,r['final'],places=4)

    def test_chart_and_date_alignment(self):
        out = compare(start='2017-01-01',end='2026-12-31',amount=10000,
                      strategy='sip',benchmark=True,data=self.data)
        self.assertEqual(len(out['payments']),120)
        self.assertNotIn('2024-03-31',out['dates'])
        json.dumps(out,allow_nan=False)
        for row in [*out['funds'].values(),out['benchmark']]:
            self.assertEqual(row['invested'],1200000)
            self.assertEqual(len(row['calendar']),9)
            for key in ['nav','growth','values','contributions','drawdowns']:
                self.assertEqual(len(row[key]),len(out['dates']))
            self.assertIsNone(row['trailing'][10])
            self.assertTrue(row['rolling'][5]['windows'])
        self.assertEqual(out['findings']['highest_value'],['127042'])

    def test_short(self):
        out = compare(['118632','118668'],start='2026-12-01',end='2026-12-20',data=self.data)
        self.assertTrue(out['mixed_categories'])
        self.assertEqual(out['findings']['most_consistent'],[])
        self.assertIsNone(out['findings']['beat_benchmark'])
        with self.assertRaises(ValueError):
            compare(start='2027-01-01',end='2019-01-01',data=self.data)
