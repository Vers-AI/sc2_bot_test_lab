# test_lab Portability — To-Do List

Making test_lab usable by any SC2 bot author. Items grouped by area,
ordered roughly by dependency (earlier items unblock later ones).

Nothing in the lab may assume a particular bot: every path, default, and
fallback has to work for whatever bot the user registers. Where an item
below names a file, it names the file as it is today — line numbers drift.

---

## 1. SystemConfig model expansion

Add new fields to `SystemConfig` so paths are configurable per-installation
instead of hardcoded. On a fresh install with no config row, redirect every
page to a **first-run setup page** that asks the user to fill in these
values (with a note that they can be changed later on the config page).

- [x] `logs_dir` — Directory for legacy Docker match logs.
      **Was:** a hardcoded path to one machine's replay directory.
      **Default:** empty (must be set on first run).

- [x] `sc2_switcher_path` — Path to SC2Switcher.exe (or equivalent) for opening replays.
      **Was:** a hardcoded path to the Windows install directory.
      **Default:** the Windows default location of SC2Switcher.exe.

- [x] `sc2_maps_path` — Host path to StarCraft II Maps directory (mounted into Docker containers).
      **Was:** hardcoded in `docker-compose.yml` and `aiarena/docker-compose.yml`.
      **Default:** the Windows default location of the Maps directory.

- [x] `replays_dir` — Host path for legacy Docker replays directory.
      **Was:** hardcoded in `docker-compose.yml`.
      **Default:** empty (must be set on first run if legacy mode is used).

### First-run setup flow
- [x] Add middleware or view decorator that checks `SystemConfig` for required fields.
      If not configured, redirect to `/test_lab/setup/` (a one-time setup page).
- [x] Setup page: form with all required SystemConfig fields, explanatory text,
      and a "Save & Continue" button. After saving, redirect to results page.
- [x] Make these fields editable on the existing config page as well.

### Plumb SystemConfig values into docker-compose
- [x] `aiarena/docker-compose.yml`: replace hardcoded Maps path with a placeholder
      that `_create_run_dir` or `_write_compose_override` substitutes from SystemConfig.
- [x] `docker-compose.yml` (legacy): same treatment for Maps and Replays paths.
- [x] `views.py`: replace all `LOGS_DIR` and SC2Switcher references with `SystemConfig.load()` lookups.

---

## 2. Remove the hardcoded bot id fallback

Every place that falls back to a fixed `CustomBot` row should instead
**require** `test_bot` to be provided.

- [x] `create_pending_match()` in views.py: remove the id fallback;
      make `test_bot` a required parameter (remove the `None` default).
- [x] `start_custom_bot_match()` in views.py: same — require `test_bot`.
- [x] `start_test_suite()` in views.py: same — require `test_bot`.
- [x] **"Run Single Match vs Computer" form** in `run_match.html`: add a Test Bot
      dropdown (like the custom-match form already has) so the user always picks one.
- [x] Update the `run_single_match` view to read `test_bot_id` from POST and pass it.

---

## 3. Remove legacy `Match.test_bot = NULL` support

`Match.test_bot` should always be set, and the display fallbacks should not
name one particular bot.

- [x] `models.py` — `Match.opponent_version_bot_name`: drop the hardcoded
      bot-name fallback (the test bot always exists).
- [x] `models.py` — `Match.test_bot_name`: same.
- [x] `models.py` — `Match.test_bot_directory`: same.
- [x] `models.py` — `Match.__str__`: drop the hardcoded `vs <bot>@` case; a
      past-version match names the bot that was actually tested.
- [x] `views.py` — the `test_bot.name if test_bot else '<bot>'` patterns:
      simplify to `test_bot.name`.
- [ ] Make `Match.test_bot` non-nullable in the model (remove `null=True, blank=True`).
      Migration needed — backfill existing NULL rows first.
- [x] Update `models.py` help_text that mentions the legacy NULL case.

---

## 4. Remove `run_vs_bot.py` (deprecated)

The legacy single-container bot-vs-bot runner is superseded by the aiarena
infrastructure.

- [x] Delete `runner/run_vs_bot.py`.
- [x] Delete `runner/run_docker_bot_vs_bot.sh`.
- [x] Remove any references in views.py that launch `run_docker_bot_vs_bot.sh`
      (the legacy path in `start_custom_bot_match`).

---

## 5. Make `run_vs_computer.py` bot-agnostic

It hardcoded the import of one particular bot and one particular race.

- [x] Accept bot class import path and race via environment variables
      (e.g. `BOT_MODULE=my_bot.bot`, `BOT_CLASS=MyBot`, `BOT_RACE=Terran`).
- [x] Read these from `CustomBot` fields; pass them as env vars in the Docker
      command built by `run_single_match` / `start_test_suite`.
- [x] Remove the hardcoded bot import; use `importlib` to load the
      configured class dynamically.
- [x] Use the race from the env var instead of the hardcoded one.

---

## 6. Make `run_from_replay.py` bot-agnostic

Same treatment as run_vs_computer.

