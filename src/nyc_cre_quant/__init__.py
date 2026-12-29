"""NYC Commercial Real Estate Quant Lab.

Modules:
- dscr_simulator: Commercial mortgage sizing (min of LTV, DSCR, Debt Yield) & SOFR rate-shock matrix.
- acris_pluto: Live NYC Open Data (MapPLUTO + ACRIS Deeds/Mortgages) ingestion & cap-rate spread analysis.
- dcf_waterfall: 5-Year commercial acquisition DCF + 2-tier LP/GP IRR promote waterfall.
"""

from .dscr_simulator import LoanTerms, DSCRShockResult, size_max_loan, run_sofr_shock_matrix
from .acris_pluto import NYCMultifamilyComp, fetch_pluto_lot, fetch_acris_history, compute_cap_rate_spread
from .dcf_waterfall import DCFInputs, WaterfallTerms, run_5yr_dcf_and_waterfall

__all__ = [
    "LoanTerms",
    "DSCRShockResult",
    "size_max_loan",
    "run_sofr_shock_matrix",
    "NYCMultifamilyComp",
    "fetch_pluto_lot",
    "fetch_acris_history",
    "compute_cap_rate_spread",
    "DCFInputs",
    "WaterfallTerms",
    "run_5yr_dcf_and_waterfall",
]
