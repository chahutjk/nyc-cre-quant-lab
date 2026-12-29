# NYC Commercial Real Estate Quant Lab (`nyc-cre-quant-lab`)

Institutional Python underwriting toolkit for New York City commercial multifamily and mixed-use acquisitions, debt sizing, floating-rate SOFR stress testing, and private equity LP/GP waterfall modeling.

## Modules

| Module | Scope | Core Metrics |
| :--- | :--- | :--- |
| `nyc_cre_quant.dscr_simulator` | Commercial mortgage sizing (`min(LTV, DSCR, Debt Yield)`) and floating-rate SOFR shock simulator (IO period, 30-yr amortization, balloon payoff, SOFR interest-rate cap strike) | Implied LTV, IO vs. Amortizing DSCR, Debt Yield, Mortgage Constant (`k`), Covenant Breach (`<1.15x`) |
| `nyc_cre_quant.acris_pluto` | Live Socrata ingestion from NYC `MapPLUTO` (`64uk-42ks`) and `ACRIS` Real Property Legals/Master (`8h5j-fqxa`, `bnx9-e6tj`) + 10-Year US Treasury cap-rate spread calculator | BBL verification, Built vs. Max FAR (unused air rights SF), Price/Unit, Price/GSF, Cap-Rate Spread (`bps`) |
| `nyc_cre_quant.dcf_waterfall` | 5-Year commercial acquisition DCF and compounded 2-tier LP/GP IRR promote waterfall (`90/10` co-invest, `8.0%` preferred return hurdle, `70/30` promote split) | Unlevered IRR, Levered IRR, Equity Multiple (`EMx`), Net LP IRR/EMx, Net GP IRR/EMx |

## Verified NYC Benchmark Asset

All deterministic tests and sample underwriting outputs in [`outputs/benchmark_289_bonner_pl.md`](outputs/benchmark_289_bonner_pl.md) are anchored to a verified Bronx commercial multifamily parcel from NYC Open Data:

- **Property:** `289 Bonner Place, Bronx, NY 10456` (`BBL 2-02423-0016`)
- **MapPLUTO Profile:** Class `C1` (9 Residential Units, `6,840` GSF, `2,494` Lot SF, `R7-1` Zoning, `2.74` Built FAR vs. `3.44` Max Residential FAR -> `1,745.8` SF unused residential air rights)
- **ACRIS Recorded History:** Deed CRFN `2018000126301` (`$1,825,000.00`) | Mortgage CRFN `2018000126304` (`$529,727.03`)

## Quickstart

```bash
pip install -e ".[dev]"
pytest -v
python scripts/generate_benchmark_feed.py
```
