import base64
import io
from types import SimpleNamespace

import pytest
from PIL import Image

from image_quiz_questions import normalize_image_quiz_question
from quiz_image_generation import (
    IMAGE_GENERATION_MODEL,
    build_generated_quiz_image_prompt,
    generate_quiz_images,
)


def _png_data():
    image = Image.new("RGB", (20, 20), color="blue")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return base64.b64encode(output.getvalue()).decode("ascii")


def test_generated_quiz_images_uses_image_model_and_returns_valid_images():
    image_data = _png_data()

    class FakeInteractions:
        def __init__(self):
            self.calls = []

        def create(self, model, input):
            self.calls.append((model, input))
            return SimpleNamespace(
                output_image=SimpleNamespace(data=image_data),
            )

    interactions = FakeInteractions()
    client = SimpleNamespace(interactions=interactions)

    images = generate_quiz_images(client, "الحيوانات", "الأولى إعدادي", "علوم", 2)

    assert len(images) == 2
    assert all(Image.open(io.BytesIO(base64.b64decode(image))) for image in images)
    assert all(call[0] == IMAGE_GENERATION_MODEL for call in interactions.calls)
    assert "الحيوانات" in interactions.calls[0][1]


def test_generated_quiz_images_rejects_counts_over_limit():
    with pytest.raises(ValueError, match="between 1 and 10"):
        generate_quiz_images(None, "موضوع", "المستوى", "المادة", 11)


def test_image_question_keeps_the_image_attached_to_the_question():
    image_b64 = "image-data"

    question = normalize_image_quiz_question(
        {
            "type": "mcq",
            "question": "ما هذا؟",
            "choices": ["أ", "ب", "ج", "د"],
            "answer_index": 1,
        },
        image_b64,
    )

    assert question["image_b64"] == image_b64
    assert question["answer_index"] == 1


def test_image_question_rejects_incomplete_multiple_choice_response():
    with pytest.raises(ValueError, match="incomplete"):
        normalize_image_quiz_question(
            {
                "type": "mcq",
                "choices": ["أ", "ب"],
                "answer_index": 0,
            },
            "image-data",
        )


def test_image_question_rejects_a_mismatched_question_style():
    with pytest.raises(ValueError, match="does not match"):
        normalize_image_quiz_question(
            {
                "type": "written",
                "model_answer": "الجواب",
            },
            "image-data",
            expected_type="mcq",
        )


def test_generated_image_prompt_is_for_one_clear_visual():
    prompt = build_generated_quiz_image_prompt(
        "الأشكال الهندسية",
        "الأولى إعدادي",
        "الرياضيات",
        1,
        3,
    )

    assert "الأشكال الهندسية" in prompt
    assert "Do not include words, labels, letters, numbers" in prompt
