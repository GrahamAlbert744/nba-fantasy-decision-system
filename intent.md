# Intent: NBA analytics lab (incl. the fantasy decision system)

*Written 2026-12-09. Scope widened from "Yahoo fantasy decisions" to "learn about the NBA from
numbers and text, then predict". The fantasy tools stay as one track.*

**Purpose.** Learn how the NBA works by combining two kinds of evidence: **numbers** (box
scores, advanced stats, play-by-play, awards voting, injuries) and **text** (what analysts
and YouTubers say about players). Then build models that predict what happens next to
**active players**, using past players as historical analogs.

**Questions, broad first (exploratory phase).**
1. **Breakouts:** which players are most likely to jump next season? (Define "breakout"
   first, e.g. +X in a value metric, or first All-Star.)
2. **MVP:** who is most likely to win, or finish top 5? Historical voting shares are the labels.
3. **Most average player:** who sits closest to the league-average profile, by minutes-weighted
   distance across stats? (A fun calibration exercise: it forces clear definitions.)
4. **Future performance:** per-player projections, aging curves, nearest historical comps.
5. **Fantasy points:** projections that feed the existing fantasy tools (`src/nba_fantasy/`).
6. **Text vs numbers:** do pundit opinions (YouTube transcripts, news) add signal the stats
   miss, or do they just echo last week's box score?

**How.** Follow `../standards/research-lifecycle.md`:
qualitative (read and watch) → hypotheses → quantitative tests → a shareable artifact.
- Phase 0 (done 2026-12-09): catalog sources (`references/data_sources.yaml`) and check access.
- Phase 1 (done 2026-12-09, `references/phase1_findings.md`): exploration. Pull a multi-season player-season table and a pilot set of
  transcripts. Describe them, define the targets, write hypotheses.
- Phase 2: narrow to 1–2 questions and build baselines first (e.g. last season + aging
  curve), then better models. Every model is backtested on past seasons.
- Phase 3: a living Artifact (dashboard or report) refreshed on a schedule.

**Success.** By the end of exploration: a clean player-season table (active players plus
historical analogs), a transcript corpus with player mentions tagged, and 3–5 written
hypotheses. A model counts only if it beats a simple baseline on held-out seasons.

**Never.**
- Never present a prediction without its backtest and baseline next to it.
- Never give live fantasy advice from sample or MOCK data (see `CLAUDE.md`).
- Never commit raw data or transcripts to this **public** repo. They stay git-ignored.
- Never scrape against a site's terms or robots.txt. Prefer bulk files, packages and
  connectors, and add delays. Stats from NBA.com and Sports Reference are for private,
  non-commercial use only.
- No betting picks. Odds, if used at all, are a comparison feature.
