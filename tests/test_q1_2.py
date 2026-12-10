from datetime import datetime

from loanbook.loans import late_fee


# returned on time;
def test_returned_on_time():
    assert late_fee(datetime(2026, 12, 10), datetime(2026, 10, 11)) == 0, "Should be 0"

# 1 weekday late;
def test_weekday_late():
    assert late_fee(datetime(2026, 12, 10), datetime(2026, 12, 11)) == 50, "Should be 50 cents"

# due on Friday 4 Dec 2026 and returned on Monday 7 Dec 2026 (50 cents);
def test_weekend_late():
    assert late_fee(datetime(2026, 12, 4), datetime(2026, 12, 7)) == 50, "Should be 50 cents"

# a fee that reaches the 1000-cent limit.
def test_limit():
    assert late_fee(datetime(2026, 12, 4), datetime(2028, 12, 7)) == 1000, "Should be 1000 cents"

# if __name__ == "__main__":
#     test_returned_on_time()
#     test_weekday_late()
#     test_weekend_late()
#     test_limit()
#     print("Everything passed")