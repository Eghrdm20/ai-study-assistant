import re
import smtplib
from email.message import EmailMessage
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from quiz_deadlines import is_deadline_zero_submission


XLSX_MIME_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def is_valid_email_address(value):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", (value or "").strip()))


def is_class_quiz_complete(students, submissions):
    if not students:
        return False

    submitted_ids = {item["student_id"] for item in submissions}
    return all(student["id"] in submitted_ids for student in students)


def build_quiz_report_xlsx(quiz_title, class_name, students, submissions):
    submissions_by_student = {
        item["student_id"]: item
        for item in submissions
    }

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "نتائج Quiz"
    worksheet.sheet_view.rightToLeft = True
    worksheet.append(["الاختبار", quiz_title])
    worksheet.append(["القسم", class_name])
    worksheet.append([])

    headers = [
        "اسم التلميذ",
        "الحالة",
        "النقطة",
        "المجموع",
        "النسبة",
        "تاريخ التسليم",
    ]
    worksheet.append(headers)

    for cell in worksheet[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="3566D6")
        cell.alignment = Alignment(horizontal="center")

    for student in students:
        submission = submissions_by_student.get(student["id"])
        score = submission.get("score") if submission else None
        total = submission.get("total") if submission else None
        percentage = score / total if submission and total else None
        if is_deadline_zero_submission(submission):
            status = "انتهت المهلة - 0"
        else:
            status = "أنجز" if submission else "لم ينجز"
        worksheet.append(
            [
                student["name"],
                status,
                score,
                total,
                percentage,
                submission.get("created_at", "") if submission else "",
            ]
        )

    for row in worksheet.iter_rows(min_row=5, min_col=5, max_col=5):
        row[0].number_format = "0%"

    for column, width in {
        "A": 30,
        "B": 18,
        "C": 12,
        "D": 12,
        "E": 12,
        "F": 24,
    }.items():
        worksheet.column_dimensions[column].width = width

    worksheet.freeze_panes = "A5"
    worksheet.auto_filter.ref = f"A4:F{max(4, worksheet.max_row)}"

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def build_quiz_report_email(
    sender,
    recipient,
    quiz_title,
    class_name,
    attachment,
    filename="quiz-results.xlsx",
):
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = f"نتائج Quiz: {quiz_title} — {class_name}"
    message.set_content(
        f"مرفق ملف نتائج Quiz «{quiz_title}» للقسم «{class_name}»."
    )
    maintype, subtype = XLSX_MIME_TYPE.split("/", 1)
    message.add_attachment(
        attachment,
        maintype=maintype,
        subtype=subtype,
        filename=filename,
    )
    return message


def send_gmail_quiz_report(
    sender,
    app_password,
    recipient,
    quiz_title,
    class_name,
    attachment,
):
    if not sender or not app_password:
        raise RuntimeError(
            "Configure GMAIL_SENDER and GMAIL_APP_PASSWORD in Streamlit Secrets."
        )
    if not is_valid_email_address(sender) or not is_valid_email_address(recipient):
        raise RuntimeError("A valid sender and teacher Gmail address are required.")

    safe_title = re.sub(r'[\\/:*?"<>|\r\n]+', "-", quiz_title).strip(" .-")
    filename = f"{safe_title or 'quiz'}-results.xlsx"
    message = build_quiz_report_email(
        sender,
        recipient,
        quiz_title,
        class_name,
        attachment,
        filename=filename,
    )

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.starttls()
        server.login(sender.strip(), app_password.replace(" ", "").strip())
        server.send_message(message)
