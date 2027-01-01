# FundScope

Compare up to four Indian mutual funds on the dates they have in common. Enter a lump sum or a monthly SIP, change the annual increase and inspect the result against a mid-cap total return index.

**Private research archive.** Open `docs/index.html` locally for the full comparison. The separate `demo/index.html` contains only fictional examples. Publish only the demo directory. The repository and its history contain raw third-party data and must stay private unless appropriate permission has been obtained.

## How the investment schedule changed the ranking

From January 2017 through December 2026, the largest final balance for 120 monthly payments of INR 10,000 belonged to Motilal Oswal. For INR 100,000 invested once at the start, Nippon finished first. Each column represents a different investment schedule.

| Direct growth plan or reference | Monthly plan, INR | Single deposit, INR |
|---|---:|---:|
| Nippon India Growth Mid Cap | 3,330,787 | 565,645 |
| HDFC Mid Cap | 3,246,852 | 525,413 |
| Kotak Mid Cap | 3,091,625 | 527,055 |
| Motilal Oswal Midcap | 3,521,507 | 543,259 |
| NIFTY Midcap 150 TRI | 2,984,096 | 504,115 |

[Five-page research note](FundScope-Report.pdf) · [Calculation methods](phase2_report.md) · [Dashboard controls](phase3.md) · [Release checks](VALIDATION.md)

## Use the dashboard

1. Select one to four plans. Empty a slot to remove a plan. Comparing categories disables the mid-cap reference.
2. Set dates or choose a preset. All displayed series share the same dates. The top strip shows the change between the last two observations.
3. Select a table heading to sort. Inspect points by touch, pointer or arrow keys. Drag on the investment chart to zoom. Export daily rows as CSV, charts as PNG or use Print / PDF.

## Reproduce the analysis

Python 3.12 and SQLite are sufficient for calculation and the static build. The JavaScript tests require Node.js. Report generation also needs ReportLab.

```powershell
python comparison.py --strategy sip --amount 10000 --start 2017-01-01 --end 2026-12-31 --benchmark
python build_site.py
python -m unittest -b
python check_layout.py
python make_report.py
```

The snapshot includes 67,007 NAVs for 22 funds and 3,467 index values. The four default funds share 3,159 dates, reduced to 3,156 with the index. The full comparison starts on 25 February 2014 and ends on 31 December 2026. No missing prices are filled.

## Maintenance and sources

- [AMFI historical NAV reports](https://www.amfiindia.com/net-asset-value/nav-download) supply fund prices. Run `python phase1.py --update` on a working copy, review flagged rows and inspect `coverage.csv` before rebuilding. Recheck frozen tests and report dates for any new release.
- [NSE Indices historical data](https://www.niftyindices.com/reports/historical-data) supplies the total return series. The benchmark importer reads the saved 2013–2026 annual reports. Refreshing NAVs alone never advances the benchmark. [Terms of use](https://www.niftyindices.com/terms-of-use).
- [Nippon India Growth Mid Cap Fund, February 2026](https://mf.nipponindiaim.com/FundsAndPerformance/ProductNotes/NipponIndia-Growth-Mid-Cap-Fund-Feb-2026.pdf) provides the independent SIP check. See the direct plan table.

The sample consists of selected current funds. It excludes many closed or merged plans. Mandates may have changed. The index is a hypothetical investment. Fractional units, no exit loads, no taxes and same-day execution are assumed. Overlapping rolling windows are descriptive. This is educational analysis, not investment advice.

## Publishing

Run `python release.py` to check both builds in Chrome, capture private screenshots and publish the private research release. Run `python release.py --archive-only` to allow private backup even if Chrome checks are blocked. The publisher expects the original Phase 2 commit and stops on unexpected remote changes.

For public hosting use `python release.py --demo` with the GitHub CLI authenticated as the owner. This creates a separate public FundScope-Demo repository with only the fictional HTML. The command verifies the deployed page. Run `python release.py --verify` to recheck a delayed deployment. Never select the private repository's docs folder as a public Pages source.
