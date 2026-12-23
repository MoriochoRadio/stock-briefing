"""한국장 인트라데이 점검 — 개장/장중/마감 스냅샷 + LLM 분석 → site/src/data/intraday.json
PHASE: auto(기본) | open | mid | close. close는 풀 심층 리포트, open/mid는 가벼운 읽기.
auto는 실행 시점의 실제 KST 시각으로 phase를 판정한다 — GitHub cron이 수 시간 지연돼도
'개장' 라벨에 오후 데이터가 들어가는 일이 없도록. 구간 밖/중복/휴장이면 스킵.
엔진은 generate.run_llm 공유(Gemini 무료 우선). 키 없으면 데이터 기반 폴백 텍스트.
시세는 yfinance(한국 주식 약 15~20분 지연)."""
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ta  # noqa: E402
from fetch_data import _hist, prev_close_base  # noqa: E402
from generate import llm_fallback_reason, run_llm  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
PHASES = {"open": "개장", "mid": "장중", "close": "마감"}

# phase별 캡처 허용 구간(KST). cron 발화가 지연돼도 '도착한 시각'으로 판정한다.
# open은 시세 15~20분 지연을 감안해 09:30부터.
# 구간 끝을 다음 phase 시작까지 늘려 사이 공백을 없앴다 — GitHub Actions cron이
# 관측상 최대 2~4.5시간까지 지연되는 탓에, 예전처럼 open을 90분(09:30~11:00)으로
# 좁게 잡으면 지연된 실행이 도착했을 땐 이미 구간 밖이라 그날 open이 통째로
# 영구 스킵되는 일이 실제로 몇 주째 반복됐다(2026-07-06 이후 open 캡처 0건).
# 이제는 늦게 도착해도 아직 그날 못 잡은 phase면(그리고 다음 phase 시작 전이면)
# 그걸로 캡처한다 — 정시 발화 시엔 기존과 동일하게 동작.
WINDOWS = {
    "open": ((9, 30), (11, 30)),
    "mid": ((11, 30), (15, 35)),
    "close": ((15, 35), (23, 30)),
}


def resolve_phase(now, cur):
    """실행 시점 KST로 phase 판정. 구간 밖이거나 오늘 이미 실제 분석으로 캡처됐으면 None.
    (기존 캡처가 LLM 폴백('없음')이었다면 같은 구간 내 재시도를 허용한다.)"""
    hm = (now.hour, now.minute)
    today = now.strftime("%Y-%m-%d")
    for ph, (lo, hi) in WINDOWS.items():
        if lo <= hm < hi:
            if cur.get("date") == today:
                prev = next((s for s in cur.get("snapshots", []) if s.get("phase") == ph), None)
                if prev and prev.get("engine") not in (None, "없음"):
                    return None
            return ph
    return None


def snapshot_quality(now, stocks, market, delayed):
    """한국장 스냅샷의 실제 기준일과 수집 완전성을 사용자 화면에 전달한다."""
    market_available = sum(1 for item in (market or {}).values() if item)
    stock_dates = sorted({str(s.get("asof")) for s in stocks if s.get("asof")})
    return {
        "generatedAt": now.isoformat(),
        "primaryExpected": len(PRIMARY),
        "primaryReceived": len(stocks),
        "primaryCoveragePct": round((len(stocks) / len(PRIMARY)) * 100, 1) if PRIMARY else 100.0,
        "primaryAsOfDates": stock_dates,
        "marketExpected": 2,
        "marketReceived": market_available,
        "marketCoveragePct": round((market_available / 2) * 100, 1),
        "delayed": delayed,
        "quoteNotice": "한국장 시세는 Yahoo Finance(yfinance) 기준으로 약 15~20분 지연될 수 있으며 거래소 공식 실시간 시세가 아닙니다.",
    }


def _emit_output(captured, phase=""):
    """GitHub Actions 후속 스텝(커밋·빌드·배포)이 스킵 여부를 알 수 있게 출력."""
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"captured={'true' if captured else 'false'}\nphase={phase}\n")

PRIMARY = [
    {"ticker": "005930.KS", "name": "삼성전자"},
    {"ticker": "000660.KS", "name": "SK하이닉스"},
]

