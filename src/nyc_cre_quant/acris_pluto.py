"""NYC Open Data (MapPLUTO + ACRIS) Ingestion & Cap-Rate Spread Analyzer.

Institutional definitions:
- BBL (Borough-Block-Lot): NYC's canonical 10-digit parcel identifier (1=MN, 2=BX, 3=BK, 4=QN, 5=SI).
- Floor Area Ratio (FAR): Total building gross floor area divided by lot area; unused FAR (Max FAR - Built FAR) represents air-rights / expansion potential.
- Cap-Rate Spread: Property capitalization rate (NOI / Price) minus the 10-Year U.S. Treasury yield, measuring the risk premium paid for illiquid real estate over risk-free debt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List
import requests

PLUTO_ENDPOINT = "https://data.cityofnewyork.us/resource/64uk-42ks.json"
ACRIS_LEGALS_ENDPOINT = "https://data.cityofnewyork.us/resource/8h5j-fqxa.json"
ACRIS_MASTER_ENDPOINT = "https://data.cityofnewyork.us/resource/bnx9-e6tj.json"

BOROUGH_NAME_TO_CODE = {"MN": "1", "BX": "2", "BK": "3", "QN": "4", "SI": "5"}


@dataclass(frozen=True)
class NYCMultifamilyComp:
    bbl: str
    address: str
    zipcode: str
    bldg_class: str
    units_res: int
    units_total: int
    gross_sqft: int
    lot_sqft: int
    zoning: str
    built_far: float
    max_resid_far: float
    year_built: int
    assessed_total: float
    deed_crfn: str
    deed_date: str
    deed_price: float
    mortgage_crfn: str
    mortgage_amount: float

    @property
    def price_per_unit(self) -> float:
        return round(self.deed_price / self.units_total, 2) if self.units_total > 0 else 0.0

    @property
    def price_per_gsf(self) -> float:
        return round(self.deed_price / self.gross_sqft, 2) if self.gross_sqft > 0 else 0.0

    @property
    def unused_resid_far(self) -> float:
        return round(max(0.0, self.max_resid_far - self.built_far), 2)

    @property
    def buildable_air_rights_sqft(self) -> float:
        return round(self.unused_resid_far * self.lot_sqft, 1)


def compute_cap_rate_spread(
    noi: float,
    price: float,
    treasury_10y: float,
) -> Dict[str, float]:
    """Compute property cap rate and basis-point spread over the 10-Year US Treasury."""
    if price <= 0:
        raise ValueError("price must be positive")
    cap_rate = noi / price
    spread = cap_rate - treasury_10y
    return {
        "cap_rate": round(cap_rate, 4),
        "treasury_10y": round(treasury_10y, 4),
        "spread_decimal": round(spread, 4),
        "spread_bps": round(spread * 10000.0, 1),
    }


def fetch_pluto_lot(borough: str, block: int | str, lot: int | str, timeout: int = 15) -> Dict[str, Any]:
    """Fetch canonical parcel zoning, FAR, unit count, and assessment from NYC MapPLUTO."""
    resp = requests.get(
        PLUTO_ENDPOINT,
        params={"borough": borough.upper(), "block": str(int(block)), "lot": str(int(lot))},
        headers={"User-Agent": "nyc-cre-quant-lab/0.1"},
        timeout=timeout,
    )
    resp.raise_for_status()
    rows = resp.json()
    if not rows:
        raise LookupError(f"No MapPLUTO lot found for {borough} Block {block} Lot {lot}")
    return rows[0]


def fetch_acris_history(borough_code: str | int, block: int | str, lot: int | str, timeout: int = 15) -> List[Dict[str, Any]]:
    """Fetch recorded ACRIS Deeds and Mortgages for a NYC Borough-Block-Lot."""
    leg_resp = requests.get(
        ACRIS_LEGALS_ENDPOINT,
        params={"borough": str(borough_code), "block": str(int(block)), "lot": str(int(lot)), "$limit": 40},
        headers={"User-Agent": "nyc-cre-quant-lab/0.1"},
        timeout=timeout,
    )
    leg_resp.raise_for_status()
    legals = leg_resp.json()
    doc_ids = [row["document_id"] for row in legals if "document_id" in row][:30]
    if not doc_ids:
        return []

    in_clause = "','".join(doc_ids)
    master_resp = requests.get(
        ACRIS_MASTER_ENDPOINT,
        params={
            "$where": f"document_id IN ('{in_clause}') AND doc_type IN ('DEED','MTGE','AGMT')",
            "$order": "recorded_datetime DESC",
        },
        headers={"User-Agent": "nyc-cre-quant-lab/0.1"},
        timeout=timeout,
    )
    master_resp.raise_for_status()
    return master_resp.json()
