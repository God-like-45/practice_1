import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

import main


class HistoryTest(unittest.TestCase):
    def test_history(self):
        with TemporaryDirectory() as folder:
            engine = create_engine(f"sqlite:///{Path(folder) / 'test.db'}")
            with (
                patch("database.engine", engine),
                patch("main.engine", engine),
                patch("llm_service.generate_with_gemini") as gemini,
                patch("llm_service.generate_with_groq") as groq,
            ):
                gemini.return_value = groq.return_value = (
                    '{"topic":"Test","summary":"Example","key_points":["a","b","c"]}'
                )
                url = "/generate-structured"
                with TestClient(main.app) as client:
                    self.assertEqual(client.get("/history").json(), [])
                    with patch("main.Session.commit", side_effect=SQLAlchemyError()):
                        self.assertEqual(client.post(url, json={"prompt": "fail"}).status_code, 500)
                    self.assertEqual(client.post(url, json={"prompt": "first"}).status_code, 200)
                    gemini.side_effect = RuntimeError()
                    self.assertEqual(client.post(url, json={"prompt": "second"}).status_code, 200)
                    groq.side_effect = RuntimeError()
                    self.assertEqual(client.post(url, json={"prompt": "third"}).status_code, 502)

                with TestClient(main.app) as client:
                    rows = client.get("/history").json()
                    self.assertEqual([r["prompt"] for r in rows], ["second", "first"])
                    self.assertEqual(rows[0]["key_points"], ["a", "b", "c"])
                    self.assertEqual(rows[0]["provider"], "Groq")
                    self.assertTrue(rows[0]["fallback_used"])
                    self.assertFalse(rows[1]["fallback_used"])
                    path = f"/history/{rows[0]['id']}"
                    self.assertEqual(client.get(path).json(), rows[0])
                    self.assertEqual(client.delete(path).status_code, 204)
                    self.assertEqual(client.get(path).status_code, 404)
                    self.assertEqual(client.delete(path).status_code, 404)
                    self.assertEqual(client.get("/history").json(), rows[1:])
