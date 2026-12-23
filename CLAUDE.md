# 프로젝트 가이드 (Claude Code용)

GitHub Actions가 하루 4회(🌅07:00 밤사이 미국장 + 한국장 🟢09:10 개장·🟡12:30 장중·🔴15:40 마감) **반도체 중심** 증시 분석을 생성해 GitHub Pages로 배포하는 프로젝트. 마감엔 한국 심층 리포트 + 미국 반도체 연결 분석까지.
라이브: https://moriochoradio.github.io/stock-briefing/

## 구조

- `scripts/fetch_data.py` — yfinance 시세 + Google News RSS 수집 → `data.json`, 히스토리를 `site/src/data/history.json`에 누적. 한국 시장 티커(.KS/.KQ/^KS11)는 17:00 KST 전이면 오늘 장중 봉을 빼고 직전 완결 봉을 종가로 기록(`_completed_bars` — history·series·섹터 공통, 인트라데이는 장중 봉이 목적이라 `_hist` 직접 사용)하고, 예전 장중가 저장분은 같은 실행의 series로 자가 교정(`repair_kr_closes`). 뉴스는 최근 `news_max_age_hours`(기본 72h) 이내만, 0건이면 `[warn]`. Yahoo가 기대 세션 봉을 빼거나 NaN으로 주면 `_hist`가 먼저 `_fill_close`로 채우고(같은 응답의 정규장 공식 종가 → 미국만 시간별 시세, 후자는 `close_source: hourly`로 표시), 못 채우면 2회 재시도하고, 그래도 없으면 직전 봉을 **실제 날짜로** 쓰며 `annotate_lag`가 같은 시장 대비 밀린 티커만 `lagging`으로 표시(브리핑·사이트에 기준일 명시, 알림 아님). 등락 기준은 `prev_close_base`로 직전 세션 종가 확인.
- `scripts/generate.py` — 모닝 브리핑(밤사이 미국장). LLM(기본 Gemini 3.8 Flash + thinking — Gemini 3 계열은 `gemini_thinking_level`, 2.x는 `gemini_thinking_budget`, 옵션 Claude Opus 4.8) → `briefings/YYYY-MM-DD.md`. 엔진 선택은 `config.yaml`의 `llm.provider`. 엔진 호출은 `run_llm()`로 분리(인트라데이와 공유). 시세+시장분위기(공포탐욕·섹터)+뉴스 주입. Gemini 모델은 **자가 선택**(`call_gemini`: 설정 모델 → `/models` 목록의 최신 정식 flash → flash-lite → 그 외 flash, 404/모델 오류면 다음 후보, 성공 모델은 런 동안 고정) — 실제 사용 모델과 '사람 조치 필요' 알림은 `quality.json`의 `llm`에 기록. 과부하(503 등)와 **응답 없음(시간 초과·연결 끊김)** 은 다른 후보로 최대 3번 넘기고, 호출 하나 9분·한 실행 15분 한도(`_GEMINI_CALL_BUDGET_S`/`_GEMINI_RUN_BUDGET_S`)를 넘으면 데이터 요약으로 저장한다 — 워크플로 `timeout-minutes`(25)보다 짧게 유지할 것(테스트가 확인).
- `scripts/intraday_kr.py` — **한국장 인트라데이**(개장/장중/마감) 점검. PHASE=auto(기본)|open|mid|close. **auto는 실행 시점 KST로 phase 판정**(`WINDOWS` 구간) — GitHub cron이 수 시간 지연돼도 라벨·데이터가 어긋나지 않음. 구간 밖/이미 캡처/휴장(오늘 봉 없음)이면 스킵하고 `GITHUB_OUTPUT`에 `captured=false`를 내보내 후속 커밋·빌드·배포도 스킵. 삼성·SK하이닉스 지표 + LLM 분석 → `site/src/data/intraday.json`(당일 타임라인 누적, 날짜 바뀌면 리셋). close는 풀 심층 리포트 + **미국 반도체 연결 분석**(`PRIMARY`/`US_SEMI`). LLM이 폴백이면 **기존 실제 분석을 보존**(다운그레이드 방지). 시세는 yfinance(한국 ~15~20분 지연), 조회는 `fetch_data._hist()` 공유(재시도 + `auto_adjust=False` 통일).
- `scripts/ta.py` — 공유 기술적 지표(RSI·MACD·ATR·SMA·BB·추세판정). `compute_metrics(df)`. (`deep_report.py`도 이걸 import — 중복 금지.)
- `scripts/deep_report.py` — 로컬용 단발 심층 리포트(차트 PNG 포함, matplotlib). `reports/`는 gitignore.
- `site/` — Astro 5 + Tailwind 4 + lightweight-charts + Lucide. 정적 빌드 → GitHub Pages. 메인 컴포넌트: `Hero.astro`(시점 반응형, `data-phase`를 브라우저 KST로 보정) · `IntradayTimeline.astro`(intraday.json) · `StockCharts.astro`(series.json 인터랙티브 차트) · `UsSemiReport.astro`(intraday.json의 `us_semi`).
- `scripts/health_check.py` — '사람 조치 필요'(LLM 키 인증 실패·쓸 모델 없음·키 미설정, 시세 그룹 3일 연속 0건 — `quality.json`의 `llm.alerts`/`zeroStreaks`)만 골라 출력. 일시 오류(429/5xx·하루짜리 누락)는 대상 아님.
- `scripts/briefing_gate.py` — 모닝 브리핑을 지금 만들지 판정(표준 라이브러리만). 화~토 KST, 미국장 마감 30분 뒤부터 오늘 브리핑이 없으면 만들고, AI 분석이 빠졌으면 15시 전까지 다시 시도(사람 조치가 필요한 상태면 안 함).
- `.github/workflows/daily.yml` — 모닝 브리핑. GitHub 예약이 3~5시간 밀려 **30분 간격으로 여러 번 걸고**(02:10~12:40 KST, 화~토) 문지기가 통과시킨 실행만 생성·커밋·배포. 수동 실행은 항상 생성. 마지막 `alert` job이 커밋·배포 뒤 health_check 알림이 있을 때만 `::error::` + exit 1(실패 메일). 의존성은 버전 고정 대신 재시도 + 컴파일 패키지 휠 전용 설치.
- `.github/workflows/intraday_kr.yml` — **30분 간격 촘촘한 cron**(지연 대비 전일 저녁 발화분 포함). 스크립트가 `auto`로 phase를 판정하고, `steps.snap.outputs.captured`가 true일 때만 커밋·빌드·배포. 둘 다 `pages` concurrency 공유 + pip/npm 캐시.

