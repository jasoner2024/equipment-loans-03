"""Loan rules: borrowing, returning and late fees."""

import itertools
import threading
from dataclasses import dataclass
from datetime import date, timedelta, datetime

MAX_DAYS = 14


class LoanError(ValueError):
    """The request breaks a loan rule (HTTP 400)."""


class LoanConflict(LoanError):
    """The item is already on loan (HTTP 409)."""


@dataclass
class Loan:
    loan_id: str
    item_id: str
    borrower: str
    start: date
    due: date
    returned: date | None = None
    fee_cents: int = 0

    def to_dict(self):
        return {
            "loan_id": self.loan_id,
            "item_id": self.item_id,
            "borrower": self.borrower,
            "start": self.start.isoformat(),
            "due": self.due.isoformat(),
            "returned": self.returned.isoformat() if self.returned else None,
            "fee_cents": self.fee_cents,
        }


def parse_date(value, field):
    """Parse a date such as 2026-12-01."""
    if not isinstance(value, str):
        raise LoanError(f"{field} must be a date such as 2026-12-01")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise LoanError(f"{field} must be a date such as 2026-12-01") from None


def late_fee(due, returned):
    """The late fee in cents for an item due on `due` and returned on `returned`."""
    # TODO (question 1.2): work out the late fee. Today nobody pays.
    # Calculate penalty by multiplying weekdays after due date to 50 cents; Stop at 1000 cents

    if returned <= due:
        return 0
    
    dates = (due + timedelta(index + 1)
             for index in range((returned - due).days))
    
    weekdays_overdue = sum(1 for day in dates if day.weekday() < 5)

    penalty = 50 * weekdays_overdue

    if penalty > 1000:
        return 1000

    return penalty


class LoanStore:
    """Keeps loans in memory. Safe to use from several threads."""

    def __init__(self):
        self._loans = {}
        self._lock = threading.Lock()
        self._ids = itertools.count(1001)

    def borrow(self, item_id, borrower, start, days):
        if not borrower or not borrower.strip():
            raise LoanError("borrower is required")
        if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= MAX_DAYS:
            raise LoanError(f"days must be a whole number from 1 to {MAX_DAYS}")
        with self._lock:
            for loan in self._loans.values():
                if loan.item_id == item_id and loan.returned is None:
                    raise LoanConflict("the item is already on loan")
            loan_id = f"L-{next(self._ids)}"
            loan = Loan(loan_id, item_id, borrower.strip(), start, start + timedelta(days=days))
            self._loans[loan_id] = loan
        return loan

    def return_item(self, loan_id, returned):
        with self._lock:
            loan = self._loans.get(loan_id)
            if loan is None:
                raise KeyError(loan_id)
            if loan.returned is not None:
                raise LoanError("the item was already returned")
            if returned < loan.start:
                raise LoanError("returned must not be before the start of the loan")
            loan.returned = returned
            loan.fee_cents = late_fee(loan.due, returned)
        return loan

    def find(self, borrower=None):
        """Loans in ID order, for one borrower or for all."""
        with self._lock:
            loans = sorted(self._loans.values(), key=lambda loan: loan.loan_id)
        return [loan for loan in loans if borrower is None or loan.borrower == borrower]
