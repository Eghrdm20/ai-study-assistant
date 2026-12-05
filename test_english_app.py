from english_app import build_prompt
from speech_utils import (
    MULTILINGUAL_VOICE_OPTIONS,
    build_speech_player_html,
    prepare_speech_text,
    split_speech_text,
)


def test_build_prompt_includes_level_activity_and_topic():
    prompt = build_prompt("B1", "Generate a quiz", "present perfect")

    assert "CEFR level is B1" in prompt
    assert "Activity: Generate a quiz" in prompt
    assert "present perfect" in prompt
    assert "exactly 5 questions" in prompt


def test_prepare_speech_text_removes_markdown_formatting():
    text = prepare_speech_text(
        "## Key idea\n\n**Bold** and *italic*, `code`.\n- First item\n1. Second item"
    )

    assert text == "Key idea. Bold and italic, code. First item. 1) Second item"


def test_split_speech_text_keeps_every_word_in_short_chunks():
    text = " ".join(f"important{index}" for index in range(80))

    chunks = split_speech_text(text, max_length=50)

    assert all(len(chunk) <= 50 for chunk in chunks)
    assert " ".join(chunks) == text


def test_split_speech_text_separates_arabic_from_target_language():
    chunks = split_speech_text("Hello there. مرحبا بك.", max_length=50)

    assert chunks == ["Hello there.", "مرحبا بك."]


def test_speech_player_escapes_script_content_and_offers_english_voices():
    player = build_speech_player_html("10 < 20")

    assert "</script><script>" not in player
    assert "\\u003c" in player
    assert "en-US" in player
    assert "en-GB" in player
    assert "SpeechSynthesisUtterance" in player


def test_speech_player_selects_arabic_voice_for_rtl_ui():
    player = build_speech_player_html(
        "Hello. مرحبا",
        default_voice="en-US",
        voice_options=MULTILINGUAL_VOICE_OPTIONS,
        ui_language="ar",
        secondary_voice="ar-MA",
    )

    assert 'value="en-US" selected' in player
    assert '<html lang="ar">' in player
    assert "direction: rtl" in player
    assert 'const secondaryVoice = "ar-MA"' in player
    assert "speakNext(id)" in player
