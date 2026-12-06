# AGENTS.md

Windows desktop app: Python controller (`app/`, Tk event loop, headless) + local WebView2 page (`app/web/`).

## Run

- `py -3.14 tools/run_tests.py` — full suite. Needs untracked `vendor/` (and `runtime/` for ASR tests); in a worktree, junction them from the main checkout.
- `py -3.14 tools/run_ui_tests.py` — Playwright checks of the web page (headless Edge).
- `py -3.14 -m ruff check .`, `py -3.14 -m ruff format --check .` and `npx prettier@3.6.2 --check "app/web/*.js" "app/web/*.css"` — CI runs these first.
- `tests/test_repo_contracts.py` holds the repo rules (release files, docs language, shortcut tables, web UI safety, CLI isolation; `test_standard_edition.py` holds the edition boundary). Fix the code, not the check.

## Judgment calls no test catches

- This is one of two editions (`EDITION`). The full EchoCue edition is a separate repo that adds the native overlay and window privacy modules. A shared fix usually belongs in both.
- Anything that sends a model request costs the user money. New automatic or background requests start off and need an explicit opt-in.
- Never summarize or truncate transcripts, history or reference text to save tokens.
- Chinese string literals are runtime data: saved setting keys and provider names are persisted byte-for-byte. Don't rename or translate them.
- In docs and release notes, say what was actually verified. Mocked tests aren't live provider checks, and a measured run isn't a latency guarantee.
