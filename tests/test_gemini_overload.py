"""Gemini 과부하(503) 지속 시 다른 후보 모델로 넘기는지 — 네트워크 없음."""
import io
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import generate  # noqa: E402

CFG = {"llm": {"gemini_model": "gemini-a-flash", "max_output_tokens": 100}}


def _err(code):
    e = urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b""))
    e.detail = '{"error":{"status":"UNAVAILABLE","message":"high demand"}}'
    return e


class OverloadHop(unittest.TestCase):
    def setUp(self):
        generate._GEMINI.update({"model": None, "candidates": None, "dead": None})
        self._gen, self._cand = generate._gemini_generate, generate._gemini_candidates
        generate._gemini_candidates = lambda cfg, key: ["gemini-a-flash", "gemini-b-flash", "gemini-c-flash-lite"]

    def tearDown(self):
        generate._gemini_generate, generate._gemini_candidates = self._gen, self._cand
        generate._GEMINI.update({"model": None, "candidates": None, "dead": None})

    def test_overloaded_model_hands_off_to_next(self):
        calls = []

        def fake(model, prompt, cfg, key, thinking=True):
            calls.append(model)
            if model == "gemini-a-flash":
                raise _err(503)
            return "본문"

        generate._gemini_generate = fake
        text, model = generate.call_gemini("p", CFG, "k")
        self.assertEqual((text, model), ("본문", "gemini-b-flash"))
        self.assertEqual(calls, ["gemini-a-flash", "gemini-b-flash"])

    def test_all_overloaded_is_transient_not_no_model_alert(self):
        def fake(model, prompt, cfg, key, thinking=True):
            raise _err(503)

        generate._gemini_generate = fake
        with self.assertRaises(urllib.error.HTTPError):
            generate.call_gemini("p", CFG, "k")
        self.assertIsNone(generate._GEMINI["dead"])  # 다음 호출을 막는 '모델 없음' 판정이 아님

    def test_fallback_header_and_close_format(self):
        data = {"indices": [], "watchlist_us": [],
                "watchlist_kr": [{"name": "삼성전자", "close": 175500.0, "change_pct": 1.2, "date": "2026-12-15"}],
                "news": []}
        out = generate.fallback_briefing(data, "AI 분석 일시 실패")
        self.assertIn("AI 분석 일시 실패 — 데이터만 표시", out)
        self.assertIn("| 175,500 |", out)


if __name__ == "__main__":
    unittest.main()
