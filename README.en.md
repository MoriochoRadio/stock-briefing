<img src="docs/readme/banner_en.png" width="100%" alt="stock-briefing — automated US · Korea market briefing, chip-focused. Solo personal project, Jun – Dec 2026, built with Claude Code, numbers as of 2026-12-23. 143 briefings (auto-generated since 2026-06-12), 289 Korea checks (open 69 · midday 106 · close 114), AI notes in 129 / 143 (other 14: price tables only). Right: home screen of the deployed site">

<div align="center">

[![Daily Stock Briefing](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/daily.yml) [![Korea Intraday Snapshot](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml/badge.svg)](https://github.com/MoriochoRadio/stock-briefing/actions/workflows/intraday_kr.yml) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Astro](https://img.shields.io/badge/Astro-5-BC52EE?logo=astro&logoColor=white) ![Gemini](https://img.shields.io/badge/Gemini_API-3.8_Flash-4285F4?logo=googlegemini&logoColor=white)

**See it live → [moriochoradio.github.io/stock-briefing](https://moriochoradio.github.io/stock-briefing/)** (in Korean)

[한국어](README.md) | **English**

</div>

> [!IMPORTANT]
> A personal automation project that I run alone. The code was made with an AI coding tool (Claude Code); what I did and what AI did are listed [below](#work-split-with-ai). The briefings and notes are written automatically by AI and are not investment advice, and prices are delayed quotes from Yahoo Finance (about 15 – 20 minutes for Korean stocks).

## At a glance

<table>
<tr><th width="130" align="left">Intent</th><td>While still learning about chip stocks, get the overnight US market and the day's Korean market in the same layout every day, without running a separate server</td></tr>
<tr><th align="left">Period · Team</th><td>Jun – Dec 2026 · solo · personal project (scheduled runs were still going on 2026-12-23)</td></tr>
<tr><th align="left">Stack</th><td>Python 3.12 · yfinance · Gemini API · GitHub Actions · Astro 5 · Tailwind CSS 4 · GitHub Pages</td></tr>
<tr><th align="left">My role</th><td><b>Set the topic (chips · watchlist) and the free-to-run condition and handed the build to an AI coding tool, checked run results before merging · API key and deployment setup</b></td></tr>
<tr><th align="left">Key results</th><td><b>143</b> morning briefings · <b>289</b> Korean market checks (Samsung Electronics · SK hynix indicators recorded at the open · midday · close, with an AI note attached) generated automatically and deployed to the site (2026-06-12 – 12-23)<br>AI notes are in <b>129</b> of the 143 briefings and <b>266</b> of the 289 checks; the rest (14 · 23) have only the price table or the indicators with a stock sentence because the AI call failed<br><b>55</b> unit tests pass · site builds 185 pages (from the records through 2026-12-23, checked locally on 12-24)</td></tr>
</table>

<p align="center">
<a href="#1-why-i-built-it">Why I built it</a> ·
<a href="#2-what-it-does">What it does</a> ·
<a href="#3-how-i-built-it">How I built it</a> ·
<a href="#4-results-and-limits">Results and limits</a> ·
<a href="#5-review">Review</a> ·
<a href="#code-and-running-it">Code and running it</a>
</p>

## 1. Why I built it

The US market closes before dawn in Korean time and the Korean market opens during the day, so following both means looking up prices and articles separately in the morning and at midday. I hold no stocks and am still learning about chip stocks, so I needed explanations with terms spelled out next to the numbers.

| Problem | Today | This project |
|---|---|---|
| **Two&nbsp;markets, different&nbsp;hours** | The US close and the Korean session have to be looked up separately | Records the overnight US market in the morning and the Korean open · midday · close in the same layout, and links the close to US chip stocks |
| **Running&nbsp;cost** | A server and database cost money for content that changes only three or four times a day | Runs without a server on GitHub Actions · GitHub Pages · public data that needs no key, with Gemini configured to use a free-tier key |
| **AI&nbsp;making things&nbsp;up** | An AI asked for market commentary can write figures or articles that do not exist | Gives it only the collected prices and headlines, and keeps cited articles as numbers with source links. On failure it publishes only the table and says so |

## 2. What it does

Feed in prices for 38 indices · watchlist stocks · sector ETFs (funds that bundle the stocks of one sector), article headlines for 8 search terms and the Fear & Greed Index, and it produces one morning briefing plus Korean market check records at the open, midday and close, all published on the site.

<img src="docs/readme/screens_en.png" width="100%" alt="Three real screens of the deployed site (in Korean, mobile width, captured 2026-12-24). 1: Home, market at a glance, with AI analysis · Gemini 3.5 Flash-Lite shown at the top, KOSPI · Nasdaq and a summary of the day's four checks: 07:00 overnight US market, 09:10 open shows no record, 12:30 midday captured at 13:43, 15:40 close captured at 20:58. 2: Morning briefing for 2026-12-22, the first three items of the one-minute summary list, with article numbers N08, N18 at the end of the third item. 3: Korean market check for 2026-12-23, a table of price · change · trend · RSI for Samsung Electronics · SK hynix and a note written by Gemini. The tab row and the table scroll sideways at mobile width, so their right edge is hidden">

<p align="center"><sub>The 09:10 open slot on the home screen shows "no record" because no run started inside the open window that day (see the table in section 3). The Gemini 3.5 Flash-Lite on the screens is the substitute model used when a call to the configured model (3.8 Flash) does not go through.</sub></p>

| User | What they can do |
|---|---|
| **A person learning about&nbsp;chip&nbsp;stocks** | In the morning, read the overnight US summary and term explanations and open the source article from the number at the end of a sentence. During the day, see the Korean market checks; later, the archive and the weekly · monthly reviews |
| **Someone reusing this&nbsp;repository** | Change the watchlist · search terms · model in `config.yaml`, add their own key and run it the same way ([deployment steps, in Korean](docs/프로젝트_기록.md#배포-방법)) |

## 3. How I built it

When a scheduled run arrives, it first decides what time of day it is, then goes through collect → AI notes → commit the record → deploy the site. There is no server or database, and every result stays as a commit.

```mermaid
flowchart LR
    R[Topic · requirements<br/>chips · free to run] --> S[Scheduled run<br/>GitHub Actions]
    K[API key · deployment setup] --> S
    S --> G[Decide whether to generate<br/>by arrival time]
    G --> F[Collect prices · articles<br/>yfinance · Google News]
    F --> L[AI notes<br/>Gemini · table only on failure]
    L --> C[Commit the record<br/>md · json]
    C --> B[Build the site<br/>Astro]
    B --> P[Deploy<br/>GitHub Pages]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class R,K mine
    class S,G,F,L,C,B,P plain
```

<p align="center"><sub>Thick red border = parts I decided or set up · gray = automated steps built with an AI coding tool</sub></p>

### Work split with AI

| | Work |
|---|---|
| **AI&nbsp;coding&nbsp;tools** | Collection · briefing · Korean market check scripts, workflows, site screens, writing tests, finding and fixing the causes of failures (58 of the 68 human-pushed commits carry a Claude co-author line; for 6 of the 10 without one, the tool used is not recorded) |
| **Me** | Setting the topic (chips · watchlist), the requirements and the free-to-run condition, running the AI-written code and checking it before merging, registering the Gemini API key and setting up GitHub Pages |

<table>
<tr><th width="90" align="left">Situation</th><td>Scheduled runs on GitHub Actions start hours later than the set time. There was a gap between the window that accepts the open check (09:30 – 11:00) and the next window (from 11:30), so a run arriving in that gap left nothing. For four weeks from 2026-07-07 (20 weekdays) there were 0 open checks, and on 12 of those days the run arrived inside that 30-minute gap. On the other 8 days it arrived after 11:30 and was recorded as a midday check.</td></tr>
<tr><th align="left">Action</th><td>Using the AI coding tool (Claude Code), counted the missing days in the commit history to find the cause, then extended the end of each window to the start of the next one to close the gap (2026-08-03, open 09:30 – 11:30).</td></tr>
<tr><th align="left">Result</th><td>Open checks were recorded again from the next day. Of the 96 days with any check recorded between 08-04 and 12-23, <b>61 days</b> (1 of them from a manual run) have an open check, and 8 of those arrived after 11:00 and would have been missed under the old window. On 34 of the other 35 days no scheduled run started inside the open window, so the check is still missing. On the remaining day (11-23) a run started at 09:35 but left no record, and the cause was not confirmed.</td></tr>
</table>

## 4. Results and limits

| Item | Result |
|---|---|
| Morning&nbsp;briefings | **143** (2026-06-12 – 12-23). 129 with AI notes, 14 with only a price table and headlines |
| Korean&nbsp;market&nbsp;checks | **289** (2026-06-23 – 12-23, counted by date · time of day): open 69 · midday 106 · close 114. 266 carry an AI note; 23 have only the indicators and a stock sentence because the AI call failed. 7 came from manually started runs, not scheduled ones (including the 3 on the first day, 06-23). The 10 commits that re-recorded the same check are not counted. The site keeps only the current day's checks; earlier ones are in the commit history |
| Article&nbsp;sources | **78** of the 93 briefings since 2026-08-13 have a list of article numbers with source links |
| Scheduled&nbsp;runs | **141** of 144 morning briefing runs and **851** of 872 Korean market check runs ended without error (through 2026-12-23, including runs that skipped because there was nothing to generate) |
| Tests · build | **55** unit tests pass · site builds **185** pages (from the records through 2026-12-23, checked locally on 12-24) |

> [!WARNING]
> **Limits** — Scheduled runs do not start at the set time. The 07:10 (KST) schedule actually started a median of 5 h 04 min late in November 2026 and 11 h 39 min late in December (1st – 23rd), and the change made on 12-23 (scheduling many runs 30 minutes apart) has no accumulated results yet. After the model was switched to Gemini 3.8 Flash (11-17 – 12-23), 14 of 25 briefings carried only the table because the AI call failed. There is no record of a person reviewing the AI-written notes, prices are delayed quotes from Yahoo Finance alone, and the tests do not run automatically in a workflow.

## 5. Review

The problems fixed several times over six months were scheduled runs arriving late (GitHub Actions), prices arriving with the latest date empty (Yahoo Finance) and AI calls failing (Gemini), along with this repository's own time-window decision and close-price saving, which could not absorb a late run. The fixes retry through another path (many scheduled runs · another model · the official close) and, if there is still nothing, **show "no record" and the actual data date instead of filling in the previous day's value**; the schedule delay and the AI call failures still remain.

**If I did it again**, I would run the unit tests automatically in a workflow on every push.

## Code and running it

| Location | Contents |
|---|---|
| [`scripts/`](scripts/) | Collection (`fetch_data.py`) · briefing (`generate.py`) · Korean market check (`intraday_kr.py`) · run decision (`briefing_gate.py`) |
| [`.github/workflows/`](.github/workflows/) | 2 scheduled workflows: morning briefing (`daily.yml`) · Korean market check (`intraday_kr.yml`) |
| [`site/`](site/) | Astro site (home · analysis · dashboard · archive · reviews) |
| [`briefings/`](briefings/) · [`reviews/`](reviews/) | 143 bot-generated briefings · 29 weekly reviews · 7 monthly reviews written by a script (as of 2026-12-23, in Korean; the first 13 of the 36 reviews came in with the 2026-08-13 commit that added the review feature, 2 of them later rewritten by the bot, and the bot made the other 23) |
| [`tests/`](tests/) · [`config.yaml`](config.yaml) | 55 unit tests · watchlist · search terms · model settings |

```bash
pip install -r requirements.txt
python -m unittest discover -s tests     # 55 unit tests (no key or network needed)
cd site && npm ci && npm run build       # build the site from the records in the repository
npm run dev                              # view locally (Astro default address http://localhost:4321)
```

The workflows use Python 3.12 · Node 22; the commands above were checked on 2026-12-24 with Python 3.12 · Node 24. On Korean Windows, 3 tests fail with an encoding error (cp949) when the test output goes to a file or a pipe, so the 55 passes were confirmed with `PYTHONUTF8=1` set. `GEMINI_API_KEY` is needed only to generate a new briefing.

## More

| Document | Contents |
|---|---|
| [Full&nbsp;project&nbsp;notes](docs/프로젝트_기록.md) | The entire previous README (daily cycle · list of screens · technical choices Q&A · deployment steps · customization, in Korean) |
| [Agent&nbsp;guidelines](CLAUDE.md) · [summary](AGENTS.md) | Working rules given to the AI coding tool (free to run · verify before committing · keep the safeguards), in Korean |
| [newstalk](https://github.com/MoriochoRadio/newstalk) | The team project whose home screen layout this site's home was based on (stock analysis from news · filings) |

<sub>Data: Yahoo Finance (yfinance) · Google News RSS · CNN Fear & Greed Index · Code: <a href="LICENSE">MIT License</a> · information only, not investment advice</sub>
