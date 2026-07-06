\# Flaim Live Capture Checklist



This checklist documents the manual live Flaim capture workflow for the NBA Fantasy Decision System.



The current Python pipeline does not directly call Flaim from Python. Flaim is used through the connector interface, then the resulting structured output is saved locally so Python can transform, score, report, and archive the run.



\## League context



\- Platform: Yahoo

\- Sport: Basketball

\- League ID: 466.l.3706

\- Team ID: 9

\- Season year: 2025

\- Season: 2025-26

\- League: Lou Williams Memorial League

\- Team: Dame Time Management



\## Current status



The connected Yahoo basketball season is currently complete/postdraft, so the project still uses sample Flaim-style raw JSON for development.



When the next active league period begins, use this checklist to capture live roster and free-agent data.



\---



\## Live capture workflow



\### Step 1 — Open the reusable Flaim prompt



Open:



```text

prompts/flaim\\\_waiver\\\_snapshot\\\_capture.md







\# Scoring weights for Value Vacation Finder

\# Phase 6.1

\#

\# Purpose:

\# Define the first draft scoring framework for vacation candidates.

\#

\# Important:

\# A candidate should NOT be called "undervalued" until benchmark/fair-value

\# logic is implemented. Until then, scoring can only be draft/preliminary.



scoring\_system:

&#x20; name: value\_vacation\_score

&#x20; version: 0.1

&#x20; total\_points: 100

&#x20; status: draft\_pre\_benchmark

&#x20; scoring\_allowed\_before\_benchmark: false

&#x20; notes: >

&#x20;   This scoring configuration defines the planned scoring categories.

&#x20;   Final scoring should not be used for real recommendations until

&#x20;   fair-value benchmarking is implemented.



categories:

&#x20; price\_undervaluation:

&#x20;   points: 30

&#x20;   status: not\_ready

&#x20;   requires\_benchmark: true

&#x20;   description: >

&#x20;     Measures whether the total estimated trip cost is below a fair-value

&#x20;     estimate for comparable trips.

&#x20;   inputs\_required:

&#x20;     - actual\_estimated\_trip\_cost\_usd

&#x20;     - fair\_value\_estimate\_usd

&#x20;     - estimated\_discount\_pct

&#x20;     - benchmark\_method

&#x20;   scoring\_bands:

&#x20;     exceptional:

&#x20;       discount\_pct\_min: 0.30

&#x20;       points: 30

&#x20;     strong:

&#x20;       discount\_pct\_min: 0.20

&#x20;       discount\_pct\_max: 0.2999

&#x20;       points: 25

&#x20;     good:

&#x20;       discount\_pct\_min: 0.10

&#x20;       discount\_pct\_max: 0.1999

&#x20;       points: 20

&#x20;     modest:

&#x20;       discount\_pct\_min: 0.05

&#x20;       discount\_pct\_max: 0.0999

&#x20;       points: 15

&#x20;     fair\_value:

&#x20;       discount\_pct\_min: -0.0499

&#x20;       discount\_pct\_max: 0.0499

&#x20;       points: 10

&#x20;     slightly\_overpriced:

&#x20;       discount\_pct\_min: -0.1499

&#x20;       discount\_pct\_max: -0.05

&#x20;       points: 5

&#x20;     materially\_overpriced:

&#x20;       discount\_pct\_max: -0.15

&#x20;       points: 0



&#x20; flight\_quality\_value:

&#x20;   points: 15

&#x20;   status: draft

&#x20;   requires\_benchmark: false

&#x20;   description: >

&#x20;     Scores flight practicality and value. Cheapest flight is not always best.

&#x20;   inputs\_required:

&#x20;     - estimated\_total\_flight\_cost\_usd

&#x20;     - outbound\_stops

&#x20;     - return\_stops

&#x20;     - outbound\_duration\_minutes

&#x20;     - return\_duration\_minutes

&#x20;     - flight\_price\_interpretation

&#x20;     - assumed\_price\_basis\_for\_mvp

&#x20;   scoring\_factors:

&#x20;     price\_reasonableness: 5

&#x20;     stop\_count: 4

&#x20;     duration\_reasonableness: 3

&#x20;     fare\_quality\_or\_basic\_economy\_risk: 2

&#x20;     schedule\_practicality: 1

&#x20;   caveats:

&#x20;     - flight\_price\_interpretation\_needs\_verification



&#x20; lodging\_quality\_value:

&#x20;   points: 20

&#x20;   status: draft

&#x20;   requires\_benchmark: false

&#x20;   description: >

&#x20;     Scores lodging quality, review strength, price, and practical usability.

&#x20;   inputs\_required:

&#x20;     - hotel\_name

&#x20;     - hotel\_total\_price\_usd

&#x20;     - hotel\_nightly\_price\_usd

&#x20;     - hotel\_guest\_rating

&#x20;     - hotel\_review\_count

&#x20;     - lodging\_validation\_source

&#x20;     - tripadvisor\_validation\_status

&#x20;     - hotel\_cancellation\_policy\_status

&#x20;     - hotel\_location\_quality\_status

&#x20;   scoring\_factors:

&#x20;     price\_reasonableness: 5

&#x20;     guest\_rating: 4

&#x20;     review\_count\_strength: 3

&#x20;     location\_quality: 3

&#x20;     cancellation\_policy: 2

&#x20;     independent\_validation: 2

&#x20;     amenities\_and\_room\_quality: 1

&#x20;   caveats:

&#x20;     - tripadvisor\_validation\_unavailable

&#x20;     - hotel\_cancellation\_policy\_missing

&#x20;     - hotel\_location\_quality\_missing

&#x20;     - expedia\_inventory\_only



&#x20; destination\_attractiveness:

&#x20;   points: 10

&#x20;   status: draft

&#x20;   requires\_benchmark: false

&#x20;   description: >

&#x20;     Scores whether the destination is attractive for the given season,

&#x20;     trip length, and traveler preferences.

&#x20;   inputs\_required:

&#x20;     - destination\_city

&#x20;     - destination\_country

&#x20;     - destination\_region

&#x20;     - departure\_date

&#x20;     - return\_date

&#x20;     - trip\_length\_days

&#x20;   scoring\_factors:

&#x20;     seasonality\_and\_weather: 3

&#x20;     cultural\_food\_historical\_interest: 3

&#x20;     ease\_of\_getting\_around: 2

&#x20;     fit\_for\_trip\_length: 1

&#x20;     uniqueness\_or\_personal\_interest: 1



&#x20; attractions\_activity\_value:

&#x20;   points: 10

&#x20;   status: not\_ready

&#x20;   requires\_source\_validation: true

&#x20;   description: >

&#x20;     Scores activity richness, quality, and cost. Placeholder budgets are

&#x20;     allowed for MVP testing but should not receive final activity scores.

&#x20;   inputs\_required:

&#x20;     - attractions\_source

&#x20;     - estimated\_attraction\_cost\_total\_usd

&#x20;     - viator\_validation\_status

&#x20;     - activity\_budget\_method

&#x20;   scoring\_factors:

&#x20;     quantity\_of\_good\_options: 3

&#x20;     review\_quality: 2

&#x20;     cost\_reasonableness: 2

&#x20;     date\_availability: 2

&#x20;     variety: 1

&#x20;   caveats:

&#x20;     - viator\_validation\_unavailable

&#x20;     - activity\_budget\_placeholder\_used



&#x20; safety\_travel\_advisory\_risk:

&#x20;   points: 10

&#x20;   status: draft

&#x20;   requires\_advisory\_check: true

&#x20;   description: >

&#x20;     Scores destination risk and enforces hard safety rejection rules.

&#x20;   inputs\_required:

&#x20;     - risk\_source

&#x20;     - advisory\_country

&#x20;     - us\_travel\_advisory\_level

&#x20;     - us\_travel\_advisory\_label

&#x20;     - advisory\_decision

&#x20;     - risk\_flag

&#x20;   scoring\_bands:

&#x20;     level\_1\_normal\_precautions:

&#x20;       points: 10

&#x20;     level\_2\_increased\_caution:

&#x20;       points: 7

&#x20;     level\_3\_reconsider\_travel:

&#x20;       points: 2

&#x20;       normally\_reject: true

&#x20;     level\_4\_do\_not\_travel:

&#x20;       points: 0

&#x20;       automatic\_reject: true

&#x20;   future\_inputs\_needed:

&#x20;     - canada\_travel\_advisory\_level

&#x20;     - canada\_travel\_advisory\_label

&#x20;     - regional\_conflict\_risk

&#x20;     - health\_or\_disaster\_alerts



&#x20; practicality\_friction:

&#x20;   points: 5

&#x20;   status: draft

&#x20;   requires\_entry\_requirements: true

&#x20;   description: >

&#x20;     Scores travel friction, including visa, passport, logistics, and

&#x20;     feasibility for both travelers.

&#x20;   inputs\_required:

&#x20;     - visa\_entry\_status

&#x20;     - passport\_requirement\_status

&#x20;     - traveler\_citizenship\_context

&#x20;     - language\_or\_logistics\_notes

&#x20;   scoring\_factors:

&#x20;     visa\_feasibility: 2

&#x20;     passport\_feasibility: 1

&#x20;     airport\_transfer\_or\_local\_transport: 1

&#x20;     general\_logistics: 1

&#x20;   future\_inputs\_needed:

&#x20;     - visa\_required\_graham

&#x20;     - visa\_required\_anjali

&#x20;     - passport\_validity\_requirement

&#x20;     - canada\_entry\_requirement\_check

&#x20;     - us\_entry\_requirement\_check



hard\_rejection\_rules:

&#x20; reject\_if:

&#x20;   - advisory\_level\_4

&#x20;   - active\_conflict\_risk\_high

&#x20;   - destination\_or\_date\_mismatch

&#x20;   - trip\_length\_outside\_7\_to\_21\_days

&#x20;   - traveler\_count\_mismatch

&#x20;   - flight\_itinerary\_unreasonable

&#x20;   - lodging\_quality\_clearly\_poor

&#x20;   - entry\_requirements\_infeasible

&#x20;   - total\_cost\_not\_below\_benchmark\_after\_benchmarking\_exists



recommendation\_tiers:

&#x20; exceptional\_value:

&#x20;   min\_score: 90

&#x20;   max\_score: 100

&#x20;   label: Exceptional value

&#x20; strong\_candidate:

&#x20;   min\_score: 80

&#x20;   max\_score: 89.99

&#x20;   label: Strong candidate

&#x20; worth\_considering:

&#x20;   min\_score: 70

&#x20;   max\_score: 79.99

&#x20;   label: Worth considering

&#x20; only\_if\_personally\_exciting:

&#x20;   min\_score: 60

&#x20;   max\_score: 69.99

&#x20;   label: Only if destination is personally exciting

&#x20; reject:

&#x20;   min\_score: 0

&#x20;   max\_score: 59.99

&#x20;   label: Reject



mvp\_scoring\_policy:

&#x20; allow\_draft\_component\_scores: true

&#x20; allow\_final\_total\_score: false

&#x20; allow\_undervalued\_label: false

&#x20; reason: >

&#x20;   Benchmarking and fair-value estimation are not built yet.

&#x20;   The project may calculate draft component scores for testing,

&#x20;   but should not produce final rankings or undervalued labels.


---

## Run mode rule

Every waiver run should be classified as one of:

| Run mode | Meaning |
|---|---|
| sample | Uses sample Flaim-style raw JSON, sample snapshots, or sample projection data |
| live | Uses live Flaim-captured raw JSON from the active Yahoo league |

Current default:

```text
sample


---

## Command-line run mode

The waiver workflow now supports command-line run mode.

For sample development runs:

```bat
python scripts\run_waiver_analysis.py --run-mode sample

---

## Run IDs and timestamped outputs

The waiver workflow now creates a unique run ID for each execution.

Run ID format:

```text
YYYY_MM_DD_HHMMSS


---

## Waiver manifest index

The waiver workflow now appends each run to:

```text
data/run_manifests/waiver_run_manifest_index.csv