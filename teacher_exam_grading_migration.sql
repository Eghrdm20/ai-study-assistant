CREATE TABLE IF NOT EXISTS public.teacher_exams (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id text NOT NULL,
    class_id text NOT NULL,
    title text NOT NULL,
    max_score numeric NOT NULL CHECK (max_score > 0),
    weight numeric NOT NULL DEFAULT 100 CHECK (weight >= 0),
    answer_key text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS teacher_exams_teacher_class_created_idx
    ON public.teacher_exams (teacher_id, class_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.teacher_exam_scores (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    exam_id uuid NOT NULL REFERENCES public.teacher_exams(id) ON DELETE CASCADE,
    student_id text NOT NULL,
    score numeric NOT NULL CHECK (score >= 0),
    max_score numeric NOT NULL CHECK (max_score > 0),
    grading_json jsonb NOT NULL DEFAULT '{}'::jsonb,
    graded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (exam_id, student_id)
);

CREATE INDEX IF NOT EXISTS teacher_exam_scores_student_idx
    ON public.teacher_exam_scores (student_id, exam_id);

ALTER TABLE public.teacher_exams ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.teacher_exam_scores ENABLE ROW LEVEL SECURITY;

GRANT ALL ON public.teacher_exams, public.teacher_exam_scores TO service_role;
