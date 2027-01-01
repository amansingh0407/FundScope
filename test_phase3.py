"""Verify the offline dashboard engine against the Python reference."""
import json
import shutil
import subprocess
import unittest
from comparison import ROOT, compare, load, peers, funds, index


@unittest.skipUnless(shutil.which('node'),'Node required for JS parity tests')
class Dashboard(unittest.TestCase):
    def test_parity(self):
        cases = [(peers, '2017-01-01','2026-12-31',True,0,True),
                 (peers,'2014-02-25','2026-12-31',False,0,True),
                 (peers,'2018-01-31','2026-11-25',True,.1,False)]
        keys = list(funds)
        cases += [(keys[i:i+4],'2013-01-01','2026-12-31',True,.05,False)
                  for i in range(0,len(keys),4)]
        code = """
const html=require('fs').readFileSync('docs/index.html','utf8');
const db=JSON.parse(html.split('type="application/json">')[1].split('</script>')[0]);
const {runModel}=require('./web/engine.js');
const cases=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(cases.map(([keys,a,b,sip,step,bench])=>{
  if(bench)keys.push('NIFTY Midcap 150 TRI');
  const m=runModel(db,keys,a,b,10000,sip,step);
  return [m.dates,m.rows.map(r=>[r.final,r.annualized,r.deepest,r.recovery,r.calendar,r.trailing,r.rolling[1].length])];
})));
"""
        js = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,
                          input=json.dumps(cases),text=True))
        data=load()
        for (codes,a,b,sip,step,bench),(dates,rows) in zip(cases,js,strict=True):
            ref=compare(codes,a,b,10000,'sip' if sip else 'lump',step,bench,data)
            self.assertEqual(dates,ref['dates'])
            results=list(ref['funds'].values())+([ref['benchmark']] if bench else [])
            for expected,actual in zip(results,rows,strict=True):
                for k,v in zip(['final','annualized','deepest'],actual):
                    self.assertAlmostEqual(expected[k],v,places=6)
                self.assertEqual(expected['recovery_days'],actual[3])
                for field,obj in zip(['calendar','trailing'],actual[4:6]):
                    self.assertEqual(len(expected[field]),len(obj))
                    for key,val in expected[field].items():
                        self.assertAlmostEqual(val,obj[str(key)])
                self.assertEqual(len(expected['rolling'][1]['windows']),actual[6])

