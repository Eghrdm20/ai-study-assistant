"""Streamlit screens: manual student enrolment and the exam builder."""
import csv
import io
import uuid

import streamlit as st

from exam_builder import (
    EXAM_LANGUAGES,
    QUESTION_TYPES,
    build_exam_prompt,
    build_exam_review_prompt,
    format_answer_key,
    total_points,
    validate_exam,
)
from exam_pdf import render_exam_pdf
from roster import MAX_NAMES_PER_BATCH, add_student_to_class, parse_student_names


def render_add_students(cls, supabase, hash_pin, normalize_name):
    result_key = f"added_students_{cls['id']}"
    with st.expander("➕ إضافة تلاميذ يدويًا"):
        with st.form(f"add_students_{cls['id']}", clear_on_submit=True):
            text = st.text_area("اسم كل تلميذ في سطر:")
            link = st.checkbox(
                "إذا كان الاسم مسجلًا من قبل، أضف الحساب الموجود (تأكد أنه تلميذك فعلًا)."
            )
            submitted = st.form_submit_button("إضافة إلى القسم")

        if submitted:
            names = parse_student_names(text, normalize_name)
            if not names:
                st.warning("اكتب اسمًا واحدًا على الأقل.")
            elif len(names) > MAX_NAMES_PER_BATCH:
                st.warning(f"الحد الأقصى {MAX_NAMES_PER_BATCH} اسمًا في المرة الواحدة.")
            else:
                rows = []
                for name in names:
                    try:
                        status, pin = add_student_to_class(
                            supabase, cls["id"], name, hash_pin, normalize_name, link
                        )
                    except Exception as error:
                        status, pin = f"خطأ: {error}", None
                    label = {
                        "created": "✅ حساب جديد",
                        "linked": "✅ أضيف حسابه الموجود",
                        "already": "موجود في القسم",
                        "exists": "⚠️ الاسم مسجل ولم تتم إضافته",
                    }.get(status, status)
                    rows.append({"الاسم": name, "الحالة": label, "الرمز السري": pin or ""})
                st.session_state[result_key] = rows
                st.rerun()

        rows = st.session_state.get(result_key)
        if rows:
            st.warning("احفظ الرموز السرية الآن وسلّمها للتلاميذ: لن تظهر مرة أخرى بعد الخروج.")
            st.dataframe(rows, hide_index=True)
            table = io.StringIO()
            writer = csv.DictWriter(table, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
            st.download_button(
                "⬇️ تحميل الرموز (CSV)",
                table.getvalue().encode("utf-8-sig"),
                file_name="students.csv",
                mime="text/csv",
                key=f"download_pins_{cls['id']}",
            )


def _generate(generate_json, topic, context, language, counts, max_score, difficulty, notes):
    exam = validate_exam(generate_json(build_exam_prompt(
        topic, context, language, counts, max_score, difficulty, notes
    )))
    try:
        reviewed = validate_exam(generate_json(build_exam_review_prompt(exam, topic, context)))
        if len(reviewed["questions"]) != len(exam["questions"]):
            raise ValueError("review changed the number of questions")
        return reviewed, True
    except Exception:
        return exam, False


def _edit_draft(draft):
    """Show editable questions and return the edited (unvalidated) exam."""
    exam, key = draft["exam"], draft["id"]
    title = st.text_input("عنوان الامتحان:", exam["title"], key=f"{key}_title")
    instructions = st.text_area("التعليمات:", exam["instructions"], key=f"{key}_instructions")
    questions = []
    for index, question in enumerate(exam["questions"]):
        prefix = f"{key}_{index}"
        with st.container(border=True):
            st.markdown(f"**السؤال {index + 1} — {QUESTION_TYPES[question['type']]}**")
            remove = st.checkbox("حذف هذا السؤال", key=f"{prefix}_remove")
            text = st.text_area("نص السؤال:", question["question"], key=f"{prefix}_text")
            options = []
            if question["type"] == "mcq":
                options = st.text_area(
                    "الاختيارات (كل اختيار في سطر):",
                    "\n".join(question["options"]),
                    key=f"{prefix}_options",
                ).splitlines()
            answer = st.text_area("الجواب الصحيح:", question["answer"], key=f"{prefix}_answer")
            points = st.number_input(
                "النقطة:", min_value=0.25, value=float(question["points"]),
                step=0.25, key=f"{prefix}_points",
            )
            rubric = st.text_area("سلم التنقيط:", question["rubric"], key=f"{prefix}_rubric")
        if not remove:
            questions.append({
                "type": question["type"], "question": text, "options": options,
                "answer": answer, "points": points, "rubric": rubric,
            })
    return {"title": title, "instructions": instructions, "questions": questions}


def render_exam_builder(cls, teacher_id, context, generate_json, create_exam, get_exams, get_students):
    st.info(
        "حدد الموضوع، ثم راجع الأسئلة والأجوبة وعدّلها. لا يُحفظ الامتحان ولا يُحمّل "
        "إلا بعد موافقتك. الذكاء الاصطناعي قد يخطئ، فراجع كل جواب."
    )
    draft_key = f"exam_draft_{cls['id']}"

    with st.form(f"exam_request_{cls['id']}"):
        topic = st.text_input("موضوع الامتحان:")
        language = st.selectbox("لغة الامتحان:", EXAM_LANGUAGES)
        difficulty = st.selectbox("المستوى:", ["سهل", "متوسط", "صعب", "متدرج"], index=3)
        counts = {
            kind: int(st.number_input(label, 0, 15, default, key=f"count_{kind}_{cls['id']}"))
            for (kind, label), default in zip(QUESTION_TYPES.items(), (4, 2, 2, 1))
        }
        max_score = float(st.number_input("النقطة القصوى:", 1.0, 100.0, 20.0, 1.0))
        notes = st.text_area("ملاحظات للمولّد (اختياري):")
        generate = st.form_submit_button("✨ توليد مسودة")

    if generate:
        if not topic.strip():
            st.warning("اكتب موضوع الامتحان.")
        elif not sum(counts.values()):
            st.warning("اختر سؤالًا واحدًا على الأقل.")
        else:
            try:
                with st.spinner("جاري توليد الأسئلة ثم مراجعتها..."):
                    exam, reviewed = _generate(
                        generate_json, topic.strip(), context, language,
                        counts, max_score, difficulty, notes,
                    )
                exam["title"] = exam["title"] or topic.strip()
                st.session_state[draft_key] = {
                    "id": uuid.uuid4().hex, "exam": exam, "language": language,
                    "max_score": max_score, "reviewed": reviewed,
                }
            except Exception as error:
                st.error(f"تعذر توليد الامتحان. حاول مرة أخرى. ({error})")

    draft = st.session_state.get(draft_key)
    if draft:
        st.markdown("### ✏️ راجع المسودة")
        if not draft["reviewed"]:
            st.warning("لم تنجح المراجعة الآلية الثانية: تحقق من الأجوبة بعناية.")
        edited = _edit_draft(draft)
        total = total_points(edited)
        st.markdown(f"**مجموع النقط: {total:g} / {draft['max_score']:g}**")
        approved = st.checkbox("راجعت الأسئلة والأجوبة وأوافق عليها", key=f"{draft['id']}_ok")
        if st.button("✅ اعتماد وحفظ الامتحان", key=f"{draft['id']}_save"):
            if not approved:
                st.warning("فعّل خانة الموافقة أولًا.")
            elif abs(total - draft["max_score"]) > 1e-6:
                st.warning("عدّل النقط حتى يساوي مجموعها النقطة القصوى.")
            else:
                try:
                    exam = validate_exam(edited)
                    exam["title"] = exam["title"] or "امتحان"
                    create_exam(
                        teacher_id, cls["id"], exam["title"], draft["max_score"], 100.0,
                        format_answer_key(exam),
                        questions_json={**exam, "language": draft["language"], "context": context},
                    )
                    del st.session_state[draft_key]
                    st.success("تم اعتماد الامتحان. حمّله من الأسفل.")
                except ValueError as error:
                    st.warning(str(error))
                except Exception as error:
                    st.error("تعذر الحفظ. تأكد من تشغيل ملفي SQL الخاصين بالامتحانات في Supabase.")
                    st.code(str(error))

    st.markdown("### 📄 الامتحانات المعتمدة")
    try:
        exams = [e for e in get_exams(teacher_id, cls["id"]) if e.get("questions_json")]
    except Exception as error:
        st.error(f"تعذر جلب الامتحانات: {error}")
        return
    if not exams:
        st.caption("لا يوجد امتحان معتمد بعد.")
        return

    exam = st.selectbox(
        "الامتحان:", exams,
        format_func=lambda e: f"{e['title']} — {str(e.get('created_at', ''))[:10]}",
        key=f"approved_exam_{cls['id']}",
    )
    meta = {**exam["questions_json"], "max_score": float(exam["max_score"])}
    short_id = str(exam["id"])[:8]
    try:
        stored = validate_exam(exam["questions_json"])
        students = [s["name"] for s in get_students(cls["id"])]
        downloads = [("⬇️ ورقة الامتحان (فارغة)", "exam", {})]
        if students:
            downloads.append((
                f"⬇️ نسخة باسم كل تلميذ ({len(students)})", "students",
                {"student_names": students},
            ))
        downloads.append(("⬇️ عناصر الإجابة (للأستاذ فقط)", "answers", {"with_answers": True}))
        for label, name, options in downloads:
            st.download_button(
                label, render_exam_pdf(stored, meta, **options),
                file_name=f"{name}_{short_id}.pdf", mime="application/pdf",
                key=f"pdf_{name}_{exam['id']}",
            )
    except Exception as error:
        st.error(f"تعذر إنشاء ملف PDF: {error}")
