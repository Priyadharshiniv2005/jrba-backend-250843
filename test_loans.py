from loans import (
    due_date,
    days_late,
    calculate_fine,
    can_borrow,
    is_overdue,
    member_summary
)


def test_due_date():
    assert due_date("2026-12-01") == "2026-12-15"


def test_days_late():
    assert days_late("2026-12-15", "2026-12-20") == 5


def test_returned_early():
    assert days_late("2026-12-15", "2026-12-10") == 0


def test_returned_on_time():
    assert days_late("2026-12-15", "2026-12-15") == 0


def test_normal_fine():
    assert calculate_fine("2026-12-10", "2026-12-15") == 10


def test_maximum_fine():
    assert calculate_fine("2026-09-01", "2026-11-01") == 100


def test_can_borrow():
    assert can_borrow(2) is True


def test_borrowing_limit():
    assert can_borrow(3) is False


def test_overdue():
    assert is_overdue("2026-12-10", None, "2026-12-16") is True


def test_not_overdue():
    assert is_overdue("2026-12-20", None, "2026-12-16") is False


def test_returned_book():
    assert is_overdue(
        "2026-12-10", "2026-12-12", "2026-12-16"
    ) is False


def test_member_summary():
    loans = [
        {
            "due_on": "2026-12-10",
            "returned_on": None,
            "fine": 10
        }
    ]

    assert member_summary(loans, "2026-12-16") == {
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 10
    }