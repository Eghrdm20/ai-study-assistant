import os
import uuid
from datetime import datetime, timezone

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from supabase import create_client
from speech_utils import build_speech_player_html, prepare_speech_text


st.set_page_config(
    page_title="AI English Study",
    page_icon="📘",
    layout="wide",
)


LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
ACTIVITIES = [
    "Explain a topic",
    "Correct my English",
    "Create a vocabulary list",
    "Practice a conversation",
    "Generate a quiz",
    "Summarize a text",
]


def get_secret(name: str) -> str | None:
    return os.getenv(name) or st.secrets.get(name)


def build_prompt(level: str, activity: str, topic: str) -> str:
    return f"""
You are a professional English tutor.

The learner's CEFR level is {level}.
Activity: {activity}
Learner request/topic: {topic}

Requirements:
- Use clear, encouraging English.
- Adapt vocabulary and explanation complexity to the learner's level.
- Give examples where useful.
- For corrections, show: Original | Corrected | Explanation.
- For quizzes, produce exactly 5 questions with 4 choices each and an answer key.
- Use markdown with clear headings and bullets.
- Do not use Arabic or any language other than English.
- End with one short practice suggestion.
"""


def get_clients():
    gemini_key = get_secret("GEMINI_API_KEY")
    supabase_url = get_secret("SUPABASE_URL")
    supabase_key = get_secret("SUPABASE_ANON_KEY")

    gemini = genai.Client(api_key=gemini_key) if gemini_key else None
    supabase = create_client(supabase_url, supabase_key) if supabase_url and supabase_key else None
    return gemini, supabase


def generate_answer(gemini, prompt: str) -> str:
    response = gemini.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return response.text


def save_study_log(supabase, session_id: str, level: str, activity: str, topic: str, answer: str) -> None:
    supabase.table("english_study_logs").insert(
        {
            "session_id": session_id,
            "level": level,
            "activity": activity,
            "topic": topic,
            "answer": answer,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    ).execute()


def load_study_logs(supabase, session_id: str) -> list[dict]:
    result = (
        supabase.table("english_study_logs")
        .select("level,activity,topic,answer,created_at")
        .eq("session_id", session_id)
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )
    return result.data or []


def init_session():
    if "english_session_id" not in st.session_state:
        st.session_state.english_session_id = str(uuid.uuid4())


def main():
    init_session()
    gemini, supabase = get_clients()

    st.title("AI English Study")
    st.caption("Personalized English practice with Google Gemini and Supabase.")

    with st.sidebar:
        st.header("Study settings")
        level = st.selectbox("English level", LEVELS, index=2)
        activity = st.selectbox("Activity", ACTIVITIES)

        st.divider()
        if gemini:
            st.success("Gemini connected")
        else:
            st.warning("Gemini API key missing")
        if supabase:
            st.success("Supabase connected")
        else:
            st.info("Supabase is optional")

    practice_tab, history_tab = st.tabs(["Practice", "History"])

    with practice_tab:
        placeholders = {
            "Explain a topic": "For example: the difference between used to and would",
            "Correct my English": "Paste your sentence or paragraph here",
            "Create a vocabulary list": "For example: travel and hotels",
            "Practice a conversation": "For example: ordering food at a restaurant",
            "Generate a quiz": "For example: present perfect",
            "Summarize a text": "Paste the text you want to summarize",
        }

        topic = st.text_area(
            "What do you want to study?",
            height=180,
            placeholder=placeholders[activity],
        )

        if st.button("Generate lesson", type="primary", use_container_width=True):
            if not topic.strip():
                st.warning("Enter a topic or text first.")
            elif not gemini:
                st.error("Add GEMINI_API_KEY to your environment or Streamlit secrets.")
            else:
                with st.spinner("Preparing your English lesson..."):
                    try:
                        answer = generate_answer(gemini, build_prompt(level, activity, topic.strip()))
                        st.session_state.latest_answer = answer
                        st.session_state.latest_metadata = {
                            "level": level,
                            "activity": activity,
                            "topic": topic.strip(),
                        }

                        if supabase:
                            save_study_log(
                                supabase,
                                st.session_state.english_session_id,
                                level,
                                activity,
                                topic.strip(),
                                answer,
                            )
                    except Exception as exc:
                        st.error(f"Could not generate a response: {exc}")

        if st.session_state.get("latest_answer"):
            st.markdown("---")
            metadata = st.session_state.latest_metadata
            st.caption(f"{metadata['level']} | {metadata['activity']}")
            st.markdown(st.session_state.latest_answer)
            components.html(
                build_speech_player_html(st.session_state.latest_answer),
                height=100,
                scrolling=False,
            )

    with history_tab:
        if not supabase:
            st.info("Configure Supabase to save and review your study history.")
        else:
            try:
                logs = load_study_logs(supabase, st.session_state.english_session_id)
                if not logs:
                    st.info("No study history yet.")
                for log in logs:
                    title = f"{log['level']} - {log['activity']} - {log['topic'][:60]}"
                    with st.expander(title):
                        st.markdown(log["answer"])
                        components.html(
                            build_speech_player_html(log["answer"]),
                            height=100,
                            scrolling=False,
                        )
            except Exception as exc:
                st.error(f"Could not load history: {exc}")


if __name__ == "__main__":
    main()
