-- Run after teacher_exam_grading_migration.sql.
-- Stores the approved questions so the PDF can be downloaded again later.
ALTER TABLE public.teacher_exams
    ADD COLUMN IF NOT EXISTS questions_json jsonb;
