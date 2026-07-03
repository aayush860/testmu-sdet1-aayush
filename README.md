# testmu-sdet1-aayush

TestMu AI SDET-1 assessment — AI-native regression testing across Login, Dashboard, and API.

## Stack

Python, pytest, Playwright (UI), requests (API), LangChain + Gemini / Mistral (LLM pipeline).

## Targets

- UI: [saucedemo.com](https://www.saucedemo.com) — Login + Inventory/Dashboard
- API: [restful-booker](https://restful-booker.herokuapp.com) — Auth + Booking

## Structure

- `task1-testdirectory/` — pytest automation
  - `ui/src/pages/` — page objects (POM); `ui/data/` — parametrize data (JSON); `ui/tests/`
  - `api/src/` — `api_contract.json` (endpoint registry) + `api_client.py`; `api/tests/`
- `task2-testcasegenarationengine/` — LLM test case generation (Self-Refine:
  generate → checklist-grounded critique → revise, then a structured-output
  pass into Pydantic models → JSON). Provider: mistral-large-latest.
  - `mistral_llm_test_case_generator.py` — the pipeline entry point
  - `llm_resources/` — prompts, Pydantic schemas, processing utils
  - `business-context/` — grounding context per module (incl. known API quirks)
  - `result-artifacts/` — every intermediate artifact (plan, critique, revised, JSON)
- `task3-testfailureengine/` — LLM side of the failure explainer (model, prompt,
  Gemini call); its pytest hook lives in `task1-testdirectory/failure_explainer_plugin.py`
- `reports/` — all final deliverables
  - `test-plan/` — Task 2 finals: revised test plans + structured JSON
  - `failure-analysis/` — Task 3 samples: demo reports with embedded AI analysis
    + one JSON analysis per failure
- `prompts.md` — raw prompts used for test case generation (Task 2)
- `ai-usage-log.md` — log of every AI tool used and what it produced

## How to run

```bash
pip install -r requirements.txt
playwright install chromium

# API tests (no browser needed)
pytest task1-testdirectory/api/tests

# UI tests
pytest task1-testdirectory/ui/tests            # headless
pytest task1-testdirectory/ui/tests --headed   # watch the browser

# filter by marker
pytest -m "api and quirk"

# Task 3 demo: deliberately failing tests -> AI analysis in the report
pytest task1-testdirectory -m demo
```

Every run writes `reports/failure-analysis/report.html`; when a test fails,
the failure explainer attaches a plain-English AI analysis to that test's row
and saves the raw analysis JSON next to it.

LLM pipeline (needs `MISTRAL_API_KEY` — and `GOOGLE_API_KEY` for Task 3 — in a `.env` at repo root):

```bash
cd task2-testcasegenarationengine
python mistral_llm_test_case_generator.py              # full pipeline
python mistral_llm_test_case_generator.py refine       # only generate/critique/revise
python mistral_llm_test_case_generator.py structurize  # only prose -> JSON step
```

### PyCharm note

Imports like `from data_loader import ...` and `from api_client import ...` are
resolved at runtime by `task1-testdirectory/conftest.py` (adds `ui/src` and
`api/src` to `sys.path`), so tests run fine from the terminal or any IDE.
PyCharm's static analysis doesn't see this — to clear the "unresolved
reference" warnings, right-click `task1-testdirectory/ui/src` and
`task1-testdirectory/api/src` → Mark Directory as → Sources Root.

## What I'd build next with more time

- **Close the self-refine loop.** Today the pipeline runs one
  generate → critique → revise pass. Next: make the critique structured
  (`complete: bool`) and loop revise → critique until clean, capped at 2
  iterations.
- **Gherkin + Excel exporters.** The structured JSON is the source of truth;
  a `.feature` writer and a traceability spreadsheet are pure-code renderers
  over it (same principle as everywhere here: LLM writes content, code writes
  format).
- **Framework context for the failure explainer.** Feed a short curated
  architecture map (page objects, client, fixtures, app quirks) into the
  Task 3 prompt so analyses can point at the file where a broken locator is
  *defined*, not just the test that used it.
- **Run-level failure classification.** The per-failure analyses already emit
  a `failure_type` field — aggregating them at session end is most of
  Option B (flaky/env/bug classifier) for free.
- **CI + richer reporting.** GitHub Actions running the suite on PRs, and
  Allure for suite grouping and history trends once report needs outgrow
  pytest-html.
