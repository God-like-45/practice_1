import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import main
from models import Generation, Quiz, QuizAttempt


class DashboardTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.engine = create_engine(f"sqlite:///{Path(folder) / 'stats.db'}")
        self.enterContext(patch("database.engine", self.engine))
        self.enterContext(patch("main.engine", self.engine))
        self.client = self.enterContext(TestClient(main.app))

    def dashboard(self):
        response = self.client.get("/analytics/dashboard")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_empty(self):
        data = self.dashboard()
        self.assertEqual(data["overview"], dict(generations=0, quizzes_attempted=0,
                                               attempts=0, average=None, best=None))
        for key in ("topics", "difficulties", "recent_attempts", "recent_generations"):
            self.assertEqual(data[key], [])
        self.assertEqual([p["percentage"] for p in data["providers"]], [0, 0])

    def test_mixed_lengths_retakes_and_providers(self):
        with Session(self.engine) as db:
            for topic, level, count, scores in [
                ("Python", "easy", 5, [4, 0]), ("Python", "hard", 10, [7]),
                ("SQL", "easy", 6, [5]), ("Unused", "medium", 5, []),
            ]:
                db.add(Quiz(topic=topic, difficulty=level, question_count=count,
                            attempts=[QuizAttempt(score=s, answers=[]) for s in scores]))
            for i in range(6):
                db.add(Generation(topic=str(i), prompt="private", summary="summary",
                                  key_points=[], provider="Groq" if i == 0 else "Gemini",
                                  fallback_used=i == 0))
            db.commit()

        data = self.dashboard()
        self.assertEqual(data["overview"], dict(generations=6, quizzes_attempted=3,
                                               attempts=4, average=58.33, best=83.33))
        self.assertEqual(data["topics"][0], dict(name="Python", attempts=3, average=50))
        self.assertEqual(data["difficulties"][0], dict(name="easy", attempts=3, average=54.44))
        self.assertEqual([a["score"] for a in data["recent_attempts"]], [5, 7, 0, 4])
        self.assertEqual(data["recent_attempts"][0]["percentage"], 83.33)
        self.assertNotIn("answers", data["recent_attempts"][0])
        self.assertEqual(data["providers"][1], dict(name="Groq", count=1, percentage=16.67))
        self.assertEqual([g["topic"] for g in data["recent_generations"]], list("54321"))
        self.assertNotIn("prompt", data["recent_generations"][0])
