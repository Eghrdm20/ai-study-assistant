import html
import json
import re


ENGLISH_VOICE_OPTIONS = (
    ("US English", "en-US"),
    ("UK English", "en-GB"),
    ("Australian English", "en-AU"),
    ("Indian English", "en-IN"),
)

MULTILINGUAL_VOICE_OPTIONS = (
    ("العربية", "ar"),
    ("الدارجة المغربية", "ar-MA"),
    ("الإنجليزية (أمريكية)", "en-US"),
    ("الإنجليزية (بريطانية)", "en-GB"),
    ("الفرنسية", "fr-FR"),
    ("الإسبانية", "es-ES"),
    ("الألمانية", "de-DE"),
    ("الإيطالية", "it-IT"),
    ("التركية", "tr-TR"),
)

SPEECH_LANGUAGE_TAGS = {
    "العربية": "ar",
    "الدارجة المغربية": "ar-MA",
    "العربية الفصحى": "ar",
    "الإنجليزية": "en-US",
    "الفرنسية": "fr-FR",
    "الإسبانية": "es-ES",
    "الألمانية": "de-DE",
    "الإيطالية": "it-IT",
    "التركية": "tr-TR",
}

PLAYER_LABELS = {
    "en": {
        "listen": "🔊 Listen",
        "stop": "■ Stop",
        "voice": "Voice",
        "voice_aria": "Voice",
        "ready": "Ready to read aloud",
        "unsupported": "Speech playback is not supported by this browser.",
        "starting": "Starting playback...",
        "reading": "Reading aloud...",
        "finished": "Finished.",
        "stopped": "Stopped.",
        "error": "Could not play audio. Try another voice.",
        "default_voice": "Using the browser's default voice.",
        "empty": "There is no readable text to play.",
    },
    "ar": {
        "listen": "🔊 استمع",
        "stop": "■ إيقاف",
        "voice": "الصوت",
        "voice_aria": "اختيار صوت القراءة",
        "ready": "جاهز للقراءة",
        "unsupported": "هذا المتصفح لا يدعم القراءة الصوتية.",
        "starting": "جاري بدء القراءة...",
        "reading": "جاري القراءة...",
        "finished": "انتهت القراءة.",
        "stopped": "تم الإيقاف.",
        "error": "تعذرت قراءة النص. جرّب صوتًا آخر.",
        "default_voice": "يُستخدم الصوت الافتراضي للمتصفح.",
        "empty": "لا يوجد نص قابل للقراءة الصوتية.",
    },
}

MAX_SPEECH_CHUNK_LENGTH = 220