- [x] Accept `BOT_MODULE`, `BOT_CLASS`, `BOT_RACE` env vars.
- [x] Dynamic import instead of a hardcoded bot.
- [x] Pull race from CustomBot via env var.

---

## 7. Generalize the overlay script (play-vs-self)

This script creates the aiarena overlay for self-play. It was written for
one bot and needs significant rework.

- [x] Rename to something generic (`prepare_bot_overlay.py`).
- [x] Accept bot name, source path, and ladderbots.json key as parameters
      (CLI args or read from CustomBot).
- [x] Remove the hardcoded bot-name constants.
- [x] The embedded entry point with Cython compilation was bot-specific;
      make it pluggable or move it to the bot's own overlay setup.
- [x] Update `_ensure_mirror_overlay` in aiarena_runner.py to work with any
      test bot (it currently does, but calls into the old script's patterns).

---

## 8. Selectively include the bot's Dockerfile

`_BASE_FILES` in aiarena_runner.py always copies one bot's Dockerfile into
every run directory even when it isn't used.

- [x] Remove that Dockerfile from `_BASE_FILES`.
- [x] In `_create_run_dir`, only copy the Dockerfile referenced by
      `test_bot.dockerfile` (and opponent's dockerfile if set).
- [x] This way each bot specifies its own custom Dockerfile (or none)
      and nothing bot-specific leaks into generic runs.

---

## 9. Generalize `bot_versions.py`

Replace bot-specific defaults with CustomBot fields.

- [x] Remove the hardcoded repository directory constant.
      `get_recent_bot_commits` and `get_or_create_version_cache` already
      accept `repo_path` — callers should always pass `test_bot.source_path`.
- [x] Remove the required/optional archive path constants. Replace with a
      **CustomBot field** (e.g. `archive_paths` JSON) that lists which paths
      to extract from git history for past-version tests.
      Explanation in help_text: "Paths to extract from git history when testing
      against past versions. E.g. `['src/', 'bot.py', 'config/']`."
- [x] Remove the per-bot branching in `get_or_create_version_cache`.
      If `archive_paths` is configured, use them; otherwise archive the
      entire tree (the current generic fallback).
- [x] Merge the concept of required/optional archive paths into a single
      list — the optional paths were only needed because one repo's
      structure changed over time. A single list is simpler.

---

## 10. Plugin system for custom utilities

Replace the hardcoded `recompile_cython` view with a plugin discovery system
for the Custom page.

- [x] Create `test_lab/plugins/` directory with an `__init__.py` that discovers
      plugin modules.
- [x] Add `plugins/` to `.gitignore` (except `__init__.py`).
- [x] Each plugin is a `.py` file in `plugins/` that defines:
      - `name: str` — display name for the button/widget
      - `description: str` — short help text
      - `def execute(request) -> str` — runs the action, returns a status message
- [x] Plugin discovery: scan `plugins/` at startup (or on each request) for
      `.py` files, import them, collect their metadata.
- [x] `custom_page` view: render discovered plugins as action buttons/cards.
- [x] POST handler: dispatch to the matching plugin's `execute()`.
- [x] Move the current `recompile_cython` logic into `plugins/recompile_cython.py`
      as the first example plugin.
- [x] Remove the hardcoded `recompile_cython` view and URL.

---

## 11. Clean up hardcoded bot references in field descriptions and templates

- [x] `models.py` — `CustomBot.dockerfile` help_text: use a generic example
      ("e.g. Dockerfile.mybot").
- [x] `models.py` — `Match.test_bot` help_text: drop the legacy NULL case.
- [x] `models.py` — `PromptTemplate.filename` help_text: use a generic example
      ("e.g. mybot.md").
- [x] `run_match.html` — remove the hardcoded legacy option from the test
      bot dropdown.
- [x] `run_match.html` — change "one bot takes over" wording to generic
      "test bot takes over".
- [x] `run_match.html` — remove the "default bot" option; the dropdown should
      only list registered test-subject bots.
- [x] `tickets.html` — the focus-files placeholder names a bot; use a generic
      path.
- [x] `config.html` — the prompt-template instructions named one bot; describe
      the feature instead.

---

## 12. Docker-compose.yml (legacy) — additional cleanup

- [ ] Remove the hardcoded volume mounts that point at one bot's monorepo
      layout. The legacy container should mount the test bot's `source_path`
      dynamically (already done in the `start_test_suite` code via the `-v`
      flag, but the base compose file still has the hardcoded mounts).
- [ ] Or: if legacy mode is being sunset in favor of aiarena, add a
      deprecation notice and plan removal.

---

## Migration / deployment order

1. **SystemConfig expansion + first-run setup** (item 1)
2. **Model changes** (items 2, 3 — remove the id fallback, make test_bot required)
3. **Template / view cleanup** (items 5, 11 — dropdowns, text)
4. **Runner scripts** (items 4, 5, 6 — delete run_vs_bot, genericize others)
5. **Bot versions & overlays** (items 7, 8, 9, 10)
6. **Plugin system** (item 10)