## 반드시 지킬 규칙

1. **push 전에 항상 `git pull --rebase origin main`** — Actions 봇이 매일 원격에 커밋하므로 그냥 push하면 거부됨. 충돌 시 `briefings/`와 `site/src/data/history.json`은 원격(봇) 버전 우선.
2. **base 경로 유지** — `astro.config.mjs`의 `BASE_PATH`/`SITE_URL` 환경변수 구조와 내부 링크의 base 처리(`import.meta.env.BASE_URL` + 트레일링 슬래시 보정)를 깨뜨리지 말 것.
3. **완전 무료 운영** — 기본 엔진은 Gemini 무료 티어. 실행(GitHub Actions)·호스팅(GitHub Pages)도 무료, 정적 빌드 유지. 새 유료 서버·DB 추가 금지. (Claude Opus 4.8 옵션은 유료 API — Claude MAX 구독과 별도 결제 — 이며 `config.yaml` `provider: anthropic`로 켠다.)
4. **검증 후 커밋** — 사이트 변경 시 `cd site && npm install && npm run build` 통과 확인. 스크립트 변경 시 `python -m py_compile`.
5. 시세 카드·차트는 데이터가 쌓여야 표시됨 — 데이터 없다고 버그 아님.
6. **워크플로 파일 push엔 `workflow` 스코프** 필요 — `.github/workflows/*` 수정 후 push가 거부되면 `gh auth refresh -s workflow`.
7. **LLM 견고성 유지** — 엔진 호출은 `run_llm()`(재시도·엔진 폴백). 인트라데이는 LLM 폴백 시 기존 실제 분석 보존. 이 안전장치를 깨지 말 것.

## 자주 하는 작업

- 관심종목·뉴스 키워드·LLM 엔진(`provider`)·모델·thinking 예산: `config.yaml`
- 한국 심층/미국 분석 대상 종목: `scripts/intraday_kr.py`의 `PRIMARY`/`US_SEMI`
- 브리핑·인트라데이 톤·구성(프롬프트): `scripts/generate.py`, `scripts/intraday_kr.py`
- 점검 구간(개장/장중/마감): `scripts/intraday_kr.py`의 `WINDOWS` · cron: `intraday_kr.yml`/`daily.yml` (UTC = KST−9h)
- 인터랙티브 차트 대상: `site/src/components/StockCharts.astro`의 `TARGETS`
