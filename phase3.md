# FundScope dashboard

Open docs/index.html in a modern browser. All data and code are embedded. No server, build tools or internet connection are needed to view the comparison.

Dark mode is the default. Use Light or Dark in the header to save your preference where browser storage is available. The top strip compares the last two shared dates. The mini charts show NAV change over their own lookback period. Select a results column to sort the funds. The benchmark stays last.

Choose one to four plans. Select the empty option to remove a plan. Period shortcuts end on the latest shared date and use the preceding common date for a non-trading anniversary. The latest snapshot is frozen. Different categories disable the mid-cap reference. Select a chart legend entry to hide a series. Drag over the growth plot to zoom. CSV exports the daily data for the full comparison. Print / PDF uses the browser print dialog.

Rebuild with python build_site.py after changing web sources or the database. Run python -m unittest -b with Node.js installed for parity checks. Optional python check_layout.py uses an isolated headless Chrome profile to check five widths. It requires a working Chrome installation.

The HTML includes the full historical dataset. Keep it private unless redistribution rights are confirmed. No public hosting is enabled by the build.
