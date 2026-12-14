"""Exam generation prompts, validation, scoring helpers, and answer key formatting."""

from __future__ import annotations

import json
from typing import Any

EXAM_LANGUAGES: list[str] = [
    "العربية",
    "الفرنسية",
    "الإنجليزية",
]

QUESTION_TYPES: dict[str, str] = {
    "mcq": "اختيار من متعدد",
    "true_false": "صح أو خطأ",
    "short_answer": "إجابة قصيرة",
    "essay": "سؤال مقالي",
}


def _parse_json_payload(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("صيغة المخرجات غير صالحة؛ يُتوقع كائن JSON.")


def build_exam_prompt(
    topic: str,
    context: Any,
    language: str,
    counts: dict[str, int],
    max_score: float,
    difficulty: str,
    notes: str = "",
) -> str:
    context_text = (
        json.dumps(context, ensure_ascii=False)
        if isinstance(context, (dict, list))
        else str(context or "")
    )
    counts_lines = "\n".join(
        f"- {q_type} ({QUESTION_TYPES.get(q_type, q_type)}): {int(cnt)}"
        for q_type, cnt in counts.items()
        if int(cnt) > 0
    )
    extra_notes = notes.strip() or "لا توجد ملاحظات إضافية."

    return f"""
أنت مصمم اختبارات تعليمية دقيق. أنشئ امتحانًا بصيغة JSON فقط دون أي نص خارج JSON.

المعطيات:
- الموضوع: {topic}
- اللغة: {language}
- المستوى: {difficulty}
- النقطة القصوى الإجمالية: {max_score:g} (يجب أن يساوي مجموع نقاط الأسئلة {max_score:g} بالضبط)
- توزيع الأسئلة المطلوب:
{counts_lines}
- السياق المرجعي: {context_text[:4000]}
- ملاحظات إضافية: {extra_notes}

الشكل المطلوب لـ JSON:
{{
  "title": "عنوان مناسب للامتحان",
  "instructions": "تعليمات واضحة للتلاميذ",
  "questions": [
    {{
      "type": "mcq | true_false | short_answer | essay",
      "question": "نص السؤال",
      "options": ["خيار 1", "خيار 2", "خيار 3", "خيار 4"],
      "answer": "الجواب الصحيح النموذجي",
      "points": 2.0,
      "rubric": "معايير توزيع النقط"
    }}
  ]
}}

ملاحظات مهمة:
- بالنسبة للأسئلة غير "mcq"، اجعل "options" قائمة فارغة [].
- تأكد من وضوح الصياغة ودقة الإجابة وسلم التنقيط.
""".strip()


def build_exam_review_prompt(exam: dict[str, Any], topic: str, context: Any) -> str:
    context_text = (
        json.dumps(context, ensure_ascii=False)
        if isinstance(context, (dict, list))
        else str(context or "")
    )
    exam_json = json.dumps(exam, ensure_ascii=False, indent=2)

    return f"""
راجع الامتحان التالي المتعلق بموضوع "{topic}" وصحّح أي أخطاء لغوية أو علمية أو منطقية مع الحفاظ على نفس عدد الأسئلة ونفس ترتيبها ونفس النقطة القصوى. أعد JSON فقط بنفس البنية.

السياق المرجعي:
{context_text[:3000]}

الامتحان للمراجعة:
{exam_json}
""".strip()


def total_points(exam: dict[str, Any]) -> float:
    questions = exam.get("questions") or []
    total = 0.0
    for q in questions:
        if isinstance(q, dict):
            try:
                total += float(q.get("points", 0.0))
            except (TypeError, ValueError):
                continue
    return round(total, 6)


def validate_exam(raw_exam: Any) -> dict[str, Any]:
    data = _parse_json_payload(raw_exam)
    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or len(raw_questions) == 0:
        raise ValueError("يجب أن يحتوي الامتحان على سؤال واحد على الأقل.")

    normalized_questions: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_questions, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"السؤال رقم {idx} غير صالح.")

        q_type = str(item.get("type", "short_answer")).strip()
        if q_type not in QUESTION_TYPES:
            q_type = "short_answer"

        question_text = str(item.get("question", "")).strip()
        if not question_text:
            raise ValueError(f"نص السؤال رقم {idx} فارغ.")

        raw_options = item.get("options") or []
        if isinstance(raw_options, str):
            options = [opt.strip() for opt in raw_options.splitlines() if opt.strip()]
        elif isinstance(raw_options, list):
            options = [str(opt).strip() for opt in raw_options if str(opt).strip()]
        else:
            options = []

        if q_type == "mcq" and len(options) < 2:
            raise ValueError(f"سؤال الاختيار من متعدد رقم {idx} يحتاج إلى خيارين على الأقل.")
        if q_type != "mcq":
            options = []

        answer = str(item.get("answer", "")).strip()
        if not answer:
            raise ValueError(f"الجواب الصحيح للسؤال رقم {idx} مطلوب.")

        try:
            points = float(item.get("points", 1.0))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"نقطة السؤال رقم {idx} غير صالحة.") from exc

        if points <= 0:
            raise ValueError(f"يجب أن تكون نقطة السؤال رقم {idx} أكبر من صفر.")

        rubric = str(item.get("rubric", "")).strip() or "إجابة صحيحة ومكتملة."

        normalized_questions.append(
            {
                "type": q_type,
                "question": question_text,
                "options": options,
                "answer": answer,
                "points": points,
                "rubric": rubric,
            }
        )

    title = str(data.get("title", "")).strip() or "امتحان"
    instructions = str(data.get("instructions", "")).strip() or "أجب عن جميع الأسئلة بدقة."

    return {
        "title": title,
        "instructions": instructions,
        "questions": normalized_questions,
    }


def format_answer_key(exam: dict[str, Any]) -> str:
    validated = validate_exam(exam)
    lines: list[str] = [
        f"عنوان الامتحان: {validated['title']}",
        f"المجموع الكلي للنقط: {total_points(validated):g}",
        "-" * 40,
    ]

    for idx, q in enumerate(validated["questions"], start=1):
        q_label = QUESTION_TYPES.get(q["type"], q["type"])
        lines.append(f"السؤال {idx} ({q_label}) [{q['points']:g} ن]: {q['question']}")
        if q["type"] == "mcq" and q["options"]:
            for opt_idx, opt in enumerate(q["options"], start=1):
                lines.append(f"   {opt_idx}. {opt}")
        lines.append(f"   ✓ الجواب النموذجي: {q['answer']}")
        lines.append(f"   • سلم التنقيط: {q['rubric']}")
        lines.append("")

    return "\n".join(lines).strip()
