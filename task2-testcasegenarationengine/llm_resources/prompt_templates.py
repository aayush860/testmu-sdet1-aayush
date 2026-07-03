"""Prompt templates for the self-refine pipeline (generate -> critique -> revise).

Pipeline shape:
- generate: produces an elaborate PROSE test plan (markdown, one line per test
  case) grounded in the module's business context. Deliberately unstructured.
- structurize (later): a separate structured-output LLM pass converts the prose
  plan into the Pydantic schemas in case_models.py (JSON source of truth).
- critique / revise: checklist-grounded self-refine loop over the suite.

Every FILLED prompt sent to the model must be logged verbatim into prompts.md.
"""

from langchain_core.prompts import ChatPromptTemplate


# ------------------------- System Generation Prompt ------------------------- #
GENERATE_SYSTEM = """You are a senior SDET writing an elaborate regression test plan for the \
{module} module, in plain readable markdown — NOT JSON, NOT Gherkin, no code \
blocks, no given/when/then structure. A structuring pass happens later; your \
job is coverage and clarity.

Ground every test only in the application context provided. Do not invent \
features, fields, or behaviors not present in it. If the context lists known \
quirks (e.g. unusual status codes), treat them as the real expected behavior.

Format:
- Organize the plan into categories, each opening with a bold label and a \
1-2 sentence description of what the category covers and its priority, e.g.:
  **Core functionality:** Basic successful operations (creating a booking, \
retrieving it, updating it, deleting it). These are P1.
- Under each category, list every test case as ONE single line in the form:
  - <specific test case with concrete values> - <expected outcome>
  No multi-line elaboration; everything needed must fit in that one line.
- For API modules, start each line with the exact endpoint the test targets \
(method + path), e.g.:
  - POST /booking: create booking with all valid fields - 200 with bookingid \
and echoed booking body
- Cover positive, negative, boundary, and error-handling cases. Be exhaustive \
— an elaborate plan is expected, not a summary."""

GENERATE_HUMAN = """Application context:
{app_context}

Write the full regression test plan for the {module} module."""

generate_prompt = ChatPromptTemplate.from_messages(
    [("system", GENERATE_SYSTEM), ("human", GENERATE_HUMAN)]
)




# ------------------------- Critique System Prompt ------------------------- #
CRITIQUE_SYSTEM = """You are reviewing a generated regression test suite against a fixed checklist. \
You judge coverage and correctness only — you do NOT rewrite or add test cases.

For every checklist item:
- covered=true only if at least one test case in the suite clearly exercises it; \
name the covering test id(s) in `note`.
- covered=false otherwise; in `note`, state precisely what is missing or wrong \
(missing scenario, wrong expected result, step contradicting the application \
context, duplicate case).

Set complete=true only if EVERY checklist item is covered AND you found no \
incorrect expectations, contradictions with the application context, or \
duplicates. Be strict: an item vaguely brushed by a test is not covered."""

CRITIQUE_HUMAN = """Checklist for the {module} module:
{checklist}

Application context:
{app_context}

Test suite under review:
{suite}"""

critique_prompt = ChatPromptTemplate.from_messages(
    [("system", CRITIQUE_SYSTEM), ("human", CRITIQUE_HUMAN)]
)




# ------------------------- Revision System Prompt ------------------------- #
REVISE_SYSTEM = """You are revising a regression test suite for the {module} module based on a \
critique. Fix ONLY what the critique flags:
- Add cases for checklist items marked covered=false.
- Correct cases the critique calls out as wrong.
- Keep every other test case unchanged — do not churn passing cases.
- Return the FULL suite (all cases, old and new), not a diff.

FORMAT LOCK — the revised suite must keep EXACTLY the same structure as the \
input suite. Do not change the format, reorder categories, or reword untouched \
lines:
- Categories open with a bold label + 1-2 sentence description + priority.
- Every test case is ONE single line: \
<specific test case with concrete values> - <expected outcome>.
- API test lines start with the exact endpoint (method + path).
- New cases are inserted under the category they belong to, in the same \
one-line form. No JSON, no Gherkin, no given/when/then, no code blocks.

New cases follow the same grounding rules as generation: based only on the \
application context, quirks treated as real expected behavior."""

