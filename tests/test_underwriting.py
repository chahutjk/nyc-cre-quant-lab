"""Unit tests for DSCR rate-shock simulator, ACRIS/MapPLUTO cap spreads, and 5-Yr DCF + LP/GP waterfall."""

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


def test_loan_sizing_and_sofr_cap() -> None:
    terms = LoanTerms(
        property_value=1_825_000.0,
        noi=127_750.0,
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
    sizing = size_max_loan(terms)
    assert sizing.ltv_capped_loan == 1_186_250.0
    assert sizing.max_proceeds <= sizing.ltv_capped_loan
    assert sizing.implied_dscr_amort >= 1.25 - 1e-3
    assert sizing.implied_debt_yield >= 0.090 - 1e-4

    capped_shocks = run_sofr_shock_matrix(terms, loan_principal=sizing.max_proceeds, shocks_bps=[0, 200, 300])
    # At +300 bps (7.30% unhedged SOFR), 5.50% SOFR cap ceilings all-in rate at 7.70%
    assert capped_shocks[-1].effective_sofr == 0.0550
    assert capped_shocks[-1].all_in_rate == 0.0770


def test_nyc_multifamily_comp_and_spread() -> None:
    comp = NYCMultifamilyComp(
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
        assessed_total=439200.0,
        deed_crfn="2018000126301",
        deed_date="2018-04-16",
        deed_price=1_825_000.0,
        mortgage_crfn="2018000126304",
        mortgage_amount=529_727.03,
    )
    assert comp.unused_resid_far == 0.70
    assert comp.buildable_air_rights_sqft == 1745.8
    spread = compute_cap_rate_spread(noi=127_750.0, price=1_825_000.0, treasury_10y=0.0435)
    assert spread["cap_rate"] == 0.07
    assert spread["spread_bps"] == 265.0


def test_dcf_and_promote_waterfall() -> None:
    dcf = DCFInputs(
        purchase_price=1_825_000.0,
        closing_costs_pct=0.03,
        year1_gross_potential_rent=221_400.0,
        vacancy_pct=0.05,
        year1_opex=82_580.0,
        annual_capex_reserve=4_500.0,
        rent_growth_rate=0.0325,
        opex_growth_rate=0.025,
        exit_cap_rate=0.0675,
        selling_costs_pct=0.03,
        loan_amount=1_186_250.0,
        interest_rate=0.065,
        io_years=2,
        amort_years=30,
        hold_years=5,
    )
    out = run_5yr_dcf_and_waterfall(dcf, WaterfallTerms())
    assert len(out["annual_schedule"]) == 5
    # Positive financial leverage when unlevered return > 6.5% debt cost
    assert out["levered_irr"] > out["unlevered_irr"]
    # GP promote lifts GP IRR above LP IRR when deal clears 8.0% pref hurdle
    assert out["levered_irr"] > 0.08
    assert out["gp_irr"] > out["lp_irr"]
