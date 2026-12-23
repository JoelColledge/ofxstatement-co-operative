import os
from decimal import Decimal

from ofxstatement.ui import UI

from ofxstatement_co_operative.plugin import CoOperativePlugin


HERE = os.path.dirname(__file__)
SAMPLE = os.path.join(HERE, "sample-statement.csv")


def test_parse_sample() -> None:
    plugin = CoOperativePlugin(UI(), {})
    parser = plugin.get_parser(SAMPLE)
    stmt = parser.parse()

    assert stmt.currency == "GBP"
    assert stmt.account_type == "CHECKING"
    assert len(stmt.lines) == 5

    # Lines come out in the file order.
    first, second, third, fourth, fifth = stmt.lines

    assert first.date.strftime("%Y-%m-%d") == "2026-05-08"
    assert first.amount == Decimal("-10.00")
    assert first.trntype == "XFER"
    assert "TFR 1234" in first.memo

    assert second.date.strftime("%Y-%m-%d") == "2026-05-08"
    assert second.amount == Decimal("-15.00")
    assert second.trntype == "DIRECTDEBIT"
    assert "UNICEF" in second.memo

    assert third.trntype == "XFER"
    assert third.amount == Decimal("-12.00")

    assert fourth.trntype == "POS"
    assert fourth.amount == Decimal("-10.32")

    assert fifth.trntype == "CREDIT"
    assert fifth.amount == Decimal("2000.00")

    assert stmt.end_balance == Decimal("1761.94")
    # Oldest row has balance 1809.26 after +2000.00, so start = -190.74.
    assert stmt.start_balance == Decimal("-190.74")
    assert stmt.start_date.strftime("%Y-%m-%d") == "2025-12-01"
    assert stmt.end_date.strftime("%Y-%m-%d") == "2026-05-08"

    # All transactions get a unique non-empty id.
    ids = [line.id for line in stmt.lines]
    assert all(ids)
    assert len(set(ids)) == len(ids)


def test_account_from_filename(tmp_path) -> None:
    src = open(SAMPLE).read()
    target = tmp_path / "089273_88358295_2026-05-15.csv"
    target.write_text(src)

    plugin = CoOperativePlugin(UI(), {})
    parser = plugin.get_parser(str(target))
    stmt = parser.parse()

    assert stmt.bank_id == "089273"
    assert stmt.account_id == "88358295"


def test_settings_override() -> None:
    plugin = CoOperativePlugin(UI(), {"bank_id": "X", "account_id": "Y", "currency": "EUR"})
    parser = plugin.get_parser(SAMPLE)
    stmt = parser.parse()
    assert stmt.bank_id == "X"
    assert stmt.account_id == "Y"
    assert stmt.currency == "EUR"
