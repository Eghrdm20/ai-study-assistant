ALTER TABLE public.teachers
ADD COLUMN IF NOT EXISTS email text;

ALTER TABLE public.teacher_quizzes
ADD COLUMN IF NOT EXISTS report_sent_at timestamptz;

ALTER TABLE public.teacher_quizzes
ADD COLUMN IF NOT EXISTS due_date date;
