#!/usr/bin/env python3
"""Generate verified underwriting JSON + Markdown summary on 289 Bonner Place, Bronx, NY 10456."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nyc_cre_quant import (
    DCFInputs,
    LoanTerms,
    NYCMultifamilyComp,
    WaterfallTerms,
    compute_cap_rate_spread,
    run_5yr_dcf_and_waterfall,
    run_sofr_shock_matrix,
    size_max_loan,
)


def main() -> None:
    asset = NYCMultifamilyComp(
        bbl="2-02423-0016",
        address="289 Bonner Place, Bronx, NY 10456",
        zipcode="10456",
        bldg_class="C1",
        units_res=9,
        units_total=9,
        gross_sqft=6840,
        lot_sqft=2494,
        zoning="R7-1",
        built_far=2.74,
        max_resid_far=3.44,
        year_built=1931,
        assessed_total=439200.00,
        deed_crfn="2018000126301",
        deed_date="2018-04-16",
        deed_price=1825000.00,
        mortgage_crfn="2018000126304",
        mortgage_amount=529727.03,
    )

    # Underwriting assumptions anchored to 9-unit Bronx C1 walk-up ($2,050/mo avg rent/unit)
    gpr_yr1 = 9 * 2050.0 * 12.0  # $221,400
    vacancy = 0.05               # $11,070 -> EGI $210,330
    opex_yr1 = 82580.0           # Taxes + Insurance + Heat/Water + R&M + Mgmt -> NOI $127,750 (7.00% cap on $1.825M)
    noi_yr1 = gpr_yr1 * (1.0 - vacancy) - opex_yr1

    spread = compute_cap_rate_spread(noi=noi_yr1, price=asset.deed_price, treasury_10y=0.0435)

    loan_terms = LoanTerms(
        property_value=asset.deed_price,
        noi=noi_yr1,
        base_sofr=0.0430,
        credit_spread=0.0220,
        amort_years=30,
        io_years=2,
        term_years=5,
        max_ltv=0.65,
        min_dscr=1.25,
        min_debt_yield=0.090,
        rate_cap_strike=0.0550,
    )
    sizing = size_max_loan(loan_terms)
    shocks_capped = run_sofr_shock_matrix(loan_terms, loan_principal=sizing.max_proceeds)

    unhedged_terms = LoanTerms(
        property_value=asset.deed_price,
        noi=noi_yr1,
        base_sofr=0.0430,
        credit_spread=0.0220,
        amort_years=30,
        io_years=2,
        term_years=5,
        max_ltv=0.65,
        min_dscr=1.25,
        min_debt_yield=0.090,
        rate_cap_strike=None,
    )
    shocks_unhedged = run_sofr_shock_matrix(unhedged_terms, loan_principal=sizing.max_proceeds)

    dcf_inputs = DCFInputs(
        purchase_price=asset.deed_price,
        closing_costs_pct=0.03,
        year1_gross_potential_rent=gpr_yr1,
        vacancy_pct=vacancy,
        year1_opex=opex_yr1,
        annual_capex_reserve=4500.0,  # $500/unit/yr replacement reserve
        rent_growth_rate=0.0325,
        opex_growth_rate=0.025,
        exit_cap_rate=0.0675,
        selling_costs_pct=0.03,
        loan_amount=sizing.max_proceeds,
        interest_rate=loan_terms.base_sofr + loan_terms.credit_spread,
        io_years=2,
        amort_years=30,
        hold_years=5,
    )
    dcf_out = run_5yr_dcf_and_waterfall(dcf_inputs, WaterfallTerms())

    payload = {
        "benchmark_asset": {
            **asdict(asset),
            "price_per_unit": asset.price_per_unit,
            "price_per_gsf": asset.price_per_gsf,
            "unused_resid_far": asset.unused_resid_far,
            "buildable_air_rights_sqft": asset.buildable_air_rights_sqft,
        },
        "year1_noi": round(noi_yr1, 2),
        "cap_rate_spread": spread,
        "loan_sizing": asdict(sizing),
        "sofr_shock_capped_550bps": [asdict(r) for r in shocks_capped],
        "sofr_shock_unhedged": [asdict(r) for r in shocks_unhedged],
        "dcf_and_waterfall": dcf_out,
    }

    out_dir = ROOT / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_289_bonner_pl.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )

    md_lines = [
        "# NYC Benchmark Underwriting Output — 289 Bonner Place, Bronx, NY 10456",
        "",
        "## 1. Verified NYC MapPLUTO & ACRIS Parcel Record",
        f"- **BBL:** `{asset.bbl}` | **Class:** `{asset.bldg_class}` ({asset.units_total} Residential Units, {asset.gross_sqft:,} GSF, Built {asset.year_built})",
        f"- **Zoning:** `{asset.zoning}` | **Built FAR:** `{asset.built_far}` vs. **Max Resid FAR:** `{asset.max_resid_far}` (`{asset.buildable_air_rights_sqft:,.1f}` buildable air-rights SF)",
        f"- **Recorded Deed (ACRIS CRFN `{asset.deed_crfn}`):** `${asset.deed_price:,.2f}` (`${asset.price_per_unit:,.2f}`/unit | `${asset.price_per_gsf:,.2f}`/GSF)",
        f"- **Recorded Mortgage (ACRIS CRFN `{asset.mortgage_crfn}`):** `${asset.mortgage_amount:,.2f}`",
        "",
        "## 2. Debt Sizing & Cap-Rate Spread",
        f"- **Year-1 NOI:** `${noi_yr1:,.2f}` | **Going-In Cap Rate:** `{spread['cap_rate']*100:.2f}%` | **Spread vs. 10Y UST (`4.35%`):** `+{spread['spread_bps']:.1f} bps`",
        f"- **Max Commercial Loan (`min(65% LTV, 1.25x DSCR, 9.0% DY)`):** `${sizing.max_proceeds:,.2f}` (**Binding Constraint:** `{sizing.binding_constraint}`)",
        f"- **Implied LTV:** `{sizing.implied_ltv*100:.2f}%` | **Amortizing DSCR:** `{sizing.implied_dscr_amort:.2f}x` | **Debt Yield:** `{sizing.implied_debt_yield*100:.2f}%`",
        "",
        "## 3. SOFR Rate-Shock Matrix (Unhedged vs. 5.50% SOFR Rate Cap)",
        "| SOFR Shock | Unhedged Rate | Unhedged Amort DSCR | Capped Rate (5.50% Strike) | Capped Amort DSCR | Covenant Breach (<1.15x, Unhedged) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for u, c in zip(shocks_unhedged, shocks_capped):
        sign = "+" if u.shock_bps >= 0 else ""
        md_lines.append(
            f"| `{sign}{u.shock_bps} bps` | `{u.all_in_rate*100:.2f}%` | `{u.amort_dscr:.3f}x` | `{c.all_in_rate*100:.2f}%` | `{c.amort_dscr:.3f}x` | `{'BREACH' if u.breaches_covenant else 'PASS'}` |"
        )

    md_lines.extend([
        "",
        "## 4. 5-Year DCF & 2-Tier LP/GP IRR Promote Waterfall (`90/10` Co-Invest, `8.0%` Pref -> `70/30` Promote)",
        f"- **Total Acquisition Cost (incl. 3% closing):** `${dcf_out['total_acquisition_cost']:,.2f}` | **Total Equity:** `${dcf_out['total_equity']:,.2f}`",
        f"- **Unlevered IRR:** `{dcf_out['unlevered_irr']*100:.2f}%` | **Levered Deal IRR:** `{dcf_out['levered_irr']*100:.2f}%` (`{dcf_out['levered_equity_multiple']:.2f}x` EMx)",
        f"- **LP Net IRR:** `{dcf_out['lp_irr']*100:.2f}%` (`{dcf_out['lp_equity_multiple']:.2f}x` EMx) | **GP Net IRR (with Promote):** `{dcf_out['gp_irr']*100:.2f}%` (`{dcf_out['gp_equity_multiple']:.2f}x` EMx)",
        "",
    ])
    (out_dir / "benchmark_289_bonner_pl.md").write_text("\n".join(md_lines), encoding="utf-8")
    print("Generated outputs/benchmark_289_bonner_pl.json and .md")


if __name__ == "__main__":
    main()
