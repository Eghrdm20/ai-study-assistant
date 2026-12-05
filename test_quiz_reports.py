from io import BytesIO

from openpyxl import load_workbook

from quiz_reports import (
    build_quiz_report_email,
    build_quiz_report_xlsx,
    is_class_quiz_complete,
    is_valid_email_address,
    send_gmail_quiz_report,
)


def test_class_quiz_is_complete_only_after_every_student_submits():
    students = [{"id": "s1"}, {"id": "s2"}]
    submissions = [{"student_id": "s1", "score": 4, "total": 5}]

    assert not is_class_quiz_complete(students, submissions)
    assert is_class_quiz_complete(
        students,
        submissions + [{"student_id": "s2", "score": 3, "total": 5}],
    )
    assert not is_class_quiz_complete([], submissions)


def test_xlsx_report_includes_all_names_and_scores():
    students = [{"id": "s1", "name": "أمينة"}, {"id": "s2", "name": "يوسف"}]
    submissions = [
        {"student_id": "s1", "score": 4, "total": 5, "created_at": "2026-12-05"}
    ]

    report = build_quiz_report_xlsx("اختبار الرياضيات", "الثالثة إعدادي", students, submissions)

    worksheet = load_workbook(BytesIO(report), data_only=True).active
    assert worksheet["A1"].value == "الاختبار"
    assert worksheet["B1"].value == "اختبار الرياضيات"
    assert worksheet["A5"].value == "أمينة"
    assert worksheet["C5"].value == 4
    assert worksheet["A6"].value == "يوسف"
    assert worksheet["B6"].value == "لم ينجز"


def test_xlsx_report_marks_deadline_zero_submission():
    students = [{"id": "s1", "name": "يوسف"}]
    submissions = [
        {
            "student_id": "s1",
            "score": 0,
            "total": 5,
            "answers_json": {"deadline_zero": True},
        }
    ]

    report = build_quiz_report_xlsx("اختبار", "القسم", students, submissions)

    worksheet = load_workbook(BytesIO(report), data_only=True).active
    assert worksheet["B5"].value == "انتهت المهلة - 0"
    assert worksheet["C5"].value == 0


def test_quiz_email_contains_xlsx_attachment():
    message = build_quiz_report_email(
        "sender@gmail.com",
        "teacher@gmail.com",
        "Quiz",
        "Class",
        b"workbook",
        filename="quiz-results.xlsx",
    )

    attachments = list(message.iter_attachments())
    assert message["To"] == "teacher@gmail.com"
    assert attachments[0].get_filename() == "quiz-results.xlsx"
    assert attachments[0].get_payload(decode=True) == b"workbook"


def test_sending_uses_gmail_smtp_and_validates_email(monkeypatch):
    sent_messages = []
    smtp_calls = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            smtp_calls.append((host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def starttls(self):
            return None

        def login(self, sender, password):
            smtp_calls.append((sender, password))

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr("quiz_reports.smtplib.SMTP", FakeSMTP)

    send_gmail_quiz_report(
        "sender@gmail.com",
        "app-password",
        "teacher@gmail.com",
        "Quiz",
        "Class",
        b"workbook",
    )

    assert smtp_calls[0] == ("smtp.gmail.com", 587, 30)
    assert smtp_calls[1] == ("sender@gmail.com", "app-password")
    assert sent_messages[0]["To"] == "teacher@gmail.com"
    assert is_valid_email_address("teacher@gmail.com")
    assert not is_valid_email_address("not-an-email")


def test_sending_rejects_missing_gmail_credentials():
    try:
        send_gmail_quiz_report(
            "",
            "",
            "teacher@gmail.com",
            "Quiz",
            "Class",
            b"workbook",
        )
    except RuntimeError as error:
        assert "GMAIL_SENDER" in str(error)
    else:
        raise AssertionError("Missing Gmail credentials should be rejected")
