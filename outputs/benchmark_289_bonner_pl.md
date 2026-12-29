# NYC Benchmark Underwriting Output — 289 Bonner Place, Bronx, NY 10456

## 1. Verified NYC MapPLUTO & ACRIS Parcel Record
- **BBL:** `2-02423-0016` | **Class:** `C1` (9 Residential Units, 6,840 GSF, Built 1931)
- **Zoning:** `R7-1` | **Built FAR:** `2.74` vs. **Max Resid FAR:** `3.44` (`1,745.8` buildable air-rights SF)
- **Recorded Deed (ACRIS CRFN `2018000126301`):** `$1,825,000.00` (`$202,777.78`/unit | `$266.81`/GSF)
- **Recorded Mortgage (ACRIS CRFN `2018000126304`):** `$529,727.03`

## 2. Debt Sizing & Cap-Rate Spread
- **Year-1 NOI:** `$127,750.00` | **Going-In Cap Rate:** `7.00%` | **Spread vs. 10Y UST (`4.35%`):** `+265.0 bps`
- **Max Commercial Loan (`min(65% LTV, 1.25x DSCR, 9.0% DY)`):** `$1,186,250.00` (**Binding Constraint:** `LTV`)
- **Implied LTV:** `65.00%` | **Amortizing DSCR:** `1.42x` | **Debt Yield:** `10.77%`

## 3. SOFR Rate-Shock Matrix (Unhedged vs. 5.50% SOFR Rate Cap)
| SOFR Shock | Unhedged Rate | Unhedged Amort DSCR | Capped Rate (5.50% Strike) | Capped Amort DSCR | Covenant Breach (<1.15x, Unhedged) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `-100 bps` | `5.50%` | `1.581x` | `5.50%` | `1.581x` | `PASS` |
| `-50 bps` | `6.00%` | `1.497x` | `6.00%` | `1.497x` | `PASS` |
| `+0 bps` | `6.50%` | `1.420x` | `6.50%` | `1.420x` | `PASS` |
| `+50 bps` | `7.00%` | `1.349x` | `7.00%` | `1.349x` | `PASS` |
| `+100 bps` | `7.50%` | `1.283x` | `7.50%` | `1.283x` | `PASS` |
| `+150 bps` | `8.00%` | `1.223x` | `7.70%` | `1.259x` | `PASS` |
| `+200 bps` | `8.50%` | `1.167x` | `7.70%` | `1.259x` | `PASS` |
| `+300 bps` | `9.50%` | `1.067x` | `7.70%` | `1.259x` | `BREACH` |

## 4. 5-Year DCF & 2-Tier LP/GP IRR Promote Waterfall (`90/10` Co-Invest, `8.0%` Pref -> `70/30` Promote)
- **Total Acquisition Cost (incl. 3% closing):** `$1,879,750.00` | **Total Equity:** `$693,500.00`
- **Unlevered IRR:** `9.87%` | **Levered Deal IRR:** `14.80%` (`1.88x` EMx)
- **LP Net IRR:** `13.43%` (`1.77x` EMx) | **GP Net IRR (with Promote):** `24.79%` (`2.81x` EMx)
