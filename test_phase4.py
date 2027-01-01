import json
import math
import unittest
from datetime import date
from comparison import ROOT, load, compare, index, peers, funds
from build_site import fictional, render



class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load()

    def test_nippon_published_sip(self):
        for years,value,rate in [(1,128667,14.56),(3,469600,18.42),
                                 (5,1013607,21.35),(10,3682515,21.35)]:
            row=compare(['118668'],f'{2026-years}-03-10','2026-02-27',
                        10000,'sip',data=self.data)['funds']['118668']
            self.assertEqual(round(row['final']),value)
            self.assertEqual(round(row['annualized']*100,2),rate)
        self.assertEqual(self.data['118668'][date(2026,2,27)],4747.6248)

    def test_published_benchmark(self):
        for years,rate in [(1,8.88),(3,14.52),(5,18.09),(10,19.33)]:
            result=compare(['118668'],f'{2026-years}-03-10','2026-02-27',
                           10000,'sip',benchmark=True,data=self.data)
            self.assertEqual(round(result['benchmark']['annualized']*100,2),rate)

    def test_step_up_independent(self):
        # Explicit 12-month blocks. Jan 2020 to Jan 2023, with no sale-day purchase.
        nav=self.data['118668']
        days=sorted(nav)
        expected=0
        for year,monthly in [(2020,10000),(2021,11000),(2022,12100)]:
            for month in range(1,13):
                trade=next(d for d in days if d>=date(year,month,10))
                expected+=monthly/nav[trade]
        row=compare(['118668'],'2020-01-10','2023-01-10',10000,'sip',.1,data=self.data)['funds']['118668']
        self.assertAlmostEqual(row['units'],expected)
        self.assertEqual(row['invested'],397200)

    def test_exclusions(self):
        common=set.intersection(*(set(self.data[k]) for k in peers))
        self.assertEqual(common-self.data[index].keys(),{date(y,3,31) for y in (2024,2025,2026)})
        self.assertTrue(all(math.isfinite(v) and v>0 for s in self.data.values() for v in s.values()))

    def test_private_payload(self):
        page=(ROOT/'docs/index.html').read_text('utf8')
        data=json.loads(page.split('type="application/json">')[1].split('</script>')[0])
        for key,values in self.data.items():
            self.assertEqual(data[key]['prices'],{str(d):v for d,v in values.items()})

    def test_demo_isolation(self):
        actual=(ROOT/'demo/index.html').read_text('utf8')
        self.assertEqual(actual,render(fictional(),True))
        self.assertIn('fictional',actual)
        for name in [index,*[f['name'] for f in funds.values()]]:
            self.assertNotIn(name,actual)
        self.assertNotIn('@@',actual)
        self.assertNotIn('https://',actual)
        self.assertNotIn('fundscope.sqlite',actual)

