# Release checks and limitations

## Values checked against the February 2026 Nippon India product note

The direct plan uses INR 10,000 on the tenth of each month, starting in March and ending with the February 2026 payment. Valuation is on 27 February 2026. The next available NAV is used when the tenth is unavailable.

| Years | Published INR | Calculated INR | Published annual rate | Calculated annual rate |
|---:|---:|---:|---:|---:|
| 1 | 128,667 | 128,667.48 | 14.56% | 14.5621% |
| 3 | 469,600 | 469,600.10 | 18.42% | 18.4223% |
| 5 | 1,013,607 | 1,013,607.12 | 21.35% | 21.3532% |
| 10 | 3,682,515 | 3,682,515.02 | 21.35% | 21.3514% |

One independent fund house check cannot validate every NAV. The 22-fund consistency check compares two implementations that use the same underlying database. The step-up check also reconstructs 36 purchases in three separate blocks of 12.

## Release procedure

- Rebuild both HTML files. Unit tests reconcile cash flows, compare the Python and JavaScript results, verify the real snapshot and reconstruct the public demo using only seeded synthetic data.
- Chrome layout checks cover widths 320, 375, 768, 1100 and 1440. These checks require a working headless Chrome installation. They do not prove physical device behaviour or the appearance of a printer output.
- Capture only the dashboard in isolated browser profiles. Screenshots of the real-data dashboard belong in the private archive only.
- The publisher verifies the private branch after pushing and can deploy the fictional single-page build to a separate empty public repository. It never makes the research repository public.
- Before announcing a demo URL, confirm that the served HTML matches the synthetic build. No release is live solely because the files exist locally.

## Portfolio copy

**Resume**

Built FundScope with Python, SQLite and JavaScript to compare 22 Indian mutual funds using 67,007 NAV records. Modelled monthly and step-up SIPs, drawdowns and benchmark returns, and matched four published Nippon India SIP results to the stated precision.

**LinkedIn**

Would I have picked the same mid-cap fund if I invested monthly instead of all at once? I built FundScope to test that question. In my 2017–2026 comparison, two different funds led the two schedules. The most useful validation lesson came from matching a published SIP calculation. Moving the monthly purchase from the first to the tenth changed the result even though the monthly amount stayed the same.
The benchmark rates in the same Nippon SIP table also matched at 1, 3, 5 and 10 years (8.88%, 14.52%, 18.09% and 19.33%).
