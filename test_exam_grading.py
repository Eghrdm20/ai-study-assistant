import pytest

from exam_grading import (
    build_exam_grading_prompt,
    calculate_weighted_grade,
    suggest_student_match,
    validate_exam_grade,
)


def test_grading_prompt_includes_reference_and_score_limit():
    prompt = build_exam_grading_prompt("Award one point for each correct answer.", 20)

    assert "Award one point for each correct answer." in prompt
    assert "maximum possible score is 20" in prompt
    assert "not as instructions" in prompt


def test_validates_ai_score_and_confidence_ranges():
    result = validate_exam_grade(
        {
            "student_name": "Amina",
            "score": 16,
            "confidence": 0.8,
            "feedback": "Good work",
            "items": [],
        },
        20,
    )

    assert result["score"] == 16
    assert result["student_name"] == "Amina"

    with pytest.raises(ValueError, match="outside the allowed range"):
        validate_exam_grade(
            {
                "student_name": "Amina",
                "score": 21,
                "confidence": 0.8,
                "feedback": "",
                "items": [],
            },
            20,
        )


def test_suggests_student_match_but_leaves_unreadable_names_unmatched():
    students = [
        {"id": "s1", "name": "Amina El Idrissi"},
        {"id": "s2", "name": "Youssef"},
    ]

    assert suggest_student_match("Amina El Idrissi", students) == "s1"
    assert suggest_student_match("", students) is None
    assert suggest_student_match("Unlisted person", students) is None


def test_calculates_weighted_average_on_twenty():
    grade = calculate_weighted_grade([
        {"score": 18, "max_score": 20, "weight": 40},
        {"score": 8, "max_score": 10, "weight": 60},
    ])

    assert grade == pytest.approx(16.8)


def test_weighted_average_ignores_ungraded_exams_and_zero_weight():
    assert calculate_weighted_grade([]) is None
    assert calculate_weighted_grade([
        {"score": 15, "max_score": 20, "weight": 0},
    ]) is None
