"""Commercial Mortgage Sizing & SOFR DSCR Rate-Shock Simulator.

Institutional definitions:
- Net Operating Income (NOI): Annual effective gross property income minus recurring operating expenses, before debt service and CapEx.
- Debt Service Coverage Ratio (DSCR): Annual NOI divided by annual debt service (NOI / ADS); measures cash-flow cushion above mortgage payments.
- Debt Yield (DY): Annual NOI divided by total loan principal (NOI / Loan); rate-agnostic lender downside metric.
- Loan Constant (k): Annual debt service divided by initial loan principal (ADS / Loan).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import List


@dataclass(frozen=True)
class LoanTerms:
    property_value: float
    noi: float
    base_sofr: float  # e.g., 0.0430 for 4.30%
    credit_spread: float  # e.g., 0.0220 for +220 bps
    amort_years: int = 30
    io_years: int = 2
    term_years: int = 5
    max_ltv: float = 0.65
    min_dscr: float = 1.25
    min_debt_yield: float = 0.090
    rate_cap_strike: float | None = None  # Optional SOFR cap strike


@dataclass(frozen=True)
class LoanSizingBreakdown:
    ltv_capped_loan: float
    dscr_capped_loan: float
    debt_yield_capped_loan: float
    max_proceeds: float
    binding_constraint: str
    implied_ltv: float
    implied_dscr_amort: float
    implied_debt_yield: float
    annual_loan_constant: float


@dataclass(frozen=True)
class DSCRShockResult:
    shock_bps: int
    unhedged_sofr: float
    effective_sofr: float
    all_in_rate: float
    io_annual_debt_service: float
    amort_annual_debt_service: float
    io_dscr: float
    amort_dscr: float
    balloon_balance_at_maturity: float
    breaches_covenant: bool


def annual_mortgage_constant(annual_rate: float, amort_years: int) -> float:
    """Compute monthly-compounded annual mortgage constant (ADS / Loan)."""
    if amort_years <= 0:
        raise ValueError("amort_years must be positive")
    if annual_rate <= 0:
        return 1.0 / amort_years
    r_m = annual_rate / 12.0
    n_m = amort_years * 12
    monthly_const = (r_m * (1.0 + r_m) ** n_m) / (((1.0 + r_m) ** n_m) - 1.0)
    return monthly_const * 12.0


def remaining_balance(
    principal: float,
    annual_rate: float,
    amort_years: int,
    amort_months_elapsed: int,
) -> float:
    """Compute remaining loan balance after amort_months_elapsed of principal amortization."""
    if amort_months_elapsed <= 0:
        return principal
    n_m = amort_years * 12
    if amort_months_elapsed >= n_m:
        return 0.0
    if annual_rate <= 0:
        return principal * (1.0 - amort_months_elapsed / n_m)
    r_m = annual_rate / 12.0
    factor = ((1.0 + r_m) ** n_m - (1.0 + r_m) ** amort_months_elapsed) / (
        (1.0 + r_m) ** n_m - 1.0
    )
    return principal * factor


def size_max_loan(terms: LoanTerms) -> LoanSizingBreakdown:
    """Size commercial mortgage proceeds as min(LTV cap, DSCR cap, Debt Yield floor)."""
    eff_sofr = (
        min(terms.base_sofr, terms.rate_cap_strike)
        if terms.rate_cap_strike is not None
        else terms.base_sofr
    )
    all_in_rate = eff_sofr + terms.credit_spread
    k = annual_mortgage_constant(all_in_rate, terms.amort_years)

    ltv_loan = terms.property_value * terms.max_ltv
    max_ads = terms.noi / terms.min_dscr
    dscr_loan = max_ads / k
    dy_loan = terms.noi / terms.min_debt_yield

    candidates = {
        "LTV": ltv_loan,
        "DSCR": dscr_loan,
        "DEBT_YIELD": dy_loan,
    }
    binding = min(candidates, key=candidates.get)
    proceeds = candidates[binding]

    ads_amort = proceeds * k
    return LoanSizingBreakdown(
        ltv_capped_loan=round(ltv_loan, 2),
        dscr_capped_loan=round(dscr_loan, 2),
        debt_yield_capped_loan=round(dy_loan, 2),
        max_proceeds=round(proceeds, 2),
        binding_constraint=binding,
        implied_ltv=round(proceeds / terms.property_value, 4),
        implied_dscr_amort=round(terms.noi / ads_amort, 4) if ads_amort > 0 else math.inf,
        implied_debt_yield=round(terms.noi / proceeds, 4) if proceeds > 0 else math.inf,
        annual_loan_constant=round(k, 6),
    )


def run_sofr_shock_matrix(
    terms: LoanTerms,
    loan_principal: float | None = None,
    shocks_bps: List[int] | None = None,
    covenant_dscr: float = 1.15,
) -> List[DSCRShockResult]:
    """Stress-test floating-rate commercial debt across SOFR basis-point shocks."""
    if shocks_bps is None:
        shocks_bps = [-100, -50, 0, 50, 100, 150, 200, 300]

    principal = loan_principal if loan_principal is not None else size_max_loan(terms).max_proceeds
    amort_months = max(0, (terms.term_years - terms.io_years) * 12)

    results: List[DSCRShockResult] = []
    for bps in shocks_bps:
        unhedged = max(0.0, terms.base_sofr + (bps / 10000.0))
        eff_sofr = (
            min(unhedged, terms.rate_cap_strike)
            if terms.rate_cap_strike is not None
            else unhedged
        )
        rate = eff_sofr + terms.credit_spread
        io_ads = principal * rate
        k = annual_mortgage_constant(rate, terms.amort_years)
        amort_ads = principal * k

        io_dscr = terms.noi / io_ads if io_ads > 0 else math.inf
        amort_dscr = terms.noi / amort_ads if amort_ads > 0 else math.inf
        balloon = remaining_balance(principal, rate, terms.amort_years, amort_months)

        results.append(
            DSCRShockResult(
                shock_bps=bps,
                unhedged_sofr=round(unhedged, 4),
                effective_sofr=round(eff_sofr, 4),
                all_in_rate=round(rate, 4),
                io_annual_debt_service=round(io_ads, 2),
                amort_annual_debt_service=round(amort_ads, 2),
                io_dscr=round(io_dscr, 3),
                amort_dscr=round(amort_dscr, 3),
                balloon_balance_at_maturity=round(balloon, 2),
                breaches_covenant=amort_dscr < covenant_dscr,
            )
        )
    return results