# 미국 반도체 — 한국장 마감(close) 때 직전 미국 세션 기준으로 대략 분석(연결고리)
US_SEMI = [
    {"ticker": "NVDA", "name": "엔비디아"},
    {"ticker": "AMD", "name": "AMD"},
    {"ticker": "MU", "name": "마이크론"},
    {"ticker": "TSM", "name": "TSMC"},
    {"ticker": "AVGO", "name": "브로드컴"},
    {"ticker": "ASML", "name": "ASML"},
]
US_KEYS = ("ticker", "name", "close", "change_pct", "trend", "rsi14", "rsi_state",
           "macd_dir", "vs_sma20_pct", "ret_20d", "ret_60d", "range_pos", "asof")


def _num(v, spec, suffix=""):
    """지표가 None(데이터 부족·NaN)이어도 프롬프트 포맷이 TypeError로 죽지 않게 'n/a'로."""
    return "n/a" if v is None else f"{v:{spec}}{suffix}"


def verify_change_base(df, ticker, m):
    """compute_metrics의 등락률은 c[-2] 대비다. 어제 봉이 빠진 응답이면 c[-2]가 이틀 전 종가라
    등락률이 틀린다(2026-10-13 코스피) — prev_close_base로 검증해 Yahoo 직전 종가로 다시 계산한다."""
    if not m or df is None or len(df) < 2:
        return m
    base, src = prev_close_base(df, ticker)
    if src == "meta" and base and m.get("close") is not None:
        m["prev"] = ta.f(base)
        m["change_pct"] = ta.f((m["close"] / base - 1) * 100)
    m["change_base"] = src
    return m


def quote(ticker):
    try:
        df = _hist(ticker, period="5d")
        if df is None:
            return None
        c = df["Close"]
        if len(c) < 2 or not c.iloc[-2]:  # 데이터 부족/전일 0 가드(IndexError·0나눗셈 방지)
            return None
        base, _src = prev_close_base(df, ticker)  # 어제 봉 누락 시 이틀 전 대비로 계산되지 않게
        if not base:
            return None
        q = {"close": ta.f(c.iloc[-1]), "change_pct": ta.f((c.iloc[-1] / base - 1) * 100)}
        # NaN이 섞이면 ta.f가 None을 준다 — 호출부의 숫자 포맷이 TypeError로 죽지 않게 통째로 없음 처리.
        return q if None not in q.values() else None
    except Exception as e:
        print(f"[warn] quote {ticker}: {e}")
        return None


def market_line(market):
    """코스피/환율 프롬프트용 한 줄. 한쪽만 성공해도 그쪽은 살려서 표기."""
    if not market:
        return "(없음)"
    parts = []
    if market.get("kospi"):
        parts.append(f"코스피 {market['kospi']['change_pct']:+.2f}%")
    if market.get("krw"):
        parts.append(f"원/달러 {market['krw']['close']:,.1f}({market['krw']['change_pct']:+.2f}%)")
    return ", ".join(parts) or "(없음)"


def fmt_stock_for_prompt(s):
    # 지표는 None일 수 있다(Yahoo 장중 봉의 시가 0·거래량 NaN, 상장 60일 남짓 등) — 포맷 TypeError로
    # 스냅샷 전체가 죽지 않게 _num으로 'n/a' 처리(값이 있으면 기존과 같은 문자열).
    rp = s.get("range_pos")
    return (
        f"- {s['name']}: 현재 {_num(s.get('close'), ',')} ({_num(s.get('change_pct'), '+.2f', '%')}, "
        f"개장대비 {_num(s.get('vs_open_pct'), '+.2f', '%')}) "
        f"| 추세 {s.get('trend')}, 20일선대비 {_num(s.get('vs_sma20_pct'), '+.1f', '%')} "
        f"| RSI {_num(s.get('rsi14'), '.1f')}({s.get('rsi_state')}, 전일 {_num(s.get('rsi_prev'), '.1f')}) "
        f"| MACD히스토 {s.get('macd_dir')} "
        f"| 52주 위치 {_num(None if rp is None else rp * 100, '.0f', '%')}, 거래량 평소의 {_num(s.get('vol_ratio'), '.2f', '배')} "
        f"| 20일 {_num(s.get('ret_20d'), '+.1f', '%')}, 60일 {_num(s.get('ret_60d'), '+.1f', '%')}"
    )


