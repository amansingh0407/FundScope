# FundScope Phase 1 | 2 January 2027

The database contains 67,007 AMFI Direct Growth NAVs across 22 schemes and 3,467 NIFTY Midcap 150 TRI values. The primary comparison covers 25 February 2014 through 31 December 2026. Use the intersection of available dates for each comparison. The four funds share 3,159 observations, including 3,156 with the index. Exclude 31 March 2024, 2025 and 2026 from comparisons with the index. Do not fill missing prices.

Sources and reproduction

- python phase1.py --update refreshes fund NAVs using AMFI historical reports. See review for excluded rows. The 31 December 2026 snapshot in funds.csv comes from https://portal.amfiindia.com/spages/NAVAll.txt
- python benchmark.py imports the saved tab-separated date and total return columns from NSE_Midcap150_2013_2026.txt. Source https://www.niftyindices.com/reports/historical-data > Total returns Index Values > Equity > Broad Market Indices > NIFTY MIDCAP 150. Each calendar year 2013 through 2026 was collected separately. This snapshot does not refresh online.
- python -m unittest runs offline checks. coverage.csv summarizes the stored observations.
- The mid-cap benchmark is for mid-cap comparisons only. Current category labels may differ from historical mandates. The fund list is a selected sample. These checks do not independently verify every NAV.
