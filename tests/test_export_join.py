"""Join logic in scripts/02_export_json.py (no database, no cache file)."""

import importlib.util
import pathlib
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).parent.parent / "scripts"


@pytest.fixture
def export_module(monkeypatch):
    try:
        import dotenv
        monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **kw: None)  # keep .env out
    except ImportError:
        pass
    # otif_config refuses to import without DATABASE_URL; nothing here connects.
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost:5432/db")
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.delitem(sys.modules, "otif_config", raising=False)
    spec = importlib.util.spec_from_file_location("otif_export", SCRIPTS / "02_export_json.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _data(receipt_line_aggs):
    return {
        "shipments": [{
            "shipment_id": "SH-1", "order_id": "RO-1", "retailer_id": "RET-WALMART",
            "po_number": "PO-1", "requested_ship_date": "2025-03-03",
            "ship_date": "2025-03-03", "delivery_date": "2025-03-05",
            "is_on_time": True, "po_units": 100,
        }],
        "shipment_line_aggs": [{
            "shipment_id": "SH-1", "units_ordered": 100, "units_shipped": 100, "units_short": 0,
        }],
        "receipt_line_aggs": receipt_line_aggs,
    }


def test_receipt_of_zero_units_is_scored_as_nothing_received(export_module):
    rows = export_module._join_shipment_data(_data(
        [{"shipment_id": "SH-1", "units_received": 0, "units_discrepant": 100}]))
    row = export_module._compute_otif(rows)[0]
    assert row["units_received"] == 0
    assert row["retailer_in_full"] is False
    assert row["in_full_root_cause"] == "receiving_discrepancy"


def test_missing_receipt_falls_back_to_units_shipped(export_module):
    rows = export_module._join_shipment_data(_data([]))
    row = export_module._compute_otif(rows)[0]
    assert row["units_received"] == 100
    assert row["retailer_in_full"] is True
