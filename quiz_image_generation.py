import base64
import io
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageOps


IMAGE_GENERATION_MODEL = "gemini-nano-banana-2.1"
MAX_GENERATED_QUIZ_IMAGES = 10
MAX_CONCURRENT_IMAGE_REQUESTS = 3


def build_generated_quiz_image_prompt(topic, school_level, subject, index, count):
    return f"""
Create one clear, age-appropriate educational illustration for a school quiz.
Subject: {subject}
Topic: {topic or subject}
Student level: {school_level}
This is illustration {index} of {count}; choose a distinct example or visual
detail for this illustration. Show one recognizable subject or concept, centered
and easy to identify. Use a clean, simple educational illustration style.
Do not include words, labels, letters, numbers, answers, watermarks, borders,
collages, or multiple unrelated objects.
""".strip()


def _encode_generated_image(image_data):
    try:
        image = Image.open(io.BytesIO(image_data))
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((900, 900))
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=78, optimize=True)
    except (OSError, ValueError) as error:
        raise ValueError("The image-generation service returned invalid image data.") from error
    return base64.b64encode(output.getvalue()).decode("ascii")


def generate_quiz_images(client, topic, school_level, subject, count):
    if not isinstance(count, int) or not 1 <= count <= MAX_GENERATED_QUIZ_IMAGES:
        raise ValueError(f"Choose between 1 and {MAX_GENERATED_QUIZ_IMAGES} generated images.")

    def generate_one(index):
        interaction = client.interactions.create(
            model=IMAGE_GENERATION_MODEL,
            input=build_generated_quiz_image_prompt(
                topic,
                school_level,
                subject,
                index,
                count,
            ),
        )
        output_image = getattr(interaction, "output_image", None)
        encoded_image = getattr(output_image, "data", None)
        if not encoded_image:
            raise RuntimeError(
                f"The image-generation service did not return image {index}."
            )
        try:
            image_data = base64.b64decode(encoded_image, validate=True)
        except (ValueError, TypeError) as error:
            raise RuntimeError(
                f"The image-generation service returned invalid data for image {index}."
            ) from error
        return _encode_generated_image(image_data)

    with ThreadPoolExecutor(
        max_workers=min(MAX_CONCURRENT_IMAGE_REQUESTS, count),
    ) as executor:
        return list(executor.map(generate_one, range(1, count + 1)))
