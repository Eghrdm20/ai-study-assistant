from english_app import build_prompt


def test_build_prompt_includes_level_activity_and_topic():
    prompt = build_prompt("B1", "Generate a quiz", "present perfect")

    assert "CEFR level is B1" in prompt
    assert "Activity: Generate a quiz" in prompt
    assert "present perfect" in prompt
    assert "exactly 5 questions" in prompt
