"""Which chargebacks count as OTIF fines, read on the platform's present reasons (no database)."""

import importlib.util
import pathlib
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).parent.parent / "scripts"


class FakeConn:
    """Answers query_chargebacks as the platform would, from rows held here."""

    def __init__(self, reasons):
        self.reasons = reasons

    def cursor(self):
        return self

    def execute(self, sql, params):
        assert "reason = ANY(%s)" in sql
        self.found = [{"reason": r} for r in self.reasons if r in params[0]]

    def fetchall(self):
        return self.found


@pytest.fixture
def query(monkeypatch):
    pytest.importorskip("psycopg2")
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost:1/none")
    monkeypatch.syspath_prepend(str(SCRIPTS))
    monkeypatch.delitem(sys.modules, "otif_config", raising=False)
    spec = importlib.util.spec_from_file_location("otif_query", SCRIPTS / "00_query_cinderhaven.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_late_and_short_fines_count_and_notices_and_labels_do_not(query):
    rows = query.query_chargebacks(FakeConn(["late_delivery", "late_fee", "short_case_fine", "asn_fine", "label_fine"]))
    assert [r["reason"] for r in rows] == ["late_delivery", "late_fee", "short_case_fine"]


def test_a_renamed_reason_stops_the_extract_instead_of_reading_zero(query):
    with pytest.raises(SystemExit, match="short_case_fine"):
        query.query_chargebacks(FakeConn(["late_delivery", "late_fee", "short_ship"]))
