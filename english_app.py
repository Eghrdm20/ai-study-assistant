import html
import json
import os
import re
import uuid
from datetime import datetime, timezone

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from supabase import create_client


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


def prepare_speech_text(markdown: str) -> str:
    text = html.unescape(markdown)
    text = re.sub(r"```[^\n]*\n(.*?)```", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"</?[a-zA-Z][^>]*>", " ", text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*+]\s+", "", text)
    text = re.sub(r"(?m)^\s*\d+[.)]\s*", "", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"__(.+?)__", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"~~(.+?)~~", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", text, flags=re.DOTALL)
    text = text.replace("`", "")
    text = re.sub(r"(?<=[.!?؟])\n+", " ", text)
    text = re.sub(r"\n{2,}", ". ", text)
    text = re.sub(r"\n", ". ", text)
    return re.sub(r"\s+", " ", text).strip()


def build_speech_player_html(markdown: str) -> str:
    speech_text = prepare_speech_text(markdown)
    if not speech_text:
        return """
        <div lang="en" style="font: 14px system-ui; color: #64748b;">
            There is no readable text to play.
        </div>
        """

    encoded_text = json.dumps(speech_text).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = r"""
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <style>
          * { box-sizing: border-box; }
          body { margin: 0; font-family: system-ui, sans-serif; color: #172b3a; }
          .player { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 4px 2px; }
          button, select { min-height: 38px; border: 1px solid #dce5ed; border-radius: 10px; font: inherit; }
          button { padding: 0 14px; cursor: pointer; transition: transform 140ms ease, box-shadow 140ms ease; }
          #play { color: white; background: linear-gradient(135deg, #3566d6, #2f59b6); border-color: #244a9f; box-shadow: 0 3px 0 #244a9f, 0 6px 12px rgba(53, 102, 214, .18); }
          #play:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 5px 0 #244a9f, 0 10px 16px rgba(53, 102, 214, .22); }
          #stop { color: #334155; background: #fff; }
          button:active:not(:disabled) { transform: translateY(2px); }
          button:disabled { opacity: .5; cursor: not-allowed; }
          select { padding: 0 10px; background: #fff; color: #172b3a; }
          button:focus-visible, select:focus-visible { outline: 3px solid rgba(53, 102, 214, .35); outline-offset: 2px; }
          #status { color: #64748b; font-size: 13px; }
          @media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition-duration: .01ms !important; } }
        </style>
      </head>
      <body>
        <div class="player">
          <button id="play" type="button">🔊 Listen</button>
          <button id="stop" type="button" disabled>■ Stop</button>
          <label for="voice">Voice</label>
          <select id="voice" aria-label="English voice">
            <option value="en-US" selected>US English</option>
            <option value="en-GB">UK English</option>
            <option value="en-AU">Australian English</option>
            <option value="en-IN">Indian English</option>
          </select>
          <span id="status" role="status" aria-live="polite">Ready to read aloud</span>
        </div>
        <script>
          (() => {
            const text = __SPEECH_TEXT__;
            const playButton = document.getElementById("play");
            const stopButton = document.getElementById("stop");
            const voiceSelect = document.getElementById("voice");
            const status = document.getElementById("status");
            const synthesis = window.speechSynthesis;

            if (!synthesis || typeof window.SpeechSynthesisUtterance !== "function") {
              playButton.disabled = true;
              stopButton.disabled = true;
              status.textContent = "Speech playback is not supported by this browser.";
              return;
            }

            let activeUtterance = null;

            function finish(utterance, message) {
              if (activeUtterance !== utterance) return;
              activeUtterance = null;
              playButton.disabled = false;
              stopButton.disabled = true;
              status.textContent = message;
            }

            playButton.addEventListener("click", () => {
              synthesis.cancel();
              const utterance = new SpeechSynthesisUtterance(text);
              const locale = voiceSelect.value.toLowerCase();
              const language = locale.split("-")[0];
              const voices = synthesis.getVoices();
              const voice = voices.find(item => item.lang.toLowerCase() === locale)
                || voices.find(item => item.lang.toLowerCase().startsWith(language + "-"));

              utterance.lang = voiceSelect.value;
              if (voice) utterance.voice = voice;
              activeUtterance = utterance;
              playButton.disabled = true;
              stopButton.disabled = false;
              status.textContent = "Starting playback...";

              utterance.onstart = () => {
                if (activeUtterance === utterance) status.textContent = "Reading aloud...";
              };
              utterance.onend = () => finish(utterance, "Finished.");
              utterance.onerror = event => {
                const message = ["canceled", "interrupted"].includes(event.error)
                  ? ""
                  : "Could not play audio. Try another voice.";
                finish(utterance, message);
              };

              if (!voice) status.textContent = "Using the browser's default English voice.";
              synthesis.speak(utterance);
            });

            stopButton.addEventListener("click", () => {
              if (!activeUtterance) return;
              activeUtterance = null;
              synthesis.cancel();
              playButton.disabled = false;
              stopButton.disabled = true;
              status.textContent = "Stopped.";
            });
          })();
        </script>
      </body>
    </html>
    """
    return template.replace("__SPEECH_TEXT__", encoded_text)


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
