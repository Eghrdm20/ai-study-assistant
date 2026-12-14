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
- Image quizzes can use uploaded photos or AI-generated educational illustrations (up to 10 per quiz)

AI-generated image quizzes use Gemini's image-generation model and consume Gemini API quota. Uploaded images are sent individually to Gemini for question creation.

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

## Teacher quiz score emails

Run `teacher_quiz_email_migration.sql` in the Supabase SQL editor before deploying. Teachers can save their recipient Gmail in the app; an XLSX report is sent once all students in the class have submitted or received a deadline score of zero.

Teachers set a required final-answer date when creating each Quiz. The deadline is valid through that date in Morocco time. When a student opens that class's Quiz list or a teacher opens the Quiz results after the deadline, students without a submission are recorded with zero and cannot submit late. There is no background scheduler, so one of those pages must be opened after the deadline to process missing submissions and send the completed report.

Configure these values in Streamlit Community Cloud **App settings → Secrets**:

```toml
GMAIL_SENDER = "your-sending-account@gmail.com"
GMAIL_APP_PASSWORD = "your-16-character-app-password"
```

Use a Gmail App Password with 2-Step Verification enabled. Do not commit the password or share it in chat.

## Teacher exam grading

Run `teacher_exam_grading_migration.sql` in the Supabase SQL editor to create the exam and score tables. Teachers can create exams for a class, set a maximum score and weight, then upload student paper photos with a written or photographed answer key. Gemini suggests a score and reads the student's name; the teacher confirms the student and can adjust the score before saving it. The app shows a weighted final average out of 20 for each student's graded exams. Uploaded exam images are sent to Gemini for processing and are not stored in Supabase; only grades and grading feedback are stored.
## Manual enrolment and AI exam builder

Run `teacher_exam_builder_migration.sql` in the Supabase SQL editor after the exam grading migration.

- **أقسامي → إضافة تلاميذ يدويًا**: one name per line. New accounts get a 6-digit PIN, shown to the teacher for that session. An existing account is linked only if the teacher ticks the box.
- **إنشاء امتحان بالذكاء الاصطناعي**: Gemini drafts and re-checks the exam, the teacher edits and approves it, then downloads blank, per-student and answer-key PDFs.
- **تصحيح الامتحانات**: upload all pages of one student's paper under their name, then review the suggested score before saving.

Arabic PDF text needs `libfribidi0` (listed in `packages.txt` for Streamlit Community Cloud) and uses the bundled DejaVu fonts.
