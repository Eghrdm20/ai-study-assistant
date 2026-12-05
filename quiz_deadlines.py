import json
from datetime import date, datetime


def quiz_deadline_passed(due_date, today):
    if not due_date:
        return False
    if isinstance(due_date, datetime):
        due_date = due_date.date()
    elif isinstance(due_date, str):
        due_date = date.fromisoformat(due_date[:10])
    return today > due_date


def is_deadline_zero_submission(submission):
    if not isinstance(submission, dict):
        return False
    answers = submission.get("answers_json")
    if isinstance(answers, str):
        try:
            answers = json.loads(answers)
        except json.JSONDecodeError:
            return False
    return isinstance(answers, dict) and answers.get("deadline_zero") is True