def light_prompt(label, tnow, stocks, market):
    lines = "\n".join(fmt_stock_for_prompt(s) for s in stocks)
    mk = market_line(market)
    return f"""당신은 한국 증시 장중 스냅샷을 쓰는 분석가다. 아래 지연 시세(약 15~20분 지연)와 지표만 근거로, 오늘 한국 반도체(삼성전자·SK하이닉스) 흐름을 한국어 2~4문장으로 간결히 써라. 데이터에 없는 수치 금지, 투자 권유 금지.

[시점] {label} 스냅샷 ({tnow} KST)
[종목 지표]
{lines}
[시장] {mk}

[작성 지침]
- 첫 문장에 현재 시장 성격을 한 단어(위험선호/중립/위험회피)로 명시.
- '개장 대비' 변화와 그 의미를 짚을 것(오늘 흐름이 강해지는지/꺾이는지).
- 마크다운 표·제목 쓰지 말 것. 평이한 문단으로."""


def close_prompt(tnow, stocks, market, us_ctx):
    lines = "\n".join(fmt_stock_for_prompt(s) for s in stocks)
    mk = market_line(market)
    us = ", ".join(f"{c['name']} {c['change_pct']:+.2f}%" for c in us_ctx) if us_ctx else "(없음)"
    return f"""당신은 한국 반도체 시장을 분석하는 시니어 시장 분석가다. 규율 있는 기술적 사고를 하되 근거 없는 단정은 하지 않는다. 오늘 한국장 마감 기준, 아래 지연 시세와 지표만 근거로 한국어 심층 리포트를 평이한 문단(마크다운 표·제목 금지)으로 작성하라.

[시점] 마감 ({tnow} KST)
[삼성전자·SK하이닉스 지표]
{lines}
[국내 시장] {mk}
[미국 반도체 참고] {us}

[작성 원칙]
- 제공된 데이터에 없는 수치는 절대 지어내지 말 것. 상관과 인과를 구분, 불확실하면 "~로 추정".
- 확증편향 경계: 반대 시나리오가 성립하면 함께 제시.
- 투자 권유 금지. 시사점은 '관찰 포인트'로.

[구성] 아래 순서의 문단으로(각 문단 앞에 '▶ 소제목' 한 줄):
▶ 오늘 총평 — 시장 성격(위험선호/중립/위험회피) + 핵심 3줄
▶ 삼성전자 — 추세·모멘텀·과열/지지 해석
▶ SK하이닉스 — 추세·모멘텀·과열/지지 해석
▶ 수급·환율 연결고리 — 원/달러·외국인 수급(추정)·미국 반도체와의 디버전스
▶ 내일 관전 포인트 — 2~3개(무효화/관찰 레벨 포함)
▶ 한 줄 리스크"""


def fallback_text(phase, stocks, market):
    """LLM 분석이 없을 때(키 없음·일시 실패) 데이터 기반 기본 텍스트."""
    parts = []
    # LLM 폴백 경로도 같은 None 지표로 죽지 않게 가드(프롬프트와 동일).
    chgs = [s["change_pct"] for s in stocks if s.get("change_pct") is not None]
    chg = sum(chgs) / len(chgs) if chgs else 0
    mood = "위험회피" if chg <= -1 else "위험선호" if chg >= 1 else "중립"
    parts.append(f"[{PHASES.get(phase, phase)}] 현재 시장 성격: {mood} (반도체 평균 등락 {chg:+.2f}%).")
    for s in stocks:
        parts.append(
            f"{s['name']}: {_num(s.get('close'), ',')} ({_num(s.get('change_pct'), '+.2f', '%')}, "
            f"개장대비 {_num(s.get('vs_open_pct'), '+.2f', '%')}), "
            f"{s.get('trend')}·RSI {_num(s.get('rsi14'), '.0f')}({s.get('rsi_state')})·MACD {s.get('macd_dir')}."
        )
    mk = market_line(market)
    if mk != "(없음)":
        parts.append(mk + ".")
    parts.append(f"({llm_fallback_reason()} — 데이터 요약만 표시)")
    return "\n".join(parts)


STOCK_KEYS = ("ticker", "name", "close", "change_pct", "vs_open_pct", "trend",
              "vs_sma20_pct", "rsi14", "rsi_prev", "rsi_state", "macd_dir", "macd_hist",
              "bb_pctb", "atr_pct", "range_pos", "vol_ratio", "ret_20d", "ret_60d",
              "sma20", "sma60", "hi52", "lo52", "asof")


