import os
import unittest
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient

import config
import llm_service as service
from main import app


class ProviderTests(unittest.TestCase):
    def setUp(self):
        # No lifespan needed for these routes. Never initialize the user's database.
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.gemini = self.enterContext(patch.object(service, "generate_with_gemini"))
        self.groq = self.enterContext(patch.object(service, "generate_with_groq"))

    def test_configuration(self):
        self.assertEqual(config.ROOT / "backend", config.Path(__file__).resolve().parent)
        with patch.dict(os.environ, GEMINI_API_KEY="  ", GROQ_API_KEY="dummy"):
            with self.assertRaises(config.ConfigurationError):
                config.provider_key("Gemini", "model")
            with self.assertRaises(config.ConfigurationError):
                config.provider_key("Groq", "")
            self.assertEqual(config.provider_key("Groq", "model"), "dummy")

    def test_independent_checks(self):
        self.gemini.return_value = " "
        self.assertEqual(self.client.get("/test/gemini").status_code, 502)
        self.groq.assert_not_called()
        self.groq.return_value = "private response"
        self.assertEqual(self.client.get("/test/groq").json(),
                         {"provider": "Groq", "status": "success"})
        self.gemini.assert_called_once()

    def test_sanitized_errors_without_retries(self):
        for code, reason, status in [(401, "authentication", 502), (429, "quota", 503),
                                     (504, "timeout", 504)]:
            error = RuntimeError("sensitive diagnostic")
            error.status_code = code
            self.gemini.side_effect = error
            response = self.client.get("/test/gemini")
            self.assertEqual(response.status_code, status)
            self.assertIn(reason, response.text)
            self.assertNotIn("sensitive", response.text)
        self.assertEqual(self.gemini.call_count, 3)
        self.groq.assert_not_called()

    def test_stalled_primary(self):
        gate = Event()
        self.gemini.side_effect = lambda _: gate.wait(2)
        self.groq.return_value = "answer"
        try:
            with patch.object(service, "TIMEOUT_SECONDS", 0.1):
                result = self.client.post("/generate", json={"prompt": "  hi  "})
            self.assertTrue(result.json()["fallback_used"])
            self.gemini.assert_called_once_with("hi")
            self.groq.assert_called_once_with("hi")
        finally:
            gate.set()

    def test_validation_before_calls(self):
        for route in ("/generate", "/generate-structured"):
            for prompt in ("", "  ", "x" * 10001, 123):
                self.assertEqual(self.client.post(route, json={"prompt": prompt}).status_code, 422)
        self.gemini.assert_not_called()
        self.groq.assert_not_called()

    def test_invalid_learning_output(self):
        self.gemini.return_value = '{"topic":"X","summary":"Y","key_points":["a","b"," "]}'
        self.groq.return_value = '{"topic":"X","summary":"Y","key_points":["a","b","c"]}'
        self.assertEqual(service.generate_structured_response("X")["provider"], "Groq")

    def test_missing_configuration(self):
        self.gemini.side_effect = self.groq.side_effect = config.ConfigurationError()
        self.assertEqual(self.client.post("/generate", json={"prompt":"hi"}).status_code, 503)
