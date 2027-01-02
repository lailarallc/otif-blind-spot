"""Shared constants for the OTIF Blind Spot data pipeline.

All OTIF scores and fill rates are computed from platform causal
fulfillment data. No target-locking or normalization.
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

# Load .env before resolving DB connection
def _bootstrap_env():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    here = Path(__file__).resolve().parent
    for candidate in [here.parent / ".env", here.parent.parent / ".env"]:
        if candidate.exists():
            load_dotenv(candidate)
            return

_bootstrap_env()

# Data window
WINDOW_START = date(2023, 1, 1)
WINDOW_END = date(2025, 12, 31)

# Retailer MABD offset = max(transit_range) + otif_window_days
# Source: cinderhaven-data-platform, the mabd list in
# cinderhaven/tests/assert_operational_chargebacks_have_triggering_event.sql.
# These are retailer compliance policies, not synthesis parameters.
RETAILER_MABD_DAYS = {
    "RET-WALMART": 3,     # max_transit=3 + otif_window=0
    "RET-KROGER": 5,      # 3 + 2
    "RET-COSTCO": 7,      # 5 + 2
    "RET-WHOLEFOODS": 4,  # 3 + 1
    "RET-SPROUTS": 5,     # 4 + 1
    "RET-REGIONAL": 4,    # 2 + 2
}

RETAILER_NAMES = {
    "RET-WALMART": "Walmart",
    "RET-KROGER": "Kroger",
    "RET-COSTCO": "Costco",
    "RET-WHOLEFOODS": "Whole Foods",
    "RET-SPROUTS": "Sprouts",
    "RET-REGIONAL": "Regional Group",
}

RETAILER_NAME_TO_ID = {v: k for k, v in RETAILER_NAMES.items()}

# Velocity damage: MODELED soft cost per unit of retailer shortfall.
# Estimates shelf-velocity damage from empty shelves (lost sales velocity
# when product isn't available). NOT a platform-computed value.
VELOCITY_DAMAGE_PER_UNIT = 3.50

# The chargeback reasons that are fines for a late or a short load. Since
# 2026-12-23 the platform books a short load as short_case_fine and Regional's
# late fee as late_fee; short_ship and receiving_discrepancy are no longer
# chargebacks. asn_fine is for a missing notice and label_fine for a label:
# neither is on time or in full, so neither counts here.
OTIF_FINES = ("late_delivery", "late_fee", "short_case_fine")

# Overlap note: chargebacks with reason='short_case_fine' are counted here as
# OTIF fines AND in the short-ship-cost project as short-ship chargebacks.
# Canonical scoping must ensure these are not double-counted across projects.

# Paths
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)
CACHE_DIR = os.path.join(SCRIPTS_DIR, "cache")
DATA_OUT_DIR = os.path.join(PROJECT_ROOT, "frontend", "src", "data")

# DB connection — set DATABASE_URL in .env (see .env.example).
# We require the full URL rather than assembling one from POSTGRES_PASSWORD:
# interpolating the password into a connection string inline would reintroduce
# the credential pattern the gitleaks rule forbids, and would duplicate
# connection config that .env already owns.
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise EnvironmentError(
        "Set DATABASE_URL in .env before running the pipeline (see .env.example)."
    )
