from datetime import date

import pytest

from loanbook.items import get_item, list_items
from loanbook.loans import LoanConflict, LoanError, LoanStore, parse_date


def test_items_sorted_and_by_lab():
    assert [i["id"] for i in list_items()][:2] == ["CAM-01", "CAM-02"]
    assert [i["id"] for i in list_items("COM3")] == ["LAP-01", "LAP-02"]
    assert get_item("VR-01")["lab"] == "UTWN"
    assert get_item("NOPE") is None


def test_borrow_sets_due_date():
    loan = LoanStore().borrow("CAM-01", "alice", date(2026, 12, 1), 7)
    assert loan.loan_id == "L-1001"
    assert loan.due == date(2026, 12, 8)


@pytest.mark.parametrize("days", [0, 15, 2.5, "3", True])
def test_borrow_rejects_bad_days(days):
    with pytest.raises(LoanError):
        LoanStore().borrow("CAM-01", "alice", date(2026, 12, 1), days)


def test_item_on_loan_cannot_be_borrowed_again():
    store = LoanStore()
    store.borrow("CAM-01", "alice", date(2026, 12, 1), 7)
    with pytest.raises(LoanConflict):
        store.borrow("CAM-01", "bala", date(2026, 12, 2), 3)


def test_return_on_time_has_no_fee():
    store = LoanStore()
    loan = store.borrow("LAP-01", "chen", date(2026, 12, 1), 7)
    returned = store.return_item(loan.loan_id, date(2026, 12, 8))
    assert returned.fee_cents == 0
    store.borrow("LAP-01", "dinesh", date(2026, 12, 9), 2)


def test_return_rules():
    store = LoanStore()
    loan = store.borrow("LAP-01", "chen", date(2026, 12, 1), 7)
    with pytest.raises(LoanError):
        store.return_item(loan.loan_id, date(2026, 11, 30))
    store.return_item(loan.loan_id, date(2026, 12, 2))
    with pytest.raises(LoanError):
        store.return_item(loan.loan_id, date(2026, 12, 3))
    with pytest.raises(KeyError):
        store.return_item("L-9999", date(2026, 12, 3))


def test_parse_date():
    assert parse_date("2026-12-01", "start") == date(2026, 12, 1)
    for bad in ["2026-13-01", "", None, 20261201]:
        with pytest.raises(LoanError):
            parse_date(bad, "start")
