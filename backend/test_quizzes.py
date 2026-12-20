import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import main


def sample(count=5):
    return json.dumps({"questions": [
        {"question": f"What is {i} plus one?", "options": [str(i+j) for j in range(4)],
         "correct_index": 1, "explanation": "Add one."} for i in range(count)
    ]})


class QuizTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        engine = create_engine(f"sqlite:///{Path(folder) / 'quiz.db'}")
        self.enterContext(patch("database.engine", engine))
        self.enterContext(patch("main.engine", engine))
        self.gemini = self.enterContext(patch("llm_service.generate_with_gemini", return_value=sample()))
        self.groq = self.enterContext(patch("llm_service.generate_with_groq", return_value=sample()))
        self.client = self.enterContext(TestClient(main.app))
        self.request = dict(topic="Addition", difficulty="easy", question_count=5)

    def generate(self, **changes):
        return self.client.post("/quizzes/generate", json=self.request | changes)

    def test_public_quiz_and_scoring(self):
        response = self.generate()
        self.assertEqual(response.status_code, 200)
        self.groq.assert_not_called()
        quiz = response.json()
        path = f"/quizzes/{quiz['id']}"
        self.assertEqual(self.client.get(path).json(), quiz)
        for q in quiz["questions"]:
            self.assertEqual(set(q), {"id", "question", "options"})
        answers = [dict(question_id=q["id"], selected_index=1) for q in quiz["questions"]]
        answers[0]["selected_index"] = 0
        result = self.client.post(path + "/submit", json={"answers": answers[::-1]}).json()
        self.assertEqual((result["score"], result["percentage"]), (4, 80))
        self.assertEqual(result["review"][0]["correct_index"], 1)
        self.assertEqual(result["review"][0]["explanation"], "Add one.")
        answers[0]["selected_index"] = 1
        self.client.post(path + "/submit", json={"answers": answers})
        history = self.client.get("/quizzes").json()[0]
        self.assertEqual([a["score"] for a in history["attempts"]], [5, 4])
        self.assertNotIn("questions", history)
        self.assertNotIn("answers", history["attempts"][0])

    def test_fallback(self):
        self.groq.return_value = sample(10)
        for bad in ["bad JSON", sample(), sample(10).replace('"0", ', '', 1),
                    sample(10).replace('"correct_index": 1', '"correct_index": 4')]:
            self.gemini.return_value = bad
            self.assertEqual(len(self.generate(question_count=10).json()["questions"]), 10)
        self.assertEqual(self.groq.call_count, 4)
        self.gemini.side_effect = RuntimeError()
        self.groq.side_effect = RuntimeError()
        self.assertEqual(self.generate().status_code, 502)
        self.assertEqual(len(self.client.get("/quizzes").json()), 4)

    def test_invalid_requests(self):
        for changes in [dict(topic=" "), dict(difficulty="extreme"),
                        dict(question_count=4), dict(question_count=11)]:
            self.assertEqual(self.generate(**changes).status_code, 422)
        self.gemini.assert_not_called()
        self.assertEqual(self.client.get("/quizzes/999").status_code, 404)
        self.assertEqual(self.client.get("/quizzes/no").status_code, 422)
        quiz = self.generate().json()
        answers = [dict(question_id=q["id"], selected_index=1) for q in quiz["questions"]]
        path = f"/quizzes/{quiz['id']}/submit"
        for change in [dict(question_id=999), dict(question_id=answers[1]["question_id"]),
                       dict(selected_index=True), dict(selected_index=4), dict(selected_index=-1)]:
            invalid = [answers[0] | change, *answers[1:]]
            self.assertEqual(self.client.post(path, json={"answers": invalid}).status_code, 422)
        for body in [{"answers": answers[:-1]}, {"answers": answers, "score": 5}]:
            self.assertEqual(self.client.post(path, json=body).status_code, 422)
        self.assertEqual(self.client.get("/quizzes").json()[0]["attempts"], [])
