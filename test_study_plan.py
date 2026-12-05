import pytest

from study_plan import build_weekly_study_plan_prompt


def test_weekly_plan_prompt_uses_student_context_and_requested_topics():
    topics = "المعادلات من الدرجة الأولى والمتطابقات"

    prompt = build_weekly_study_plan_prompt(
        "العربية",
        "الإعدادي",
        "الثالثة إعدادي",
        "الرياضيات",
        topics,
        45,
    )

    assert "الإعدادي" in prompt
    assert "الثالثة إعدادي" in prompt
    assert "الرياضيات" in prompt
    assert topics in prompt
    assert "45 دقيقة" in prompt
    assert "7 أيام" in prompt
    assert "5 أسئلة" in prompt
    assert "لا تضمن علامة معينة" in prompt


def test_weekly_plan_prompt_rejects_non_positive_study_time():
    with pytest.raises(ValueError, match="must be positive"):
        build_weekly_study_plan_prompt(
            "العربية",
            "الإعدادي",
            "الثالثة إعدادي",
            "الرياضيات",
            "الجبر",
            0,
        )