def prepare_speech_text(markdown: str) -> str:
    text = html.unescape(markdown)
    text = re.sub(r"```[^\n]*\n(.*?)```", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"</?[a-zA-Z][^>]*>", " ", text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^[ \t]*[-*+]\s+", "", text)
    text = re.sub(r"(?m)^[ \t]*(\d+)[.)]\s*", r"\1) ", text)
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


def split_speech_text(text, max_length=MAX_SPEECH_CHUNK_LENGTH):
    if max_length < 1:
        raise ValueError("Speech chunk length must be positive")

    chunks = []
    current = ""
    current_is_arabic = None

    def add_piece(piece, is_arabic):
        nonlocal current, current_is_arabic
        if not piece:
            return
        candidate = f"{current} {piece}".strip()
        if current and current_is_arabic != is_arabic:
            chunks.append(current)
            current = ""
            candidate = piece
        if len(candidate) <= max_length:
            current = candidate
            current_is_arabic = is_arabic
            return
        if current:
            chunks.append(current)
            current = ""
        current_is_arabic = is_arabic
        if len(piece) <= max_length:
            current = piece
            return
        for start in range(0, len(piece), max_length):
            part = piece[start : start + max_length]
            if len(part) == max_length:
                chunks.append(part)
            else:
                current = part

    arabic_script = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
    for word in re.findall(r"\S+", text.strip()):
        add_piece(word, bool(arabic_script.search(word)))

    if current:
        chunks.append(current)
    return chunks


def build_speech_player_html(
    markdown: str,
    default_voice: str = "en-US",
    voice_options: tuple[tuple[str, str], ...] = ENGLISH_VOICE_OPTIONS,
    ui_language: str = "en",
    secondary_voice=None,
) -> str:
    if ui_language not in PLAYER_LABELS:
        raise ValueError(f"Unsupported speech player language: {ui_language}")

    voices = dict(voice_options)
    if default_voice not in voices.values():
        raise ValueError(f"Unsupported default speech voice: {default_voice}")
    if secondary_voice is not None and secondary_voice not in voices.values():
        raise ValueError(f"Unsupported secondary speech voice: {secondary_voice}")

    labels = PLAYER_LABELS[ui_language]
    direction = "rtl" if ui_language == "ar" else "ltr"
    speech_text = prepare_speech_text(markdown)

    if not speech_text:
        return (
            f'<div lang="{ui_language}" dir="{direction}" '
            f'style="font: 14px system-ui; color: #64748b;">'
            f"{html.escape(labels['empty'])}</div>"
        )

    speech_chunks = split_speech_text(speech_text)
    options_html = "".join(
        f'<option value="{html.escape(locale, quote=True)}"'
        f'{" selected" if locale == default_voice else ""}>'
        f"{html.escape(label)}</option>"
        for label, locale in voice_options
    )
    encoded_chunks = json.dumps(speech_chunks).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    encoded_labels = json.dumps(labels).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = r"""
    <!doctype html>
    <html lang="__LANG__">
      <head>
        <meta charset="utf-8">
        <style>
          * { box-sizing: border-box; }
          body { margin: 0; font-family: system-ui, sans-serif; color: #172b3a; direction: __DIRECTION__; }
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
          <button id="play" type="button">__LISTEN__</button>
          <button id="stop" type="button" disabled>__STOP__</button>
          <label for="voice">__VOICE__</label>
          <select id="voice" aria-label="__VOICE_ARIA__">__VOICE_OPTIONS__</select>
          <span id="status" role="status" aria-live="polite">__READY__</span>
        </div>
        <script>
          (() => {
            const chunks = __SPEECH_CHUNKS__;
            const messages = __MESSAGES__;
            const secondaryVoice = "__SECONDARY_VOICE__";
            const playButton = document.getElementById("play");
            const stopButton = document.getElementById("stop");
            const voiceSelect = document.getElementById("voice");
            const status = document.getElementById("status");
            const synthesis = window.speechSynthesis;

            if (!synthesis || typeof window.SpeechSynthesisUtterance !== "function") {
              playButton.disabled = true;
              stopButton.disabled = true;
              status.textContent = messages.unsupported;
              return;
            }

            let activeUtterance = null;
            let playbackId = 0;
            let chunkIndex = 0;

            function finish(id, message) {
              if (playbackId !== id) return;
              activeUtterance = null;
              playButton.disabled = false;
              stopButton.disabled = true;
              status.textContent = message;
            }

            function findVoice(locale) {
              const normalizedLocale = locale.toLowerCase();
              const language = normalizedLocale.split("-")[0];
              const availableVoices = synthesis.getVoices();
              return availableVoices.find(item => item.lang.toLowerCase() === normalizedLocale)
                || availableVoices.find(item => item.lang.toLowerCase().startsWith(language + "-"));
            }

            function speakNext(id) {
              if (playbackId !== id) return;
              if (chunkIndex >= chunks.length) {
                finish(id, messages.finished);
                return;
              }

              const text = chunks[chunkIndex++];
              const containsArabic = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]/.test(text);
              const locale = containsArabic && secondaryVoice ? secondaryVoice : voiceSelect.value;
              const utterance = new SpeechSynthesisUtterance(text);
              const voice = findVoice(locale);

              utterance.lang = locale;
              if (voice) utterance.voice = voice;
              activeUtterance = utterance;
              status.textContent = messages.reading;

              utterance.onend = () => {
                if (playbackId !== id) return;
                activeUtterance = null;
                speakNext(id);
              };
              utterance.onerror = event => {
                if (playbackId !== id) return;
                const message = ["canceled", "interrupted"].includes(event.error)
                  ? messages.stopped
                  : messages.error;
                finish(id, message);
              };

              if (!voice) status.textContent = messages.default_voice;
              synthesis.speak(utterance);
            }

            playButton.addEventListener("click", () => {
              const id = ++playbackId;
              synthesis.cancel();
              chunkIndex = 0;
              playButton.disabled = true;
              stopButton.disabled = false;
              status.textContent = messages.starting;
              speakNext(id);
            });

            stopButton.addEventListener("click", () => {
              if (!activeUtterance) return;
              playbackId++;
              activeUtterance = null;
              synthesis.cancel();
              playButton.disabled = false;
              stopButton.disabled = true;
              status.textContent = messages.stopped;
            });

          })();
        </script>
      </body>
    </html>
    """
    replacements = {
        "__LANG__": ui_language,
        "__DIRECTION__": direction,
        "__LISTEN__": html.escape(labels["listen"]),
        "__STOP__": html.escape(labels["stop"]),
        "__VOICE__": html.escape(labels["voice"]),
        "__VOICE_ARIA__": html.escape(labels["voice_aria"], quote=True),
        "__READY__": html.escape(labels["ready"]),
        "__VOICE_OPTIONS__": options_html,
        "__SPEECH_CHUNKS__": encoded_chunks,
        "__SECONDARY_VOICE__": secondary_voice or "",
        "__MESSAGES__": encoded_labels,
    }
    for placeholder, value in replacements.items():
        template = template.replace(placeholder, value)
    return template
