# testmu-sdet1-aayush

TestMu AI SDET-1 assessment — AI-native regression testing across Login, Dashboard, and API.

## Stack

Python, pytest, Playwright (UI), requests (API), Claude API (LLM tasks).

## Targets

- UI: [saucedemo.com](https://www.saucedemo.com) — Login + Inventory/Dashboard
- API: [restful-booker](https://restful-booker.herokuapp.com) — Auth + Booking

## Structure

- `tests/` — pytest automation (Playwright for UI, requests for API)
- `test-cases/` — generated test cases (Gherkin `.feature` + JSON), split UI (page-wise) / API (common vs per-call)
- `llm/` — LLM integration code (failure explainer)
- `prompts.md` — raw prompts used for test case generation (Task 2)
- `ai-usage-log.md` — log of every AI tool used and what it produced

## How to run

_TBD once test automation is in place._

## What I'd build next with more time

_TBD._
