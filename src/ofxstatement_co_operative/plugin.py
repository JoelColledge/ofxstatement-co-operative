import csv
import os
import re
from decimal import Decimal
from typing import Iterable, List, Optional

from ofxstatement.parser import StatementParser
from ofxstatement.plugin import Plugin
from ofxstatement.statement import (
    Statement,
    StatementLine,
    generate_unique_transaction_id,
)


# Co-operative Bank "Type" column -> OFX trntype
TRNTYPE_MAP = {
    "DD": "DIRECTDEBIT",
    "TRANSFER": "XFER",
    "PURCHASE": "POS",
    "STO": "REPEATPMT",
    "BP": "PAYMENT",
    "CHQ": "CHECK",
    "ATM": "ATM",
    "FEE": "FEE",
    "INT": "INT",
    "CREDIT": "CREDIT",
    "DEBIT": "DEBIT",
}

# Filename pattern: <sortcode>_<account>_<YYYY-MM-DD>.csv
FILENAME_RE = re.compile(r"^(\d{6})_(\d+)_\d{4}-\d{2}-\d{2}\.csv$")


class CoOperativePlugin(Plugin):
    """Co-operative Bank (UK) CSV plugin"""

    def get_parser(self, filename: str) -> "CoOperativeParser":
        bank_id = self.settings.get("bank_id") if self.settings else None
        account_id = self.settings.get("account_id") if self.settings else None
        currency = self.settings.get("currency") if self.settings else None

        sort_code, account_from_name = _parse_filename(os.path.basename(filename))
        parser = CoOperativeParser(filename)
        parser.statement.bank_id = bank_id or sort_code
        parser.statement.account_id = account_id or account_from_name
        parser.statement.currency = currency or "GBP"
        parser.statement.account_type = "CHECKING"
        return parser


def _parse_filename(name: str):
    m = FILENAME_RE.match(name)
    if not m:
        return None, None
    return m.group(1), m.group(2)


class CoOperativeParser(StatementParser[List[str]]):
    date_format = "%Y-%m-%d"

    def __init__(self, filename: str) -> None:
        super().__init__()
        self.filename = filename
        self._unique_ids: set = set()

    def parse(self) -> Statement:
        with open(self.filename, "r", encoding="utf-8-sig", newline="") as f:
            self._rows = list(csv.reader(f))
        stmt = super().parse()
        _set_balances(stmt, self._rows[1:] if self._rows else [])
        return stmt

    def split_records(self) -> Iterable[List[str]]:
        # Skip header row.
        return self._rows[1:]

    def parse_record(self, row: List[str]) -> Optional[StatementLine]:
        if not row or not any(cell.strip() for cell in row):
            return None
        if len(row) < 6:
            return None

        date_s, desc, type_s, money_in, money_out, _balance = (c.strip() for c in row[:6])

        amount = _amount(money_in, money_out)
        if amount is None:
            return None

        line = StatementLine(
            date=self.parse_datetime(date_s),
            memo=desc,
            amount=amount,
        )
        line.trntype = TRNTYPE_MAP.get(
            type_s.upper(), "CREDIT" if amount > 0 else "DEBIT"
        )
        line.id = generate_unique_transaction_id(line, self._unique_ids)
        return line


def _amount(money_in: str, money_out: str) -> Optional[Decimal]:
    if money_in:
        return Decimal(money_in.replace(",", ""))
    if money_out:
        return -Decimal(money_out.replace(",", ""))
    return None


def _set_balances(stmt: Statement, data_rows: List[List[str]]) -> None:
    """Derive start/end balance and dates from the data rows.

    The "Balance" column is the balance *after* the transaction. The oldest
    row's pre-transaction balance is the statement start balance; the newest
    row's balance is the end balance.
    """
    parsed = []
    for row in data_rows:
        if len(row) < 6:
            continue
        date_s, _desc, _type, money_in, money_out, balance_s = (c.strip() for c in row[:6])
        if not balance_s or not date_s:
            continue
        try:
            balance = Decimal(balance_s.replace(",", ""))
            amount = _amount(money_in, money_out)
            from datetime import datetime
            date = datetime.strptime(date_s, "%Y-%m-%d")
        except (ValueError, ArithmeticError):
            continue
        if amount is None:
            continue
        parsed.append((date, amount, balance))

    if not parsed:
        return

    parsed.reverse()
    parsed.sort(key=lambda x: x[0])
    oldest_date, oldest_amount, oldest_balance = parsed[0]
    newest_date, _, newest_balance = parsed[-1]

    stmt.start_date = oldest_date
    stmt.end_date = newest_date
    stmt.start_balance = oldest_balance - oldest_amount
    stmt.end_balance = newest_balance
