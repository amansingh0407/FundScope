# FundScope Phase 2

Run Python 3.12 in the project folder. No extra packages are required.

    python comparison.py --benchmark
    python comparison.py --strategy sip --amount 10000 --step 10 --start 2017-01-01 --end 2026-12-31 --benchmark
    python comparison.py --codes 118668 118989 119775 127042 --amount 100000
    python -m unittest -q

Each run replaces comparison.json. The default uses a single INR 100,000 investment in the four mid-cap funds. Choose one to four codes from funds.csv. The mid-cap benchmark is optional and restricted to mid-cap comparisons. Mixed categories trigger a warning.

## How to interpret the comparison

- The engine uses only dates available for every selected series. It shows the actual dates, and flags ranges beyond common history. It never fills missing NAVs.
- SIP payments use the requested day of the month or the last day of a shorter month. A payment moves forward to the next common date. No payment occurs on the final valuation date. Annual increases start with instalment 13. If the requested start predates common history, the SIP starts on the first shared date.
- Portfolio values include deposits. Absolute return is profit divided by total contributions. Annualized return uses dated payments and a 365-day year. A single payment reduces to compound annual growth. Very short periods can produce extreme annualized rates. A result beyond numeric range is unavailable.
- Fund growth, drawdowns, calendar years and rolling returns use NAVs so deposits cannot disguise losses. Full calendar years require the previous December close inside the selected period. Trailing periods use the last common date on or before the anniversary. Missing horizons return null. Rolling periods start on each available date and end on or before its anniversary.
- Recovery counts calendar days from the deepest trough until the old peak is regained. Missing recovery means either no decline or no recovery yet. Consistency means the lowest standard deviation of at least two rolling one-year returns. These overlapping windows are descriptive. Ties are retained.
- Results assume fractional units at published NAV, no taxes, loads, transaction fees or execution delays. The index is a hypothetical comparison. Historical results do not forecast future returns.

## Dashboard fields

The shared dates align with values, contributions, growth, nav and drawdowns. Use trailing for grouped bars, calendar for the yearly heatmap, invested and profit for the wealth breakdown, and rolling for timing charts. Rates in JSON are decimal fractions. The command line accepts step increases in percent.

## Validation on the Phase 1 snapshot

The full comparison has 3,156 dates from 25 February 2014 to 31 December 2026. A fixed INR 10,000 monthly SIP from 1 January 2017 through 31 December 2026 made 120 payments totalling INR 1,200,000. The first purchase occurred on 2 January 2017.

| Series | Final value (INR) |
|---|---:|
| Nippon India Growth Mid Cap | 3,330,786.93 |
| HDFC Mid Cap | 3,246,852.07 |
| Kotak Mid Cap | 3,091,625.07 |
| Motilal Oswal Midcap | 3,521,507.11 |
| NIFTY Midcap 150 TRI | 2,984,096.22 |

Tests cover 66 fund and strategy combinations, terminal value reconciliation, known annualized rates, dates, risk, missing horizons, input errors and chart alignment. The historical tests use the Phase 1 snapshot. No independent commercial calculator was used.
