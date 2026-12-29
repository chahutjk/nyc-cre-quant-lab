"""5-Year Commercial Acquisition DCF & 2-Tier LP/GP IRR Promote Waterfall Engine.

Institutional definitions:
- Unlevered Free Cash Flow (PBTCF): Annual NOI minus recurring capital expenditures (CapEx) plus net sale reversion at exit.
- Levered Cash Flow (EBTCF): PBTCF plus initial debt proceeds minus annual mortgage debt service and exit loan payoff.
- Preferred Return (Pref) & Promote Hurdle: An LP/GP partnership split where LPs first receive pari-passu return of capital + an annual compounded preferred return (e.g., 8% IRR), above which the GP earns a disproportionate share ("promote") of excess profits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .dscr_simulator import annual_mortgage_constant, remaining_balance


@dataclass(frozen=True)
class DCFInputs:
    purchase_price: float
    closing_costs_pct: float  # e.g., 0.03 (3%)
    year1_gross_potential_rent: float
    vacancy_pct: float  # e.g., 0.05
    year1_opex: float
    annual_capex_reserve: float
    rent_growth_rate: float  # e.g., 0.03
    opex_growth_rate: float  # e.g., 0.025
    exit_cap_rate: float  # e.g., 0.0625
    selling_costs_pct: float  # e.g., 0.03
    loan_amount: float
    interest_rate: float
    io_years: int = 2
    amort_years: int = 30
    hold_years: int = 5


@dataclass(frozen=True)
class WaterfallTerms:
    lp_equity_share: float = 0.90  # 90% LP / 10% GP co-invest
    pref_irr_hurdle: float = 0.08  # Tier 1: Pari-passu up to 8.0% IRR
    tier2_lp_split: float = 0.70   # Tier 2 (above 8% IRR): 70% LP / 30% GP (20% GP promote)


def compute_irr(cash_flows: List[float], tol: float = 1e-7, max_iter: int = 200) -> float:
    """Compute annual Internal Rate of Return (IRR) via bisection + Newton guard."""
    low, high = -0.95, 5.0

    def npv(rate: float) -> float:
        return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))

    f_low, f_high = npv(low), npv(high)
    if f_low * f_high > 0:
        raise ValueError("IRR root not bracketed in [-95%, +500%]")

    for _ in range(max_iter):
        mid = 0.5 * (low + high)
        f_mid = npv(mid)
        if abs(f_mid) < tol:
            return mid
        if f_low * f_mid <= 0:
            high, f_high = mid, f_mid
        else:
            low, f_low = mid, f_mid
    return 0.5 * (low + high)


def run_5yr_dcf_and_waterfall(
    dcf: DCFInputs,
    wf: WaterfallTerms = WaterfallTerms(),
) -> Dict[str, object]:
    """Execute 5-year unlevered/levered DCF and 2-tier LP/GP IRR promote waterfall."""
    n = dcf.hold_years
    total_cost = dcf.purchase_price * (1.0 + dcf.closing_costs_pct)
    total_equity = total_cost - dcf.loan_amount
    if total_equity <= 0:
        raise ValueError("Total required equity must be positive")

    # Project years 1..n+1 so year n exit values off year n+1 forward NOI
    nois: List[float] = []
    for yr in range(1, n + 2):
        gpr = dcf.year1_gross_potential_rent * ((1.0 + dcf.rent_growth_rate) ** (yr - 1))
        egi = gpr * (1.0 - dcf.vacancy_pct)
        opex = dcf.year1_opex * ((1.0 + dcf.opex_growth_rate) ** (yr - 1))
        nois.append(egi - opex)

    forward_exit_noi = nois[n]
    gross_exit_price = forward_exit_noi / dcf.exit_cap_rate
    net_exit_proceeds_unlev = gross_exit_price * (1.0 - dcf.selling_costs_pct)

    k = annual_mortgage_constant(dcf.interest_rate, dcf.amort_years)
    amort_months_at_exit = max(0, (n - dcf.io_years) * 12)
    exit_loan_payoff = remaining_balance(
        dcf.loan_amount, dcf.interest_rate, dcf.amort_years, amort_months_at_exit
    )

    unlevered_cfs: List[float] = [-total_cost]
    levered_cfs: List[float] = [-total_equity]
    annual_schedule: List[Dict[str, float]] = []

    for yr in range(1, n + 1):
        noi = nois[yr - 1]
        pbtcf_oper = noi - dcf.annual_capex_reserve
        debt_service = (
            dcf.loan_amount * dcf.interest_rate
            if yr <= dcf.io_years
            else dcf.loan_amount * k
        )
        ebtcf_oper = pbtcf_oper - debt_service

        unlev_reversion = net_exit_proceeds_unlev if yr == n else 0.0
        lev_reversion = (net_exit_proceeds_unlev - exit_loan_payoff) if yr == n else 0.0

        unlevered_cfs.append(pbtcf_oper + unlev_reversion)
        levered_cfs.append(ebtcf_oper + lev_reversion)

        annual_schedule.append(
            {
                "year": yr,
                "noi": round(noi, 2),
                "capex": round(dcf.annual_capex_reserve, 2),
                "debt_service": round(debt_service, 2),
                "unlevered_cf": round(pbtcf_oper + unlev_reversion, 2),
                "levered_cf": round(ebtcf_oper + lev_reversion, 2),
            }
        )

    # 2-Tier Compounded Capital Account LP/GP Waterfall
    gp_share = round(1.0 - wf.lp_equity_share, 6)
    lp_contrib = total_equity * wf.lp_equity_share
    gp_contrib = total_equity * gp_share

    lp_cfs: List[float] = [-lp_contrib]
    gp_cfs: List[float] = [-gp_contrib]

    # Track total partnership unreturned capital + 8% pref balance (pari-passu Tier 1)
    tier1_balance = total_equity
    tier2_gp_split = round(1.0 - wf.tier2_lp_split, 6)

    for yr in range(1, n + 1):
        dist = levered_cfs[yr]
        if dist <= 0:
            # Capital call funded pari-passu
            tier1_balance = tier1_balance * (1.0 + wf.pref_irr_hurdle) + abs(dist)
            lp_cfs.append(dist * wf.lp_equity_share)
            gp_cfs.append(dist * gp_share)
            continue

        required_for_tier1 = tier1_balance * (1.0 + wf.pref_irr_hurdle)
        tier1_dist = min(dist, required_for_tier1)
        tier1_balance = max(0.0, required_for_tier1 - tier1_dist)
        tier2_excess = max(0.0, dist - tier1_dist)

        lp_yr = tier1_dist * wf.lp_equity_share + tier2_excess * wf.tier2_lp_split
        gp_yr = tier1_dist * gp_share + tier2_excess * tier2_gp_split

        lp_cfs.append(lp_yr)
        gp_cfs.append(gp_yr)

    unlev_irr = compute_irr(unlevered_cfs)
    lev_irr = compute_irr(levered_cfs)
    lp_irr = compute_irr(lp_cfs)
    gp_irr = compute_irr(gp_cfs)

    equity_multiple = sum(cf for cf in levered_cfs[1:] if cf > 0) / total_equity
    lp_multiple = sum(cf for cf in lp_cfs[1:] if cf > 0) / lp_contrib
    gp_multiple = sum(cf for cf in gp_cfs[1:] if cf > 0) / gp_contrib

    return {
        "total_acquisition_cost": round(total_cost, 2),
        "total_equity": round(total_equity, 2),
        "going_in_cap_rate": round(nois[0] / dcf.purchase_price, 4),
        "gross_exit_price": round(gross_exit_price, 2),
        "exit_loan_payoff": round(exit_loan_payoff, 2),
        "unlevered_irr": round(unlev_irr, 4),
        "levered_irr": round(lev_irr, 4),
        "levered_equity_multiple": round(equity_multiple, 3),
        "lp_irr": round(lp_irr, 4),
        "lp_equity_multiple": round(lp_multiple, 3),
        "gp_irr": round(gp_irr, 4),
        "gp_equity_multiple": round(gp_multiple, 3),
        "annual_schedule": annual_schedule,
    }
