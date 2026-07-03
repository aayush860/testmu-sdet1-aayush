# ai-usage-log.md

Every AI tool used across this assessment, the task it helped with, and what
it produced. Per the brief's overview: logging is about *how well* AI was
used, so failures and fallbacks are logged alongside successes.

## Tools and usage

| AI tool | Task it helped with | What it produced |
|---|---|---|
| Claude (Cowork, Anthropic) | Task 1: architecture and framework code | Folder layout (src/tests/data split), POM page objects, ApiClient + api_contract.json design, conftest fixtures (session token, created_booking factory with cleanup), pytest.ini markers. Written through iterative pair-work: I set requirements and constraints (e.g. "no dynamic dispatch magic", "one contract file", numbered test naming), Claude produced and revised the code. |
| Claude (Cowork) | Task 2: pipeline design and code | The Self-Refine pipeline (generate → checklist-grounded critique → revise) and structurize stage code, prompt templates, Pydantic schemas, and the debugging of real failures: read-timeout on a 217-case structurize response (fixed by batching calls per category section), Pydantic/Python 3.14 compat warnings, PyCharm runner misconfiguration. |
| Mistral (mistral-large-latest, via LangChain) | Task 2: test case generation — SUBMITTED artifacts | The test plans, critiques, revised plans and structured JSON in `task2-testcasegenarationengine/result-artifacts/` and `reports/test-plan/`. |
| Gemini (gemini-2.5-flash, via LangChain) | Task 2: development + provider comparison; Task 3: failure analysis | Task 2 comparison runs during development (used to validate prompts before the Mistral runs). Task 3: every AI failure analysis in `reports/failure-analysis/` is a real Gemini call made from inside the pytest hook. |
| Ollama (llama3.1, local) | Experiment: local-model provider option | Abandoned: the 8B model exceeded local memory and froze the machine mid-load. Kept the provider-switch code pattern; stayed with cloud providers. |
| Claude (Cowork) | Task 2: one manual revise step | When Gemini's free-tier daily quota was exhausted mid-development, Claude applied the critique to the UI plan manually (same revise rules: only flagged gaps added, untouched lines kept byte-identical). Logged here for transparency; the submitted Mistral artifacts were produced end-to-end by the pipeline. |
| Claude (Cowork) | Task 3: design and implementation | Failure-explainer architecture (hook → capture → single structured LLM call → report attachment), the pytest plugin, analysis schema, and the deliberately-failing demo tests. |
| Claude (Cowork) | Documentation | README, prompts.md (rendered programmatically from the real templates so the filled prompts cannot drift from what the code sends), and this log. |

## Working principles applied

- **LLM produces content, code produces format.** The LLM never writes JSON
  files, report HTML, or test ids directly — structured output is validated
  through Pydantic schemas, ids are assigned by a loop, reports are rendered
  by pytest-html. This removed a whole class of format-drift bugs.
- **Grounding over trust.** Generation prompts only allow facts from the
  business-context files (including the API's documented quirks: 200 on bad
  auth, 405 on deleting a missing id, 201 on delete). Unsupported ticket
  scenarios become documented-only cases instead of hallucinated tests.
- **Verify mechanically.** Structurize prints a bullet-count vs
  extracted-case-count check; the critique step judges against a fixed
  checklist rather than "review this"; schema validation rejects invalid
  enum values instead of accepting near-misses.
- **Guard the runtime.** The Task 3 LLM call is capped per run, wrapped in
  try/except with a timeout, and fires only on real test-body failures — an
  LLM outage can never break a test run, and green runs cost zero tokens.
