def pending_quiz_notifications(quizzes, submissions_by_quiz_id, classes_by_id):
    return [
        {
            "quiz": quiz,
            "class": classes_by_id[quiz["class_id"]],
        }
        for quiz in quizzes
        if quiz["id"] not in submissions_by_quiz_id
    ]
