def normalize_image_quiz_question(item, image_b64, expected_type=None):
    if not isinstance(item, dict):
        raise ValueError("The image-question response must be an object.")

    question_type = str(item.get("type", "mcq")).strip().lower()
    if expected_type and question_type != expected_type:
        raise ValueError("The generated question type does not match the selected style.")
    question = str(item.get("question") or "").strip()
    explanation = str(item.get("explanation") or "").strip()

    if question_type == "written":
        model_answer = str(item.get("model_answer") or "").strip()
        if not model_answer:
            raise ValueError("The generated written question has no model answer.")
        accepted = item.get("accepted_answers", [])
        if not isinstance(accepted, list):
            accepted = []
        return {
            "type": "written",
            "question": question or "ما اسم ما تراه في الصورة؟",
            "model_answer": model_answer,
            "accepted_answers": [str(answer).strip() for answer in accepted if str(answer).strip()],
            "explanation": explanation,
            "image_b64": image_b64,
        }

    choices = item.get("choices")
    if not isinstance(choices, list):
        raise ValueError("The generated multiple-choice question has no choices.")
    choices = [str(choice).strip() for choice in choices]
    try:
        answer_index = int(item.get("answer_index"))
    except (TypeError, ValueError) as error:
        raise ValueError("The generated question has an invalid correct answer.") from error
    if len(choices) != 4 or not all(choices) or not 0 <= answer_index < 4:
        raise ValueError("The generated multiple-choice question is incomplete.")

    return {
        "type": "mcq",
        "question": question or "اختر الاسم الصحيح لما في الصورة",
        "choices": choices,
        "answer_index": answer_index,
        "explanation": explanation,
        "image_b64": image_b64,
    }
