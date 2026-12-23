"""Gemini 과부하(503) 지속 시 다른 후보 모델로 넘기는지 — 네트워크 없음."""
import io
import sys
import time
import unittest
import urllib.error
from unittest import mock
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
        generate._GEMINI.update({"model": None, "candidates": None, "dead": None, "run_deadline": None})
        self._gen, self._cand = generate._gemini_generate, generate._gemini_candidates
        generate._gemini_candidates = lambda cfg, key: ["gemini-a-flash", "gemini-b-flash", "gemini-c-flash-lite"]

    def tearDown(self):
        generate._gemini_generate, generate._gemini_candidates = self._gen, self._cand
        generate._GEMINI.update({"model": None, "candidates": None, "dead": None, "run_deadline": None})

    def test_overloaded_model_hands_off_to_next(self):
        calls = []

        def fake(model, prompt, cfg, key, thinking=True, deadline=None):
            calls.append(model)
            if model == "gemini-a-flash":
                raise _err(503)
            return "본문"

        generate._gemini_generate = fake
        text, model = generate.call_gemini("p", CFG, "k")
        self.assertEqual((text, model), ("본문", "gemini-b-flash"))
        self.assertEqual(calls, ["gemini-a-flash", "gemini-b-flash"])

    def test_all_overloaded_is_transient_not_no_model_alert(self):
        def fake(model, prompt, cfg, key, thinking=True, deadline=None):
            raise _err(503)

        generate._gemini_generate = fake
        with self.assertRaises(urllib.error.HTTPError):
            generate.call_gemini("p", CFG, "k")
        self.assertIsNone(generate._GEMINI["dead"])  # 다음 호출을 막는 '모델 없음' 판정이 아님

    def test_timeout_hands_off_to_next(self):
        """2026-12-23: 503 뒤 응답 읽기 시간 초과(TimeoutError)면 다른 모델로 넘기지 않고 포기했다."""
        calls = []

        def fake(model, prompt, cfg, key, thinking=True, deadline=None):
            calls.append(model)
            if model == "gemini-a-flash":
                raise TimeoutError("The read operation timed out")
            if model == "gemini-b-flash":
                raise urllib.error.URLError(ConnectionResetError("reset"))
            return "본문"

        generate._gemini_generate = fake
        self.assertEqual(generate.call_gemini("p", CFG, "k"), ("본문", "gemini-c-flash-lite"))
        self.assertEqual(calls, ["gemini-a-flash", "gemini-b-flash", "gemini-c-flash-lite"])

    def test_no_hop_after_time_budget(self):
        """시간 한도를 다 쓰면 더 넘기지 않고 끝내 데이터 요약이라도 저장되게 한다(2026-12-21 마감 취소)."""
        calls = []

        def fake(model, prompt, cfg, key, thinking=True, deadline=None):
            calls.append(model)
            raise TimeoutError("budget")

        generate._gemini_generate = fake
        generate._GEMINI["run_deadline"] = time.monotonic() - 1
        with self.assertRaises(TimeoutError):
            generate.call_gemini("p", CFG, "k")
        self.assertEqual(calls, ["gemini-a-flash"])
        self.assertIsNone(generate._GEMINI["dead"])

    def test_request_wait_is_capped_and_timeout_not_repeated(self):
        waits = []

        def slow(req, timeout):
            waits.append(timeout)
            raise TimeoutError("read timed out")

        with mock.patch.object(generate.urllib.request, "urlopen", slow):
            with self.assertRaises(TimeoutError):
                generate._urlopen_json("r", timeout=210, tries=4, deadline=time.monotonic() + 5)
            with self.assertRaises(TimeoutError):
                generate._urlopen_json("r", timeout=210, tries=4, deadline=time.monotonic() - 1)
        self.assertEqual(len(waits), 1)
        self.assertLessEqual(waits[0], 5)

    def test_run_budget_fits_workflow_timeout(self):
        import yaml
        root = Path(__file__).resolve().parent.parent
        for name, job, budget in (("intraday_kr.yml", "intraday", generate._GEMINI_RUN_BUDGET_S),
                                  ("daily.yml", "briefing", generate._GEMINI_CALL_BUDGET_S)):
            wf = yaml.safe_load((root / ".github/workflows" / name).read_text(encoding="utf-8"))
            self.assertGreaterEqual(wf["jobs"][job]["timeout-minutes"] * 60 - budget, 480, name)

    def test_fallback_reason_wording(self):
        with mock.patch.dict(generate.os.environ, {"GEMINI_API_KEY": "x"}):
            self.assertEqual(generate.llm_fallback_reason(), "AI 분석 일시 실패")
        with mock.patch.dict(generate.os.environ, {"GEMINI_API_KEY": "", "ANTHROPIC_API_KEY": ""}):
            self.assertEqual(generate.llm_fallback_reason(), "LLM 미설정")

    def test_fallback_header_and_close_format(self):
        data = {"indices": [], "watchlist_us": [],
                "watchlist_kr": [{"name": "삼성전자", "close": 175500.0, "change_pct": 1.2, "date": "2026-12-15"}],
                "news": []}
        out = generate.fallback_briefing(data, "AI 분석 일시 실패")
        self.assertIn("AI 분석 일시 실패 — 데이터만 표시", out)
        self.assertIn("| 175,500 |", out)


if __name__ == "__main__":
    unittest.main()