def build_us_semi(cfg, kr_stocks):
    """미국 반도체(직전 세션) 대략 분석 + 한국 반도체와의 연결고리. close 단계에서 호출."""
    stocks = []
    for item in US_SEMI:
        try:
            df = _hist(item["ticker"], period="1y")
            m = verify_change_base(df, item["ticker"], ta.compute_metrics(df) if df is not None else None)
            if not m:
                continue
            # 종가·등락률이 없으면(NaN 봉 등) 분석·평균 계산에 쓸 수 없으므로 이 종목만 건너뛴다.
            if m.get("close") is None or m.get("change_pct") is None:
                print(f"[warn] US {item['ticker']}: 종가/등락률 없음 — 건너뜀")
                continue
            m.update(ticker=item["ticker"], name=item["name"])
            stocks.append({k: m.get(k) for k in US_KEYS})
        except Exception as e:
            print(f"[warn] US {item['ticker']}: {e}")
    if not stocks:
        return None
    sox = quote("^SOX")

    latest_us = max(str(s.get("asof") or "") for s in stocks)

    def line(s):
        # 최신 미국 세션 봉을 못 받은 종목은 실제 기준일을 밝힌다(직전 세션 값을 최신처럼 쓰지 않게).
        when = "" if str(s.get("asof") or "") == latest_us else f" [기준일 {s.get('asof')} — {latest_us} 세션 미수신]"
        return (f"- {s['name']}{when}: ${_num(s['close'], ',.2f')} ({_num(s['change_pct'], '+.2f', '%')}), {s['trend']}, "
                f"RSI {_num(s['rsi14'], '.0f')}({s['rsi_state']}), MACD {s['macd_dir']}, "
                f"20일선대비 {_num(s['vs_sma20_pct'], '+.1f', '%')}, 20일 {_num(s['ret_20d'], '+.1f', '%')}")
    us_lines = "\n".join(line(s) for s in stocks)
    sox_line = f"필라델피아 반도체지수(SOX) {sox['change_pct']:+.2f}%" if sox else "(SOX 없음)"
    kr_line = ", ".join(f"{s['name']} {_num(s.get('change_pct'), '+.2f', '%')}" for s in kr_stocks) if kr_stocks else "(없음)"

    prompt = f"""당신은 미국 반도체 섹터를 한국 투자자 관점에서 짚어주는 분석가다. 아래 직전 미국 세션 종가·지표만 근거로, 한국어로 '대략적인' 분석을 2~3문단 작성하라(한국장처럼 종목별 깊은 분석은 불필요, 큰 그림 중심). 데이터에 없는 수치 금지, 투자 권유 금지.

[미국 반도체 지표]
{us_lines}
[지수] {sox_line}
[오늘 한국 반도체] {kr_line}

[작성 지침]
- 첫 문장에 미국 반도체 섹터의 전반 성격(위험선호/중립/위험회피)을 한 단어로.
- 큰 그림: 엔비디아·SOX를 축으로 섹터 추세와 모멘텀을 요약.
- 핵심: 오늘 한국 반도체(삼성·SK하이닉스)와의 '연결고리'를 분명히(동조/디커플링, HBM·메모리 수요, 내일 한국장 시사점).
- 마크다운 표·제목 금지. 평이한 문단으로."""
    body, engine = run_llm(prompt, cfg)
    if not body:
        avg = sum(s["change_pct"] for s in stocks) / len(stocks)
        mood = "위험회피" if avg <= -1 else "위험선호" if avg >= 1 else "중립"
        body = (f"미국 반도체 섹터 성격: {mood}(평균 {avg:+.2f}%). " + sox_line + ". "
                + "; ".join(f"{s['name']} {s['change_pct']:+.2f}%({s['trend']})" for s in stocks)
                + f". ({llm_fallback_reason()} — 데이터 요약만 표시)")
        engine = "없음"
    return {"asof": latest_us or stocks[0].get("asof"), "sox": sox, "stocks": stocks,
            "read": body.strip(), "engine": engine}


