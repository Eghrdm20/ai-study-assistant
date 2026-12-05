# AI English Study

An AI-powered English-learning app built with Streamlit, Google Gemini, and Supabase.

## Features

- CEFR levels A1-C2
- English explanations, corrections, vocabulary, conversation practice, quizzes, and summaries
- Gemini-powered lesson generation
- Browser-based read-aloud playback for generated lessons and saved study history, split into short chunks to avoid truncation
- Language lessons use the target-language voice for examples and the explanation-language voice for Arabic text
- Optional Supabase history storage
- Simple Streamlit interface

## Local setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
streamlit run english_app.py
```

Put credentials in environment variables or Streamlit secrets. Never commit API keys.

For Supabase, run `english_schema.sql` in the Supabase SQL editor, then set:

```text
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
GEMINI_API_KEY=your-gemini-key
```

## Streamlit Community Cloud

1. Push this project to GitHub.
2. Create a Streamlit Community Cloud app.
3. Set the main file to `english_app.py`.
4. Add `GEMINI_API_KEY`, `SUPABASE_URL`, and `SUPABASE_ANON_KEY` under Streamlit Secrets.

## Security

- Use the Supabase **anon** key in the browser-facing app, never the service-role key.
- Replace the demo RLS policy with authenticated Supabase user policies before deploying with real accounts.