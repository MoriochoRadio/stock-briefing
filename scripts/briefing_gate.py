"""모닝 브리핑을 지금 만들어야 하는지 판정 → GITHUB_OUTPUT에 run=true|false.
GitHub 예약 실행은 몇 시간씩 밀리거나 빠진다(2026-12-17~23: 07:10 예약이 10:13~12:17에 시작). 그래서
daily.yml이 예약을 여러 번 걸고, 먼저 도착한 실행만 브리핑을 만든다. 나머지는 여기서 바로 끝난다.
표준 라이브러리만 쓴다 — 의존성 설치 전에 돌려 건너뛸 실행을 몇 초 만에 끝내기 위해서.

만드는 경우(화~토 KST, 직전 밤 미국장이 끝나고 30분 뒤부터):
  - 오늘 브리핑이 아직 없다.
  - 있지만 AI 분석 없이 데이터만 실렸고 아직 RETRY_UNTIL 전이다(다시 시도).
    단, 키 문제처럼 사람이 조치해야 하면 다시 시도하지 않는다(실패 메일이 하루에 여러 번 가지 않게)."""
import json
import os
import re
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
NY = ZoneInfo("America/New_York")
US_READY = time(16, 30)      # 미국장 마감 16:00 + 시세 반영 여유. 서머타임은 시간대가 알아서 맞춘다.
RETRY_UNTIL = time(15, 0)    # 이 뒤에는 한국장 마감이 가까워 '아침 브리핑'을 다시 쓰지 않는다.


def decide(now, briefing_text, needs_human=False):
    """(만들지 여부, 까닭). now는 시간대가 있는 시각, briefing_text는 오늘 브리핑 본문(없으면 None),
    needs_human은 마지막 실행이 '사람 조치 필요' 알림을 남겼는지."""
    kst = now.astimezone(KST)
    if kst.weekday() in (6, 0):
        return False, "일·월요일 — 직전 밤 미국장 없음"
    ready = datetime.combine(kst.date() - timedelta(days=1), US_READY, tzinfo=NY)
    if now < ready:
        return False, "미국장 마감 전"
    if briefing_text is None:
        return True, "오늘 브리핑 없음"
    if not re.search(r"엔진:\s*없음", briefing_text):
        return False, "오늘 브리핑 이미 있음"
    if needs_human:
        return False, "AI 키·모델에 사람 조치가 필요 — 다시 시도해도 같음"
    if kst.time() >= RETRY_UNTIL:
        return False, "AI 분석이 빠졌지만 다시 만들 시간이 지남"
    return True, "AI 분석이 빠진 브리핑 다시 시도"


def _llm_alerts():
    try:
        quality = json.loads((ROOT / "site/src/data/quality.json").read_text(encoding="utf-8"))
        return bool((quality.get("llm") or {}).get("alerts"))
    except (OSError, ValueError):
        return False


def main():
    now = datetime.now(timezone.utc)
    path = ROOT / "briefings" / f"{now.astimezone(KST):%Y-%m-%d}.md"
    text = path.read_text(encoding="utf-8") if path.exists() else None
    if "--force" in sys.argv[1:]:
        run, why = True, "수동 실행"
    else:
        run, why = decide(now, text, _llm_alerts())
    print(f"briefing gate: {'만듦' if run else '건너뜀'} — {why}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"run={'true' if run else 'false'}\n")


if __name__ == "__main__":
    main()