def main():
    arg = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PHASE", "auto")).strip().lower()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    tnow = now.strftime("%H:%M")

    path = ROOT / "site" / "src" / "data" / "intraday.json"
    cur = {}
    if path.exists():
        try:
            cur = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            cur = {}

    auto = arg not in PHASES  # "auto"(기본): 실행 시점 KST로 판정
    if auto:
        phase = resolve_phase(now, cur)
        if not phase:
            print(f"[skip] {tnow} KST — 캡처 구간 아님 또는 이미 캡처됨")
            _emit_output(False)
            return
    else:
        phase = arg

    stocks = []
    for item in PRIMARY:
        try:
            df = _hist(item["ticker"], period="1y")
            m = verify_change_base(df, item["ticker"], ta.compute_metrics(df) if df is not None else None)
            if not m:
                continue
            m.update(ticker=item["ticker"], name=item["name"])
            stocks.append({k: m.get(k) for k in STOCK_KEYS})
        except Exception as e:
            print(f"[warn] {item['ticker']}: {e}")
    if not stocks:
        print("[abort] 종목 데이터 없음")
        _emit_output(False, phase)
        return

    delayed = any(s.get("asof") != today for s in stocks)  # 휴장/지연이면 True
    if auto and all(s.get("asof") != today for s in stocks):
        # 오늘 봉 자체가 없음 = 휴장 추정 — 전일 데이터로 '오늘' 스냅샷을 쓰지 않는다.
        print(f"[skip] 오늘 봉 없음(휴장 추정, 최신 {stocks[0].get('asof')}) — 스냅샷 생략")
        _emit_output(False, phase)
        return

    market = {"kospi": quote("^KS11"), "krw": quote("KRW=X")}
    if not (market["kospi"] or market["krw"]):
        market = None

    # close: 미국 반도체 분석을 먼저 만들고, 그 결과에서 한국 프롬프트용 참고치(us_ctx)를
    # 뽑아 쓴다(NVDA/^SOX/TSM 이중 fetch 제거).
    us_ctx, us = [], None
    if phase == "close":
        us = build_us_semi(cfg, stocks)
        if us:
            by_ticker = {s["ticker"]: s for s in us["stocks"]}
            if "NVDA" in by_ticker:
                us_ctx.append({"name": "엔비디아", "change_pct": by_ticker["NVDA"]["change_pct"]})
            if us.get("sox"):
                us_ctx.append({"name": "필라델피아 반도체", "change_pct": us["sox"]["change_pct"]})
            if "TSM" in by_ticker:
                us_ctx.append({"name": "TSMC", "change_pct": by_ticker["TSM"]["change_pct"]})

    if phase == "close":
        prompt = close_prompt(tnow, stocks, market, us_ctx)
    else:
        prompt = light_prompt(PHASES[phase], tnow, stocks, market)
    body, engine = run_llm(prompt, cfg)
    if not body:
        body, engine = fallback_text(phase, stocks, market), "없음"
    print(f"phase={phase} engine={engine} delayed={delayed}")

    if cur.get("date") != today:
        cur = {"date": today, "snapshots": []}

    snap = {
        "phase": phase, "label": PHASES[phase], "time": tnow,
        "delayed": delayed, "engine": engine,
        "stocks": stocks, "read": body.strip(),
    }
    if phase == "close":
        snap["us_context"] = us_ctx

    # 다운그레이드 방지: 이번 호출이 폴백(없음)인데 같은 단계의 기존 실제 분석이 있으면,
    # 시세·지표만 갱신하고 분석문(read)은 기존 실제 분석을 유지한다(재실행이 실제→폴백으로 떨어지지 않게).
    if engine == "없음":
        prev = next((s for s in cur.get("snapshots", []) if s.get("phase") == phase and s.get("engine") not in (None, "없음")), None)
        if prev:
            snap["read"] = prev["read"]
            snap["engine"] = prev["engine"]
            print(f"[keep] {phase} 기존 실제 분석 유지(이번 LLM 폴백)")

    snaps = [s for s in cur.get("snapshots", []) if s.get("phase") != phase]
    snaps.append(snap)
    order = {"open": 0, "mid": 1, "close": 2}
    snaps.sort(key=lambda s: order.get(s["phase"], 9))
    cur.update(
        date=today,
        updated_kst=f"{today} {tnow}",
        market=market,
        snapshots=snaps,
        dataQuality=snapshot_quality(now, stocks, market, delayed),
    )

    # 한국장 마감 시, 직전 미국 반도체 세션을 한국과 연결지어 대략 분석
    if phase == "close" and us:
        prev_us = cur.get("us_semi")
        if us["engine"] == "없음" and prev_us and prev_us.get("engine") not in (None, "없음"):
            us["read"] = prev_us["read"]
            us["engine"] = prev_us["engine"]
            print("[keep] us_semi 기존 실제 분석 유지(이번 LLM 폴백)")
        cur["us_semi"] = us
        print(f"us_semi engine={us['engine']} stocks={len(us['stocks'])}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cur, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(f"saved {path} - {len(snaps)} snapshot(s)")
    _emit_output(True, phase)


if __name__ == "__main__":
    main()
