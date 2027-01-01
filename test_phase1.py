import unittest, tempfile
from phase1 import *

from unittest.mock import patch

class Checks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch('phase1.ROOT',Path(folder.name)))
        self.db = sqlite3.connect(':memory:')
        init(self.db)
        self.addCleanup(self.db.close)

    def test_snapshot(self):
        self.assertEqual(len(funds),22)
        self.assertEqual(len(set(f['category'] for f in funds.values())),5)
        self.assertEqual(shared(self.db,peers),[str(anchor)])
        self.assertEqual(shared(self.db,peers+[index]),[])

    def test_history(self):
        data = 'Scheme Code;Scheme Name;ISIN Growth;ISIN Reinvestment;Net Asset Value;Repurchase Price;Sale Price;Date\n118668;Test;INF204K01E54;-;123.4;;;02-Jan-2013'
        for _ in range(2):
            history(self.db,data,start,anchor)
        self.assertEqual(shared(self.db,peers[:1]),['2013-01-02',str(anchor)])
        self.assertEqual(shared(self.db,peers),[str(anchor)])
        with self.assertRaises(ValueError):
            history(self.db,data.replace('INF','BAD'),start,anchor)

    def test_reject(self):
        for value in ['0','-1','NaN','999']:
            with self.assertRaises(ValueError):
                put(self.db,peers[0],anchor,value)

    def test_index(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.csv'
            path.write_text('Date,Total Returns Index,Net Total Return Index\n31-Dec-2026,123,110')
            benchmark(self.db,path)
            self.assertEqual(shared(self.db,peers+[index]),[str(anchor)])
            self.assertEqual(self.db.execute('select value from prices where code=?',(index,)).fetchone()[0],'123')

    def test_legacy_batch(self):
        raw = """Scheme Code;Scheme Name;ISIN Growth;ISIN Reinvestment;Net Asset Value;Date
119018;HDFC Top 200 Direct Plan Growth;-;-;21;02-Jan-2013
119018;HDFC Top 200 Direct Plan Growth;INF999999999;-;22;03-Jan-2013
119018;HDFC Top 200 Regular Growth;;;23;04-Jan-2013
118668;Reliance Growth Fund Direct Growth;;;24;04-Jan-2013"""
        self.assertFalse(history(self.db,raw,start,anchor))
        self.assertEqual(shared(self.db,['119018']),['2013-01-02',str(anchor)])
        self.assertEqual(shared(self.db,['118668']),['2013-01-04',str(anchor)])

    def test_zero_nav_does_not_block_valid_rows(self):
        import phase1
        raw = 'Scheme Code;Scheme Name;ISIN Growth;Net Asset Value;Date\n'
        for day,value in enumerate(['121','0.0000','122','-1','NaN','bad'],6):
            raw += f'120505;Axis;INF846K01EH3;{value};{day:02d}-Apr-2013\n'
        self.assertFalse(history(self.db,raw,start,anchor))
        self.assertEqual(shared(self.db,['120505']),['2013-04-06','2013-04-08',str(anchor)])
        review = next((phase1.ROOT/'review').glob('*.csv')).read_text()
        self.assertIn('0.0000;07-Apr-2013',review)

    @patch('phase1.time.sleep')
    @patch('phase1.urlopen')
    def test_interrupted_transfer(self, request, sleep):
        from unittest.mock import MagicMock
        def reply(day):
            r = MagicMock()
            r.__enter__.return_value.read.return_value = (
                'Scheme Code;ISIN Growth;Net Asset Value;Date\n'
                f'120505;INF846K01EH3;123;{day}-Jan-2013').encode()
            return r
        broken = MagicMock()
        broken.__enter__.return_value.read.side_effect = IncompleteRead(b'partial',10)
        request.side_effect = [broken]*3 + [reply('02'),broken,reply('17')]
        hi = date(2013,1,30)
        self.assertEqual(fetch_range(self.db,start,hi,anchor),[])
        self.assertEqual(shared(self.db,['120505']),['2013-01-02','2013-01-17',str(anchor)])
        self.assertEqual(request.call_count,6)
        self.assertEqual(fetch_range(self.db,start,date(2013,1,15),anchor),[])
        self.assertEqual(request.call_count,6)
        self.assertEqual(fetch_range(self.db,start,hi,anchor),[])
        self.assertEqual(request.call_count,6)

    def test_benchmark_download_validation(self):
        import benchmark as tri
        def row(day):
            return {'Index Name':'Nifty Midcap 150','Date':day.strftime('%d %b %Y'),'TotalReturnsIndex':'123','NTR_Value':'111'}
        with self.assertRaises(ValueError):
            tri.save(self.db,[row(start),row(anchor)])
        with self.assertRaises(ValueError):
            tri.save(self.db,[row(start),dict(row(anchor),indexname='NIFTY 50')])
        self.assertEqual(shared(self.db,[index]),[])
        rows=[row(start+timedelta(days=i)) for i in range((anchor-start).days+1)]
        self.assertEqual(tri.save(self.db,rows),len(rows))
        self.assertEqual(self.db.execute('select value from prices where code=?',(index,)).fetchone()[0],'123')

    def test_index_formats(self):
        import benchmark as tri
        rows = [{'Index Name':'Nifty Midcap 150','TotalReturnsIndex':'123'}]
        for data in (rows,{'d':rows},{'d':str(rows)},{'d':tri.json.dumps(rows)}):
            raw = tri.json.dumps(data).encode('utf-8-sig')
            self.assertEqual(tri.decode(raw),rows)
            self.assertEqual(tri.decode(tri.gzip.compress(raw)),rows)
        for raw in (b' <html>',b'',b'{"d":"[]"}',b' [invalid'):
            with self.assertRaises(ValueError):
                tri.decode(raw)
