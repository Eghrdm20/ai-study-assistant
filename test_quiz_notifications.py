from quiz_notifications import pending_quiz_notifications


def test_pending_quizzes_excludes_completed_and_identifies_class():
    quizzes = [
        {"id": "quiz-1", "class_id": "class-1"},
        {"id": "quiz-2", "class_id": "class-2"},
    ]
    submissions = {"quiz-1": {"score": 4, "total": 5}}
    classes = {
        "class-1": {"id": "class-1", "class_name": "A"},
        "class-2": {"id": "class-2", "class_name": "B"},
    }

    notifications = pending_quiz_notifications(quizzes, submissions, classes)

    assert notifications == [{"quiz": quizzes[1], "class": classes["class-2"]}]


def test_pending_quizzes_returns_empty_when_all_are_completed():
    quizzes = [{"id": "quiz-1", "class_id": "class-1"}]
    submissions = {"quiz-1": {"score": 5, "total": 5}}
    classes = {"class-1": {"id": "class-1", "class_name": "A"}}

    assert pending_quiz_notifications(quizzes, submissions, classes) == []
