# NBA Analytics Lab (and Fantasy Decision System)

## Purpose card
- **Question (re-centred 2026-12-12):** What defensible, interesting facts can data science
  find about the NBA, and can they predict? Four aims: (1) define, track and predict
  **breakouts**; (2) compare **today's stars with past stars** on an era-adjusted scale;
  (3) **award models** for MVP, DPOY, MIP and ROY, tested on held-out seasons; (4) a
  **factoids** log. Plan: [references/research_plan.md](references/research_plan.md).
- **Why I care:** I follow the league. It's also a low-stakes place to practise models,
  confounder control, connectors and subagents.
- **Hypotheses (draft):**
  - Breakouts are predictable from age, per-minute impact and team opportunity better than
    from age alone (supported, `references/h1_breakout_backtest.md`).
  - MVP voting share is predictable from team wins plus a few impact stats, before any narrative.
  - The league's Most Improved Player winners match a "skill" breakout definition better
    than a "production" one.
  - Today's top stars rank higher against past decades once pace and scoring environment
    are controlled than raw stats suggest. (Or lower: that's the test.)
- **Data:** `references/data_sources.yaml`. nba_api, Basketball-Reference exports,
  hoopR / bulk play-by-play, injury reports, YouTube transcripts (HQE, SROS, 6Man),
  ESPN news, and the Flaim connector for the league.
- **Artifact + audience:** a living NBA dashboard / report for me (later, league mates).
- **Status:** active. Phase 1 exploration is done (2026-12-09): see
  [references/phase1_findings.md](references/phase1_findings.md). Phase 2 has begun.
  H1 (the breakout model) beats the age baseline in 17/17 backtest seasons, and team
  opportunity (vacated minutes) adds a small gain that is suggestive, not settled:
  [references/h1_breakout_backtest.md](references/h1_breakout_backtest.md).
  Since 2026-12-23 new variants are compared on seasons to 2019-20 only, 2020-21 to 2025-26
  are locked, and 2026-27 breakout predictions are frozen as the real test
  ([references/holdout_protocol.md](references/holdout_protocol.md)). Corrected for everything
  tried, the breakout, DPOY and MIP models beat their simple rules; MVP and ROY don't show it.
  Early-season award odds are now tested on past seasons
  ([references/early_races.md](references/early_races.md)): leaders the models gave 90 %+ at
  25 games won 9 of 13.
  Breakout definition settled (2026-12-13): track **New career high** and **Skill**
  ([references/breakout_definition_workshop.md](references/breakout_definition_workshop.md)).
  Each now has its own model ([references/tracked_breakout_models.md](references/tracked_breakout_models.md)):
  new career highs are fairly predictable, mostly from age and the jump needed; skill breakouts barely are.
  Award voting 1996-97 to 2025-26 is pulled; New career high flags 21 of 26 eligible MIP
  winners. Rookie of the Year model built (`references/roy_model.md`): 83 % of winners picked, vs 72 % for the top-scoring rookie. MIP model built (`references/mip_model.md`): 41 % of winners picked vs 21 % for the biggest points jump. MVP model built (`references/mvp_model.md`): 70 % of winners picked, top-3 in 90 %, vs 67 % for the best PIE. DPOY model built (`references/dpoy_model.md`): 60 % of winners picked vs 30 % for most blocks + steals. All results are on a private dashboard (link in CLAUDE.md). Stars across eras (`references/era_comparison.md`): Jokić's 3-season peak is top 5 of all time in 98-99 % of 1,000 re-rankings, and most likely 1st (58 %, on points, rebounds, assists and efficiency since 1951-52). Most other all-time orderings are too close to call. Wembanyama is 9th through age 22 on that score (likely 2nd-16th) and 3rd on one that counts blocks.
  The 2026-27 league format (points or 9-category) is still unconfirmed.
- **Tools this teaches:** the connector registry, saved scripts against unofficial APIs,
  subagents that read transcripts, the data / dataviz skills, an Artifact dashboard,
  and a scheduled weekly pull.
- Full intent: [intent.md](intent.md)
- Method: [../standards/research-lifecycle.md](../standards/research-lifecycle.md)

A Python + connector-assisted decision system for making data-informed decisions in a Yahoo NBA fantasy basketball league.

This project is designed to support a full fantasy basketball season, including draft preparation, weekly lineup decisions, waiver-wire decisions, drop decisions, and trade evaluation.

The project uses Python for repeatable analysis and decision logic, while using fantasy connectors to ground recommendations in actual league context.

---

## Project Purpose

The goal of this project is to build a practical decision-support system for a Yahoo NBA 9-category fantasy basketball league.

The system should help answer questions such as:

1. Which players should I draft?
2. Which available players are the best fit for my roster?
3. Which players should I start or sit each week?
4. Which free agents should I add?
5. Which players should I drop?
6. Which trades should I propose?
7. Which incoming trade offers should I accept, reject, or counter?
8. Which categories is my team strong or weak in?
9. How should injuries, schedule volume, and player role changes affect decisions?

---

## Current League Context

The initial test league is:

- Platform: Yahoo
- Sport: Basketball
- League: Lou Williams Memorial League
- Team: Dame Time Management
- Owner: Graham
- League ID: `466.l.3706`
- Team ID: `9`
- Season: 2025-26
- Number of teams: 10
- Scoring type: Head-to-head

The connected Yahoo season is currently complete, so early development uses this league as a historical test case. Once the next season begins, the same project structure can be reused for live draft and roster management decisions.

---

## Core Fantasy Format

This project assumes a standard Yahoo 9-category fantasy basketball format unless league settings indicate otherwise.

Expected categories:

1. Points
2. Rebounds
3. Assists
4. Steals
5. Blocks
6. Three-pointers
7. Field goal percentage
8. Free throw percentage
9. Turnovers

The scoring model will begin with basic z-score category values, then improve over time by adding volume-weighted percentage impact, punt strategy support, replacement value, injury risk, and schedule effects.

### Points leagues (merged from `nba-fantasy`, 2026-11-29)

If the league uses **points** scoring instead, `src/nba_fantasy/points.py` ranks players by projected points (the league's real per-stat values) × a durability multiplier (floored at 0.6):

```bash
python scripts/rank_points_draft_board.py --run-mode sample   # mock data in data/raw/points_league/
```

The `draft-cheatsheet` skill (`.claude/skills/`) checks the league format through Flaim and runs the right path. The `news-scanner` and `trade-proposer` agents (`.claude/agents/`) run on request. The 2026-27 format isn't confirmed yet; sync the league at flaim.app/leagues.

---

## Main Decision Modules

### 1. Draft Assistant

Purpose: Recommend the best available players during the draft.

The draft assistant should:

- Rank players by projected 9-category value
- Account for players already drafted
- Track my current roster construction
- Identify category strengths and weaknesses
- Recommend the best available player
- Provide backup picks
- Support punt strategies
- Flag injury, role, and shutdown risks

---

### 2. Weekly Start/Sit Optimizer

Purpose: Help decide who should start, sit, stream, or be monitored each scoring period.

The weekly optimizer should consider:

- Games played during the scoring period
- Injuries and game-time decisions
- Player role and minutes trends
- Category needs
- Positional eligibility
- Streaming opportunities
- Opponent matchup context

Possible player labels:

- Start
- Sit
- Stream
- Hold
- Monitor
- Injury watch
- Drop candidate

---

### 3. Waiver Wire Analyzer

Purpose: Identify available players who improve the team.

The waiver tool should identify:

- Best long-term adds
- Best short-term streamers
- Best category specialists
- Best injury replacements
- Best upside stashes
- Add/drop pairings

---

### 4. Drop Candidate Detector

Purpose: Identify rostered players who may no longer be worth holding.

Players should be classified as:

- Must hold
- Hold
- Monitor
- Replaceable
- Drop if better option exists
- Drop now

The system should compare weak rostered players against available free agents before recommending a drop.

---

### 5. Trade Analyzer

Purpose: Identify and evaluate trade opportunities.

The trade analyzer should:

- Compare my category strengths and weaknesses against other teams
- Identify sell-high players
- Identify buy-low targets
- Find logical trade partners
- Generate proposed trade offers
- Evaluate incoming trade offers
- Estimate category impact before and after a trade
- Flag overpay, injury, and fit risk

---

## Data Sources

### Primary Source: Flaim Fantasy Connector

Flaim is the primary connector for actual Yahoo league context.

It may be used for:

- League settings
- Team roster
- Standings
- Matchups
- Available players
- Recent transactions
- Player search
- Team and owner context

### Optional Source: DraftKings Connector

DraftKings is optional and should only be used if it adds useful NBA schedule or team-game context.

Potential use cases:

- NBA schedule density
- Back-to-back checks
- Recent team results
- Team-level matchup context

DraftKings should not be treated as the core fantasy ranking source unless player-level fantasy projections become available.

### Python / Local Data

Python will be used to store and process:

- League snapshots
- Player rankings
- Player projections
- Category z-scores
- Draft boards
- Weekly start/sit reports
- Waiver-wire reports
- Trade evaluations
- Injury/status notes
- Prompt outputs

---

## Project Structure

```text
nba-fantasy-decision-system/
│
├── README.md
├── .gitignore
├── requirements.txt
├── .env.example
│
├── data/
│   ├── raw/
│   ├── interim/
│   ├── processed/
│   ├── external/
│   ├── league_snapshots/
│   ├── draft_boards/
│   └── outputs/
│
├── notebooks/
│
├── src/
│   └── nba_fantasy/
│       ├── __init__.py
│       ├── config.py
│       ├── scoring.py
│       ├── categories.py
│       ├── draft.py
│       ├── roster.py
│       ├── waiver.py
│       ├── trades.py
│       ├── schedule.py
│       ├── injuries.py
│       ├── data_quality.py
│       └── utils.py
│
├── scripts/
│
├── prompts/
│
├── references/
│   ├── phase_checklist.md
│   └── prompt_library.md
│
├── reports/
│   └── figures/
│
└── tests/