from datetime import date, datetime, timezone

from quiz_deadlines import is_deadline_zero_submission, quiz_deadline_passed


def test_deadline_is_valid_through_its_calendar_date():
    due_date = date(2026, 12, 5)

    assert not quiz_deadline_passed(due_date, date(2026, 12, 5))
    assert quiz_deadline_passed(due_date, date(2026, 12, 6))


def test_deadline_accepts_database_dates_and_timestamps():
    assert quiz_deadline_passed("2026-12-05", date(2026, 12, 6))
    assert quiz_deadline_passed(
        datetime(2026, 12, 5, 23, 0, tzinfo=timezone.utc),
        date(2026, 12, 6),
    )


def test_identifies_automatic_deadline_zero_submission():
    assert is_deadline_zero_submission({
        "answers_json": {"deadline_zero": True},
    })
    assert not is_deadline_zero_submission({
        "answers_json": [{"question": "Q1"}],
    })
