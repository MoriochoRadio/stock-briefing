"""브리핑 문지기 판정과 깨진 뉴스 제목 거르기 — 네트워크 없음."""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import briefing_gate as gate  # noqa: E402
import fetch_data  # noqa: E402

OK = "*자동 생성 브리핑 (엔진: Gemini (gemini-3.8-flash)). 투자 권유가 아닌 정보 제공입니다.*"
DATA_ONLY = "*자동 생성 브리핑 (엔진: 없음). 투자 권유가 아닌 정보 제공입니다.*"


def kst(text):
    return datetime.fromisoformat(text + "+09:00")


class Gate(unittest.TestCase):
    def test_waits_for_us_close_winter_and_summer(self):
        self.assertFalse(gate.decide(kst("2026-12-23T06:20"), None)[0])
        self.assertTrue(gate.decide(kst("2026-12-23T06:31"), None)[0])
        self.assertFalse(gate.decide(kst("2026-07-08T05:20"), None)[0])
        self.assertTrue(gate.decide(kst("2026-07-08T05:31"), None)[0])

    def test_first_run_wins(self):
        self.assertFalse(gate.decide(kst("2026-12-23T08:00"), OK)[0])

    def test_data_only_is_retried_until_afternoon(self):
        self.assertTrue(gate.decide(kst("2026-12-23T11:00"), DATA_ONLY)[0])
        self.assertFalse(gate.decide(kst("2026-12-23T15:00"), DATA_ONLY)[0])

    def test_no_retry_when_human_action_needed(self):
        self.assertFalse(gate.decide(kst("2026-12-23T11:00"), DATA_ONLY, needs_human=True)[0])

    def test_missing_briefing_is_made_even_late(self):
        self.assertTrue(gate.decide(kst("2026-12-23T16:00"), None)[0])

    def test_no_briefing_on_sunday_and_monday(self):
        self.assertFalse(gate.decide(kst("2026-12-20T08:00"), None)[0])
        self.assertFalse(gate.decide(kst("2026-12-21T08:00"), None)[0])
        self.assertTrue(gate.decide(kst("2026-12-19T08:00"), None)[0])


class BrokenTitle(unittest.TestCase):
    def test_placeholder_titles_are_dropped(self):
        for t in ("META_TITLE_QUOTE - Yahoo Finance", "{{title}} - X", ""):
            self.assertTrue(fetch_data._is_broken_title(t), t)

    def test_real_titles_are_kept(self):
        for t in ("NVIDIA - Reuters", "TSMC's Stock Market Dominance - Yahoo Finance", "HBM4 양산 - 뉴스1", "S&P 500 - CNBC"):
            self.assertFalse(fetch_data._is_broken_title(t), t)


if __name__ == "__main__":
    unittest.main()
