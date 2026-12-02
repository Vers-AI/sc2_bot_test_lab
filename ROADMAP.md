# Roadmap

The lab's core is complete and proven: matches run, results and replays are
recorded, suites exist, and the trigger API works. What remains is the layer
that turns a match runner into a **CI/CD system for game bots** — the parts
that judge, report, integrate, and eventually deploy.

---

## Next up — Usability pass

### Compare view *(✅ done)*

Experiments are **test-group pairings**. Pick any two groups as A/B
(`/test_lab/results/?tab=compare&a=3&b=4`); the view derives survival rate,
average and median durations, the win/loss duration split, and the fast-loss
share from the selected groups. Map names stop mattering — the group is the
unit, so the view works for any experiment rather than one particular series.

- [x] Compare view: select any two test groups as A/B
- [x] Derive all stats from group data (no map-name coupling)
- [x] Nav: the compare view lives in Results → Compare
- [x] Group drill-down stat cards stay as-is (already generalized)

### Onboarding a second test subject

The lab is meant to work for any bot. A second test subject is the cheapest
way to keep that honest: whatever works for one bot has to work for another.

- [ ] Register a second test subject and run a suite against it
- [ ] Walk the paths that assume one bot: the compare view, the gate API,
      the per-match config file, the past-version runner
- [ ] README: document how a newcomer defines their own experiment
      (create two groups, open Compare)

---

Status legend: ✅ done · 🔧 in progress · 📋 planned · 💡 exploratory

---

## Phase 0 — Match engine *(✅ complete)*

- [x] Bot registry (any bot: Python, C++, Java, …), per-bot source paths and overlays
- [x] Four match types: vs Blizzard AI, vs custom bot, vs past version (git A/B), replay continuation
- [x] Match queue with concurrency caps
- [x] Test suites (bundled matchups, e.g. the default 15-variant Blizzard AI suite)
- [x] Tickets + git worktrees for agent-assisted development
- [x] Trigger API (`POST /api/trigger-tests/`), including branch → worktree testing
- [x] Result recording, bot logs, replay capture
- [x] Per-match config file for the opponent bot (`match_config`)
- [x] Per-match debug toggle for bots that build a scripted game state

## Phase 1 — Benchmarks & regression verdict *(🔧 mostly done)*

The core gap used to be that the lab *recorded* results but did not *judge*
them. A bot regression suite needs a verdict, not a table. The gate API now
plays the same series on a branch and on a baseline ref and compares the two
with a fixed noise band, so every project inherits an identical verdict.

- [x] Regression verdict engine
      - [x] Baseline series: the same roster, played on the baseline ref
      - [x] Pass band: a fixed noise band (the branch may win one game more
            or fewer than the baseline series)
      - [x] Verdict per gate run: `PASS` / `FAIL`
      - [x] Crash-rate invalidation: a series that crashes cannot pass
      - [ ] Flake policy for nondeterministic games: N-game samples and an
            automatic re-run rule for borderline results
      - [ ] Auto-bisect: on FAIL, replay the series against the last-good
            commit (past-version matches already exist — this is orchestration)
- [x] Suite report view
      - [x] Aggregate win rates per opponent / difficulty / map
      - [x] Before/after comparison across runs (Results → Compare)
      - [ ] Trends over time across many runs of the same suite
- [ ] Reference-opponent guide (config-only: registering deterministic
      benchmark opponents, recommended N per suite)

## Phase 2 — GitHub-native CI *(🔧 mostly done)*

- [x] GitHub-facing gate endpoint: verify the shared bridge token, take a
      repo and branch, prepare the worktree (submodules and the repo's own
      prepare script), play the series
- [x] Return a structured verdict to the caller, plus the raw numbers, so a
      caller can apply its own judging without changing the lab
- [ ] Report the verdict back to GitHub as a commit status or check run
      (today the caller does the reporting)
- [ ] Branch protection recipe: merge only when the suite passes

## Phase 3 — Continuous deployment *(📋 planned)*

- [ ] On-pass action hooks: generic "when a suite passes, fire this
      script/URL" (each bot keeps its own deploy script in its own repo —
      the lab only triggers it)
- [ ] Notification targets (Matrix / Discord / generic webhook) with the
      suite report summary; FAIL → block + notify with evidence
      (bot logs, replay links, verdict)
- [ ] Deployment modes: notify-and-approve first, full auto once the gate
      has a proven track record

## Phase 4 — Beyond SC2 *(💡 exploratory)*

The lab's skeleton — registry → queue → containerized run → verdict →
gate — is game-agnostic. Only the "arena adapter" layer is SC2-specific.

- [ ] Extract a `game adapter` interface from the runner
      (lifecycle: start match → stream state → capture replay → parse result)
- [ ] Second-game harness candidate: BAR (Beyond All Reason) — headless
      dedicated servers, native demo recording, skirmish AI interface
- [ ] Pattern-first, framework-second: build the second harness next to
      this one, then generalize from two real implementations

## Out of scope (deliberately)

- **RL training farms.** Training needs throughput (hundreds of parallel
  fast-reset environments); the lab is built for fidelity (real engine,
  full matches). The lab is the *referee*: training systems plug in as
  upstream producers and promote candidates through the evaluation gate.

---

Per-bot isolation: every match, test group, and suite result is keyed to the
bot under test (`test_bot`), and results are filterable per bot — bots never
share experiment history.