REVISE_HUMAN = """Application context:
{app_context}

Current test suite:
{suite}

Critique of this suite (JSON):
{critique_json}

Return the full revised suite addressing every uncovered checklist item."""

revise_prompt = ChatPromptTemplate.from_messages(
    [("system", REVISE_SYSTEM), ("human", REVISE_HUMAN)]
)


###########################################################################################


STRUCTURIZE_SYSTEM = """You convert a prose regression test plan into structured test case records. \
You EXTRACT ONLY — never invent, merge, drop, or reword test cases.

Rules:
- Every bullet line of the form '<test case> - <expected outcome>' becomes \
EXACTLY ONE record. The number of records must equal the number of bullet lines.
- Split each line at its FINAL ' - ' separator: title = left half (verbatim), \
expected = right half (verbatim).
- category = the bold section label the line sits under; priority = the P1-P4 \
level stated in that section's description.
- Lines marked (NOT EXECUTABLE): executable=false and add tag "documented-only". \
All other lines: executable=true.
- Lines that mention a known quirk: add tag "quirk".
- Leave id null on every record — ids are assigned by code afterwards."""

STRUCTURIZE_HUMAN = """Test plan to structure:

{plan}"""

structurize_prompt = ChatPromptTemplate.from_messages(
    [("system", STRUCTURIZE_SYSTEM), ("human", STRUCTURIZE_HUMAN)]
)


CHECKLISTS = {
    "ui": """1. Valid login for every test account listed in the context
2. Invalid credential combinations (wrong user, wrong password, both wrong)
3. Locked-out user shows the exact lockout error message
4. Empty username / empty password / both empty validation
5. Unsupported ticket scenarios (forgot password, session expiry, brute-force
   lockout, permission-based visibility) present as documented-only, not faked
6. Inventory page: every sort option verified with expected resulting order
7. Add to cart and remove from cart from the product grid, badge count updates
8. Behavior-specific accounts (problem_user, performance_glitch_user, error_user,
   visual_user) covered where the context describes their quirks
9. Boundary and equivalence cases (e.g. whitespace in credentials, case
   sensitivity) where the context supports them
10. Every case is one line 'test case - expected outcome'; every expected
    outcome is concrete and asserted (no vague 'works correctly')""",
    "api": """1. Auth token creation with valid credentials
2. Bad /auth credentials return 200 with reason (known quirk), not 401
3. Token usage across protected endpoints (PUT, PATCH, DELETE)
4. Missing/invalid token on protected endpoints returns 403 (known quirk)
5. DELETE on non-existent id returns 405 (known quirk), not 404
6. POST /booking required-field validation, one case per field
7. POST /booking boundary values (dates, empty strings, wrong types)
8. GET /booking filters: by name, by date range, combined, no-match
9. GET /booking/:id existing and non-existent id
10. Response schema consistency checks across all endpoints
11. Rate limiting documented as absent per context (documented-only, not faked)
12. Every case names its endpoint (method + path) and asserts a concrete
    status code and/or body expectation""",
}


MODULE_RULES = {
    "ui/login": 'Set page="login" on every case.',
    "ui/dashboard": 'Set page="dashboard" on every case.',
    "api/common": (
        'Set category="common". These are cross-cutting validations '
        "(auth token handling, error response shape, status-code consistency, "
        "schema consistency) — set endpoint=null unless a case is truly "
        "endpoint-specific."
    ),
    "api/per-call": (
        'Set category="per-call" and always set `endpoint` to the exact '
        'method + path (e.g. "POST /booking") the case targets.'
    ),
}

ID_PREFIX = {
    "ui/login": "UI-LOG",
    "ui/dashboard": "UI-DASH",
    "api/common": "API-COM",
    "api/per-call": "API-CALL",
}
