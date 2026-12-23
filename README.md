# 📈 반도체 중심 증시 트래커 (거의 무료 자동화)

🇰🇷 한국어 · 🇬🇧 [English](README.en.md)

[![Daily Stock Briefing](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml)
[![Korea Intraday](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

미국·한국 증시를 **하루 종일** 추적해 분석 리포트를 자동 생성·배포합니다. **반도체**(삼성전자·SK하이닉스 중심)에 집중하며, 한국장을 **장 시작·중간·종료**로 끊어 보고, 직전 **미국 반도체** 세션까지 연결지어 분석합니다.

**거의 0원 운영**: GitHub Actions(실행·무료) + Gemini 무료 티어(분석, thinking 켬) + GitHub Pages(호스팅·무료). 더 깊은 분석이 필요하면 `config.yaml`에서 Claude Opus 4.8(유료, 월 ~$3~4 · **Claude MAX 구독과는 별도 결제**)로 전환 가능.

🔗 **라이브**: https://moriochoradio.github.io/stock-briefing/

**기술 스택**: Python(yfinance, Google News RSS, pandas/numpy) · Gemini API(3.8 Flash, thinking) / Claude Opus 4.8(옵션) · Astro 5 · Tailwind CSS 4 · TradingView lightweight-charts · Lucide

## 하루 사이클 (KST, 평일)

| 시점 | 워크플로 | 내용 |
|---|---|---|
| 🌅 **07:10~** | `daily.yml` | 밤사이 **미국장** 모닝 브리핑 (화~토, 미국장 있는 날만) |
| 🟢 **09:30~11:00** | `intraday_kr.yml` (open) | 한국장 **개장** 스냅샷 |
| 🟡 **11:30~14:00** | `intraday_kr.yml` (mid) | **장중** 스냅샷 |
| 🔴 **15:35~** | `intraday_kr.yml` (close) | 한국장 **마감 심층 리포트** + **미국 반도체 연결 분석** |

> 개장·장중은 가벼운 스냅샷(시세·지표 변화·짧은 읽기), 마감은 풀 심층 리포트. GitHub cron은 혼잡 시 **수 시간까지 지연**될 수 있어, cron을 촘촘히 걸어두고 각 실행이 **실제 도착한 KST 시각**으로 phase(개장/장중/마감)를 스스로 판정합니다 — 구간 밖·중복·휴장(오늘 봉 없음)이면 LLM 호출 없이 즉시 스킵. 시세는 yfinance 기준 한국 주식 **약 15~20분 지연**입니다.

## 주요 화면 (메인)

- **시점 반응형 Hero** — 개장 전/오전장/오후장/마감/마감 후에 따라 하늘·해 색과 라벨이 바뀌고, 한국장 최신 시세를 반영 (브라우저에서 KST로 실시간 보정)
- **오늘 한국장 타임라인** — 개장→장중→마감 스냅샷이 하루 동안 채워지며, 삼성·SK하이닉스 기술적 지표(추세·RSI·MACD…) + LLM 분석
- **반도체 양대 추이** — 삼성·SK하이닉스 인터랙티브 차트(가격 + 이동평균 SMA20/60/120)
- **미국 반도체 연결** — 엔비디아·AMD·마이크론·TSMC·브로드컴·ASML + 필라델피아 반도체지수(SOX), 한국장과의 연결고리(디커플링·HBM 수요 등) 분석
- **데이터 상태 패널** — 수집 시각·실제 시세 기준일·종목 수집 완전성·지연 가능성을 메인과 대시보드에서 즉시 표시. 휴장·지연 때 전일 시세가 오늘 데이터처럼 보이지 않게 설계
- **검증 가능한 브리핑** — 기사 제목에 안정적 근거 ID를 부여하고, LLM이 실제로 인용한 기사만 본문 끝의 클릭 가능한 `기사 근거` 섹션에 연결
- 그 외 — 오늘의 브리핑, 주요 헤드라인, 시장 분위기(공포·탐욕 지수), 관심종목 시세 카드, 지수 차트
- **Market Focus** — 히어로 아래에서 국내 반도체의 기술 지표·미국 반도체 흐름·시장 심리를 세 장의 관찰 카드로 요약. 별표로 고정한 종목은 이 브라우저에만 저장해 빠르게 필터링
- **반도체 상대 강도** — 삼성전자와 SK하이닉스를 동일 기준점(100)으로 정규화하여 1개월·3개월·6개월·1년 성과 차이를 정확히 비교
- **나의 관찰 데스크** — 수집 대상 안에서 최대 8개 종목을 브라우저에만 저장해 개인 데스크로 구성. 5·10·20개 기록 성과와 설정한 당일 변동폭 기준을 함께 비교하며, 서버 계정·개인정보·푸시 알림은 사용하지 않음
- **Market Replay** — AI 컴퓨팅·메모리·제조·장비 종목군을 해당 기간의 첫 종가 `100`으로 정규화해 1개월·3개월·6개월·1년 가격 변화의 상대적 흐름을 비교
- **Ecosystem Pulse** — 미국 AI·제조장비·글로벌 메모리·국내 메모리 종목군의 일간 등락률을 한 화면에서 비교. 연결선은 인과관계가 아닌 관찰 경로이며, 수집된 종목만 단순 평균으로 반영
- **아카이브 시장 기록 비교** — 아카이브에서 두 수집 날짜를 직접 선택해 코스피·나스닥·AI 컴퓨팅·메모리 주요 종목의 종가 변화와 변화폭 상위를 회고. 날짜별 브리핑 해석과 가격 기록을 분리해 검토
- **나의 기록 렌즈** — 개인 데스크의 브라우저 저장 관심종목을 아카이브로 연결해, 같은 두 수집일의 종가 변화만 따로 비교. 설정은 서버에 전송하지 않음
- **브리핑·뉴스 변화 비교** — 구조화된 주제 언급과 보존된 이벤트 헤드라인을 기준으로 새로 부각·반복·약화된 항목을 표시. 중요도·사실성·원인·예측을 자동 판정하지 않음
- **관찰 규칙 라이브러리** — 개인 관심종목의 당일 변동폭·기간 모멘텀·방향 일치 여부를 화면에서만 조합해 확인. 자동 매매·알림·성과 예측 없음
- **이벤트 기록 타임라인** — 수집 시점의 기사 카테고리·출처·링크를 일자별로 누적. 기능 도입일 이후부터 기록을 쌓으며 가격 인과관계를 주장하지 않음
- **주간·월간 회고** (`/reviews`) — 수집 종가 첫·마지막 값의 단순 비교와 당시 이벤트 기록으로 결정론적으로 생성. 매일 최신 기간을 갱신
- **인텔리전스 맵 UI** — Hero 아래 빠른 탐색 레일과 `전체/핵심만` 밀도 전환을 제공. 읽기 모드는 브라우저에만 저장
- **대시보드** (`/dashboard`) — 벤토 그리드, 섹터 히트맵 · **아카이브** — 날짜별 과거 브리핑

## 동작 구조

**스크립트** (`scripts/`)
- `fetch_data.py` — yfinance 시세 + Google News RSS + CNN 공포·탐욕지수 수집 → `sentiment/series/news/history.json`, `event_ledger.json`, `quality.json`(수집 완전성·기준일·출처)
- `generate_reviews.py` — 가격 수집 스냅샷의 첫·마지막 종가와 이벤트 기록만 사용해 `reviews/weekly`, `reviews/monthly` 회고를 결정론적으로 생성
- `seed_event_ledger.py` — 기존 공개 뉴스 스냅샷으로 이벤트 기록을 최초 초기화하는 일회성 스크립트
- `generate.py` — 모닝 브리핑 LLM 작성 → `briefings/날짜.md`. 엔진 호출은 `run_llm()`로 분리(재시도·엔진 폴백 내장, 인트라데이와 공유)하며, 허용된 뉴스 근거 ID만 남기고 클릭 가능한 출처를 생성
- `intraday_kr.py` — 한국장 개장/장중/마감 + (마감 시) 미국 반도체 분석 → `site/src/data/intraday.json`. 스냅샷별 수집 완전성·기준일·지연 상태를 함께 기록하며, LLM 실패해도 기존 실제 분석을 보존(다운그레이드 방지)
- `ta.py` — 공유 기술적 지표(RSI·MACD·ATR·SMA·볼린저·추세판정)
- `deep_report.py` — 로컬용 단발 심층 리포트(matplotlib 차트 PNG, `reports/`는 gitignore)

**워크플로** (`.github/workflows/`)
- `daily.yml` — 22:10 UTC(07:10 KST) 모닝 브리핑. 데이터·브리핑 생성 후 현재 주간·월간 회고와 이벤트 기록도 함께 갱신
- `intraday_kr.yml` — 30분 간격의 촘촘한 cron. PHASE는 스크립트가 실행 시점 KST로 자동 판정(`auto`) — cron 지연에도 라벨과 데이터가 어긋나지 않음. 캡처 없으면 커밋·빌드·배포 스킵
- 데이터 수집·분석은 독립 실행하고, **Pages 배포 job만** 공통 `pages-deploy` 대기열에서 직렬화. 배포 직전 `main`을 다시 checkout해 오래된 워크플로 SHA 배포를 방지하며, push 재시도 루프·Pages 1회 재시도·pip/npm 캐시를 유지

```
GitHub Actions → fetch/generate/intraday(Python) → *.json·*.md 커밋 → Astro 빌드 → GitHub Pages 배포
```

> 정기 실행(cron) 외에 **main에 코드를 push**하면 사이트가 재빌드·배포됩니다(데이터 수집·LLM은 건너뛰어 쿼터 절약).

## 왜 이렇게 만들었나 — 기술 선택 Q&A

**Q. 왜 서버 없는 정적 사이트 + GitHub Actions인가?**
A. 데이터가 하루 3~4번(모닝·개장·장중·마감)만 바뀌므로 요청마다 렌더링할 서버가 필요 없습니다. Actions가 cron 스케줄링·시크릿 관리·실행·배포(Pages)를 한 곳에서 무료로 해결하고, 결과물이 커밋으로 남아 히스토리 추적까지 됩니다 — 서버·DB 비용 0원에 장애 지점도 사라집니다.

**Q. GitHub cron은 수 시간씩 지연되는데 어떻게 정시성을 확보했나?**
A. 시각을 믿는 대신 30분 간격으로 cron을 촘촘히 걸고, 각 실행이 **실제 도착한 KST 시각**으로 phase(개장/장중/마감)를 스스로 판정하게 했습니다. 구간 밖·중복·휴장이면 LLM 호출 없이 즉시 스킵해 지연이 와도 라벨과 데이터가 어긋나지 않습니다.

**Q. 왜 기본 LLM이 Gemini 무료 티어인가?**
A. "거의 0원 운영"이 프로젝트 전제라 무료 티어에 thinking(추론)까지 지원하는 Gemini Flash를 기본으로 삼았습니다(처음엔 2.5 Flash, 2026-12-01 종료를 앞두고 11-16에 3.8 Flash로 교체). 더 깊은 분석이 필요하면 `config.yaml` 한 줄로 Claude Opus로 전환되도록 엔진 호출을 `run_llm()`으로 추상화했습니다.

**Q. LLM API가 실패하면 사이트가 깨지지 않나?**
A. `run_llm()`에 재시도(최대 6회)와 엔진 폴백을 내장했고, 그래도 실패하면 데이터 요약으로 대체합니다. 인트라데이는 폴백 시 **기존 실제 분석을 보존**해 좋은 결과가 나쁜 결과로 덮이는 다운그레이드를 막았습니다.

**Q. 데이터 소스는 왜 yfinance·Google News RSS·CNN 공포탐욕지수인가?**
A. 셋 다 API 키 없이 무료로 쓸 수 있어 무료 운영 원칙에 맞습니다. 한국 주식 시세가 약 15~20분 지연되는 한계는 실시간 매매용이 아닌 분석 리포트라는 목적상 감수할 수 있다고 판단했습니다.

**Q. 왜 Astro인가?**
A. 콘텐츠 중심 정적 사이트에 맞게 기본 출력이 JS 없는 순수 HTML이라 빠르고, 필요한 곳(TradingView lightweight-charts 인터랙티브 차트, Hero의 KST 실시간 보정)에만 클라이언트 스크립트를 얹는 구조가 이 프로젝트와 정확히 맞았습니다.

## 배포 방법

1. **레포 만들기** — GitHub New repository → 이름 `stock-briefing`, **Public** (Actions 무료 무제한).
2. **코드 푸시**:
   ```bash
   cd stock-briefing-web
   git init && git add -A && git commit -m "init"
   git branch -M main
   git remote add origin https://github.com/<아이디>/stock-briefing.git
   git push -u origin main
   ```
3. **Gemini API 키 발급 (무료, 카드 불필요)** — https://aistudio.google.com/apikey  ⚠️ 결제 등록 시 무료 티어가 사라짐.
   > 더 깊은 분석을 원하면 대신 **Anthropic 키**(https://console.anthropic.com/, 유료·월 ~$3~4 · Claude MAX 구독과 별도)를 발급하고 `config.yaml`의 `llm.provider`를 `"anthropic"`으로.
4. **시크릿 등록** — Settings → Secrets and variables → Actions → New repository secret
   - `GEMINI_API_KEY` (기본 엔진: Gemini 3.8 Flash)
   - (선택) `ANTHROPIC_API_KEY` + `config.yaml`의 `provider: anthropic` → Claude Opus 4.8
   - ⚠️ 워크플로 파일(`.github/workflows/`)을 수정·push하려면 토큰에 **`workflow` 스코프**가 필요합니다(`gh auth refresh -s workflow`).
5. **Pages 켜기** — Settings → Pages → Source: **GitHub Actions**.
6. **테스트 실행** — Actions 탭 → "Daily Stock Briefing" 또는 "Korea Intraday Snapshot"(입력 `phase`) → Run workflow → `https://<아이디>.github.io/stock-briefing/`.

## 커스터마이징

| 바꾸고 싶은 것 | 위치 |
|---|---|
| 관심종목·뉴스 키워드·LLM 엔진(`provider`)·모델·thinking 예산 | `config.yaml` |
| 점검 구간(개장/장중/마감) | `scripts/intraday_kr.py`의 `WINDOWS` (cron은 `intraday_kr.yml`, UTC = KST−9h) |
| 모닝 브리핑 시각 | `.github/workflows/daily.yml`의 cron(여러 번) + 판정은 `scripts/briefing_gate.py` |
| 브리핑·인트라데이 톤·구성(프롬프트) | `scripts/generate.py`, `scripts/intraday_kr.py` |
| 한국장 심층/미국 분석 대상 종목 | `scripts/intraday_kr.py`의 `PRIMARY`/`US_SEMI` |
| 사이트 디자인 | `site/src/` (Astro 컴포넌트·CSS) |

로컬 미리보기: `cd site && npm install && npm run dev` · 로컬 심층 리포트: `pip install -r requirements.txt && python scripts/deep_report.py`

## 참고

- 시세 카드·차트는 워크플로가 1회 이상 실행돼 데이터가 쌓이면 표시됩니다.
- 레포 이름을 `<아이디>.github.io`로 만들 경우 `daily.yml`의 `BASE_PATH`를 `"/"`로 수정.
- Gemini 무료 티어가 일시적으로 과부하(503)일 때가 있어, LLM 호출은 재시도(최대 6회)하고 그래도 실패하면 데이터 요약으로 안전하게 대체합니다(다음 실행에서 실제 분석으로 자동 복구).
- 본 리포트는 **투자 권유가 아닌 정보 제공**입니다. 데이터 출처: Yahoo Finance(yfinance), Google News, CNN Fear & Greed.

## 개발 (Claude Code)

이 레포는 [Claude Code](https://claude.com/claude-code)로 개발·유지보수합니다. 작업 규칙은 `CLAUDE.md` 참고.
핵심: **push 전 항상 `git pull --rebase`** (봇이 매일·장중 커밋하므로).

## 라이선스

[MIT](LICENSE)
