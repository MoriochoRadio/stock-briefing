<img src="docs/readme/banner.png" width="100%" alt="stock-briefing — 반도체 중심 미국 · 한국 증시 자동 브리핑. 1인 개인 프로젝트, 2026.06 ~ 12, Claude Code로 개발, 숫자는 2026-12-23 기준. 브리핑 143건(2026-06-12부터 자동 생성), 한국장 점검 289건(개장 69 · 장중 106 · 마감 114), AI 해설 129 / 143(나머지 14건은 시세 표만). 오른쪽은 배포된 사이트의 홈 화면">

<div align="center">

[![Daily Stock Briefing](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml) [![Korea Intraday Snapshot](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Astro](https://img.shields.io/badge/Astro-5-BC52EE?logo=astro&logoColor=white) ![Gemini](https://img.shields.io/badge/Gemini_API-3.8_Flash-4285F4?logo=googlegemini&logoColor=white)

**바로 보기 → [moriochoradio.github.io/stock-briefing](https://moriochoradio.github.io/stock-briefing/)**

**한국어** | [English](README.en.md)

</div>

> [!IMPORTANT]
> 혼자 운영하는 개인 자동화 프로젝트입니다. 코드는 AI 코딩 도구(Claude Code)로 만들었고, 내가 한 일과 AI가 한 일은 [아래](#ai와-나눈-일)에 나눠 적었습니다. 브리핑과 해설은 AI가 자동으로 쓴 글이라 투자 조언이 아니며, 시세는 Yahoo Finance의 지연 시세(한국 주식 약 15 ~ 20분)입니다.

## 한눈에 보기

<table>
<tr><th width="110" align="left">기획 의도</th><td>반도체 주식을 공부하는 단계에서, 밤사이 미국장과 한국장의 하루 흐름을 서버를 따로 두지 않고 매일 같은 틀로 받아 보자</td></tr>
<tr><th align="left">기간 · 인원</th><td>2026.06 ~ 12 · 1인 · 개인 프로젝트 (예약 실행은 2026-12-23에도 돌고 있음)</td></tr>
<tr><th align="left">기술</th><td>Python 3.12 · yfinance · Gemini API · GitHub Actions · Astro 5 · Tailwind CSS 4 · GitHub Pages</td></tr>
<tr><th align="left">내 역할</th><td><b>주제(반도체 · 관심 종목)와 무료 운영 조건을 정해 AI 코딩 도구에 맡기고, 실행 결과를 확인한 뒤 반영 · API 키와 배포 설정</b></td></tr>
<tr><th align="left">주요 결과</th><td>아침 브리핑 <b>143건</b> · 한국장 점검(개장 · 장중 · 마감 때 삼성전자 · SK하이닉스 지표를 기록하고 AI 해설을 붙임) <b>289건</b>이 자동으로 만들어져 사이트에 배포됨 (2026-06-12 ~ 12-23)<br>AI 해설은 브리핑 143건 중 <b>129건</b> · 점검 289건 중 <b>266건</b>, 나머지(14건 · 23건)는 AI 호출이 실패해 시세 표 · 지표와 기본 문장만<br>단위 테스트 <b>55개</b> 통과 · 사이트 185쪽 빌드 (2026-12-23까지의 기록으로 12-24 로컬에서 확인)</td></tr>
</table>

<p align="center">
<a href="#1-왜-만들었나">왜 만들었나</a> ·
<a href="#2-무엇을-하나">무엇을 하나</a> ·
<a href="#3-어떻게-만들었나">어떻게 만들었나</a> ·
<a href="#4-결과와-한계">결과와 한계</a> ·
<a href="#5-리뷰">리뷰</a> ·
<a href="#코드와-실행">코드와 실행</a>
</p>

## 1. 왜 만들었나

미국장은 한국 시간으로 새벽에 끝나고 한국장은 낮에 열려, 두 시장을 이어서 보려면 아침과 낮에 따로 시세와 기사를 찾아봐야 합니다. 보유 종목 없이 반도체 주식을 공부하는 단계라, 숫자와 함께 용어 풀이가 붙은 설명이 필요했습니다.

| 문제 | 지금은 | 이 프로젝트는 |
|---|---|---|
| **시간이&nbsp;다른 두&nbsp;시장** | 미국장 마감과 한국장을 따로 찾아봐야 이어짐 | 아침에 밤사이 미국장을, 낮에 한국장 개장 · 장중 · 마감을 같은 틀로 기록하고 마감 때 미국 반도체와 이어 봄 |
| **운영&nbsp;비용** | 하루 서너 번만 바뀌는 내용에 서버 · DB를 두면 비용이 듦 | GitHub Actions · GitHub Pages · 키가 필요 없는 공개 데이터를 쓰고 Gemini는 무료 등급 키를 쓰도록 설정해 서버 없이 돌림 |
| **AI의&nbsp;지어내기** | AI에게 시장 해설을 맡기면 없는 수치나 기사를 쓸 수 있음 | 수집한 시세와 헤드라인만 주고, 인용한 기사는 번호와 원문 링크로 남김. 실패하면 표만 싣고 그렇게 표시 |

## 2. 무엇을 하나

지수 · 관심 종목 · 업종 ETF(업종별 종목을 묶은 상품) 38개의 시세와 검색어 8개의 기사 헤드라인, 공포 · 탐욕 지수를 넣으면, 아침 브리핑 한 편과 한국장 개장 · 장중 · 마감 점검 기록이 나와 사이트에 올라갑니다.

<img src="docs/readme/screens.png" width="100%" alt="배포된 사이트의 실제 화면 세 장(모바일 너비, 2026-12-24 촬영). 1번 홈 시장 한눈에: 상단에 AI 분석 · Gemini 3.5 Flash-Lite 표시, 코스피 · 나스닥 지수와 하루 네 번 점검 요약, 07:00 밤사이 미국장, 09:10 개장은 기록 없음, 12:30 장중은 13:43 관측, 15:40 마감은 20:58 관측. 2번 2026-12-22 아침 브리핑: 1분 요약 목록의 첫 세 항목, 세 번째 항목 끝에 기사 번호 N08, N18. 3번 2026-12-23 한국장 점검: 삼성전자 · SK하이닉스의 현재가 · 등락 · 추세 · RSI 표와 Gemini가 쓴 해설. 탭 줄과 표는 모바일 너비에서 옆으로 넘겨 보는 영역이라 오른쪽 끝이 가려져 있음">

<p align="center"><sub>홈의 09:10 개장 칸이 "기록 없음"인 것은 그날 개장 시간대에 시작된 실행이 없었기 때문입니다 (3절의 표). 화면의 Gemini 3.5 Flash-Lite는 설정 모델(3.8 Flash) 호출이 되지 않을 때 넘어가는 대체 모델입니다.</sub></p>

| 쓰는 사람 | 할 수 있는 일 |
|---|---|
| **반도체&nbsp;주식을 공부하는&nbsp;개인** | 아침에는 밤사이 미국장 요약과 용어 풀이를 읽고 문장 끝 번호로 근거 기사를 열어 봄. 낮에는 한국장 점검을, 나중에는 아카이브와 주간 · 월간 회고를 봄 |
| **저장소를&nbsp;가져다 쓰는&nbsp;사람** | `config.yaml`에서 관심 종목 · 검색어 · 모델을 바꾸고 자기 키를 넣어 같은 방식으로 돌림 ([배포 방법](docs/프로젝트_기록.md#배포-방법)) |

## 3. 어떻게 만들었나

예약된 실행이 도착하면 지금이 어느 시점인지부터 판정하고, 수집 → AI 해설 → 기록 커밋 → 사이트 배포 순서로 진행합니다. 서버와 DB가 없고 결과는 모두 커밋으로 남습니다.

```mermaid
flowchart LR
    R[주제 · 요구사항<br/>반도체 · 무료 운영] --> S[예약 실행<br/>GitHub Actions]
    K[API 키 · 배포 설정] --> S
    S --> G[지금 만들지 판정<br/>도착한 시각 기준]
    G --> F[시세 · 기사 수집<br/>yfinance · Google News]
    F --> L[AI 해설<br/>Gemini · 실패하면 표만]
    L --> C[기록 커밋<br/>md · json]
    C --> B[사이트 빌드<br/>Astro]
    B --> P[배포<br/>GitHub Pages]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class R,K mine
    class S,G,F,L,C,B,P plain
```

<p align="center"><sub>빨간 굵은 테두리 = 내가 정하거나 설정한 부분 · 회색 = AI 코딩 도구로 만든 자동 단계</sub></p>

### AI와 나눈 일

| | 맡은 일 |
|---|---|
| **AI&nbsp;코딩&nbsp;도구** | 수집 · 브리핑 · 한국장 점검 스크립트, 워크플로, 사이트 화면, 테스트 작성, 장애 원인 조사와 수정 (사람이 올린 커밋 68개 중 58개에 Claude 공동 작성 표시, 표시가 없는 10개 중 6개는 쓴 도구의 기록이 없음) |
| **나** | 주제(반도체 · 관심 종목)와 요구사항 · 무료 운영 조건을 정함, AI가 만든 코드를 실행해 확인한 뒤 반영, Gemini API 키 등록과 GitHub Pages 설정 |

<table>
<tr><th width="70" align="left">상황</th><td>GitHub Actions의 예약 실행은 정한 시각보다 몇 시간씩 늦게 시작됩니다. 개장 점검을 받는 시간대(09:30 ~ 11:00)와 다음 시간대(11:30 ~) 사이가 비어 있어 그 틈에 도착한 실행은 아무것도 남기지 않았습니다. 2026-07-07부터 4주(평일 20일) 동안 개장 점검이 0건이었고, 그중 12일은 실행이 그 30분 틈에 도착한 날이었습니다. 나머지 8일은 11:30 이후에 도착해 장중 점검으로 기록됐습니다.</td></tr>
<tr><th align="left">한 일</th><td>AI 코딩 도구(Claude Code)로 커밋 기록에서 빠진 날을 세어 원인을 찾고, 각 시간대의 끝을 다음 시간대의 시작까지 늘려 틈을 없앴습니다 (2026-08-03, 개장 09:30 ~ 11:30).</td></tr>
<tr><th align="left">결과</th><td>다음 날부터 개장 점검이 다시 기록됐습니다. 08-04 ~ 12-23에 점검이 기록된 96일 중 <b>61일</b>(수동 실행 1일 포함)에 개장 점검이 남았고, 그중 8일은 11:00 이후에 도착해 예전 시간대라면 빠졌을 날입니다. 나머지 35일 중 34일은 개장 시간대에 시작된 예약 실행이 없어 여전히 빠졌습니다. 남은 하루(11-23)는 09:35에 실행이 시작됐는데도 기록이 남지 않았고 원인은 확인하지 못했습니다.</td></tr>
</table>

## 4. 결과와 한계

| 항목 | 결과 |
|---|---|
| 아침&nbsp;브리핑 | **143건** (2026-06-12 ~ 12-23). 129건에 AI 해설, 14건은 시세 표와 헤드라인만 |
| 한국장&nbsp;점검 | **289건** (2026-06-23 ~ 12-23, 날짜 · 시점 기준): 개장 69 · 장중 106 · 마감 114. 266건에 AI 해설, 23건은 AI 호출이 실패해 지표와 기본 문장만. 7건은 예약이 아니라 수동으로 돌린 실행에서 나옴(첫날 06-23의 3건 포함). 같은 점검을 다시 기록한 커밋 10개는 세지 않음. 사이트에는 그날 점검만 남고 지난 점검은 커밋 기록에 있음 |
| 기사&nbsp;근거 | 2026-08-13 이후 브리핑 93건 중 **78건**에 기사 번호와 원문 링크 목록 |
| 예약&nbsp;실행 | 아침 브리핑 144회 중 **141회**, 한국장 점검 872회 중 **851회**가 오류 없이 끝남 (2026-12-23까지, 만들 것이 없어 건너뛴 실행 포함) |
| 테스트 · 빌드 | 단위 테스트 **55개** 통과 · 사이트 **185쪽** 빌드 (2026-12-23까지의 기록으로 12-24 로컬에서 확인) |

> [!WARNING]
> **한계** — 예약 실행은 정한 시각에 돌지 않습니다. 07:10(KST) 예약의 실제 시작은 2026년 11월에 중앙값 5시간 4분, 12월(1 ~ 23일)에 11시간 39분 늦었고, 12-23에 바꾼 방식(30분 간격으로 여러 번 예약)은 결과가 아직 쌓이지 않았습니다. 모델을 Gemini 3.8 Flash로 바꾼 뒤(11-17 ~ 12-23) 브리핑 25건 중 14건은 AI 호출이 실패해 표만 실렸습니다. AI가 쓴 해설을 사람이 검수한 기록은 없고, 시세는 Yahoo Finance 한 곳의 지연 시세이며, 테스트는 워크플로에서 자동으로 돌지 않습니다.

## 5. 리뷰

여섯 달 동안 여러 번 고친 문제는 늦게 도착하는 예약 실행(GitHub Actions), 최신 날짜가 비어서 오는 시세(Yahoo Finance), 실패하는 AI 호출(Gemini)이었고, 늦게 온 실행을 받아 주지 못한 이 저장소의 시간대 판정과 종가 저장도 함께 고쳤습니다. 고친 방법은 다른 경로(여러 번 건 예약 · 다른 모델 · 공식 종가)로 다시 시도하게 하고, 그래도 없으면 **전날 값을 채우지 않고 "기록 없음" · 기준일을 그대로 보여 주는 것**이었으며, 예약 지연과 AI 호출 실패는 아직 남아 있습니다.

**다시 한다면** 단위 테스트를 push할 때마다 워크플로에서 자동으로 돌리겠습니다.

## 코드와 실행

| 위치 | 내용 |
|---|---|
| [`scripts/`](scripts/) | 수집(`fetch_data.py`) · 브리핑(`generate.py`) · 한국장 점검(`intraday_kr.py`) · 실행 판정(`briefing_gate.py`) |
| [`.github/workflows/`](.github/workflows/) | 예약 실행 2개: 아침 브리핑(`daily.yml`) · 한국장 점검(`intraday_kr.yml`) |
| [`site/`](site/) | Astro 사이트 (홈 · 분석 · 대시보드 · 아카이브 · 회고) |
| [`briefings/`](briefings/) · [`reviews/`](reviews/) | 봇이 만든 브리핑 143건 · 스크립트가 만든 주간 회고 29건 · 월간 회고 7건 (2026-12-23 기준. 회고 36건 중 처음 13건은 2026-08-13 회고 기능을 넣은 커밋에 함께 들어왔고 그중 2건은 그 뒤 봇이 다시 씀, 나머지 23건은 봇이 만듦) |
| [`tests/`](tests/) · [`config.yaml`](config.yaml) | 단위 테스트 55개 · 관심 종목 · 검색어 · 모델 설정 |

```bash
pip install -r requirements.txt
python -m unittest discover -s tests     # 단위 테스트 55개 (키 · 네트워크 불필요)
cd site && npm ci && npm run build       # 저장소에 쌓인 기록으로 사이트 빌드
npm run dev                              # 로컬에서 보기 (Astro 기본 주소 http://localhost:4321)
```

워크플로 기준은 Python 3.12 · Node 22이고, 위 명령은 2026-12-24에 Python 3.12 · Node 24로 확인했습니다. 한국어 Windows에서 테스트 출력을 파일이나 파이프로 돌리면 3개가 인코딩 오류(cp949)로 실패해, `PYTHONUTF8=1`을 준 상태로 55개 통과를 확인했습니다. 브리핑을 새로 만들 때만 `GEMINI_API_KEY`가 필요합니다.

## 더 보기

| 문서 | 내용 |
|---|---|
| [프로젝트&nbsp;기록&nbsp;전체](docs/프로젝트_기록.md) | 이전 README 전체 (하루 사이클 · 화면 목록 · 기술 선택 Q&A · 배포 방법 · 커스터마이징) |
| [에이전트&nbsp;지침](CLAUDE.md) · [요약본](AGENTS.md) | AI 코딩 도구에게 준 작업 규칙 (무료 운영 · 검증 후 커밋 · 안전장치 유지) |
| [newstalk](https://github.com/MoriochoRadio/newstalk) | 홈 화면 구성의 기준으로 삼은 팀 프로젝트 (뉴스 · 공시 종목 분석) |

<sub>데이터: Yahoo Finance(yfinance) · Google News RSS · CNN Fear & Greed Index · 코드: <a href="LICENSE">MIT License</a> · 투자 권유가 아닌 정보 제공</sub>
