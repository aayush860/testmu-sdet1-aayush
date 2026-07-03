# prompts.md — Task 2 prompts, exactly as sent

Pipeline: Self-Refine (generate -> checklist-grounded critique -> revise),
then a separate structured-output pass (structurize) that converts the prose
plan into Pydantic-validated JSON. Submitted artifacts were produced with
mistral-large-latest (`task2-testcasegenarationengine/result-artifacts/`, final deliverables in
`task2-testcasegenarationengine/reports/test-plan/`); the same prompts were
also run on gemini-2.5-flash during development for comparison.

Every prompt below is the literal filled text sent to the model, rendered by
the same code that sent it (`llm_resources/prompt_templates.py` +
`llm_resources/utils.py`). Where a step consumes a previous step's full output
(the plan or the critique), the exact content is large, so it is marked as
`<<< verbatim content of <committed file> was inserted here >>>` — those files
are in this repo, so any prompt can be reconstructed and re-run exactly.

The Task 3 failure-explainer prompt is in `task3-testfailureengine/prompt_templates.py`.

---


## Module: API (restful-booker) — `api-description-restful-booker`

### Step 1 — Generate (sent to mistral-large-latest)

**System message:**

```
You are a senior SDET writing an elaborate regression test plan for the api-description-restful-booker module, in plain readable markdown — NOT JSON, NOT Gherkin, no code blocks, no given/when/then structure. A structuring pass happens later; your job is coverage and clarity.

Ground every test only in the application context provided. Do not invent features, fields, or behaviors not present in it. If the context lists known quirks (e.g. unusual status codes), treat them as the real expected behavior.

Format:
- Organize the plan into categories, each opening with a bold label and a 1-2 sentence description of what the category covers and its priority, e.g.:
  **Core functionality:** Basic successful operations (creating a booking, retrieving it, updating it, deleting it). These are P1.
- Under each category, list every test case as ONE single line in the form:
  - <specific test case with concrete values> - <expected outcome>
  No multi-line elaboration; everything needed must fit in that one line.
- For API modules, start each line with the exact endpoint the test targets (method + path), e.g.:
  - POST /booking: create booking with all valid fields - 200 with bookingid and echoed booking body
- Cover positive, negative, boundary, and error-handling cases. Be exhaustive — an elaborate plan is expected, not a summary.
```

**Human message:**

```
Application context:
TARGET: Restful Booker API
Base URL: https://restful-booker.herokuapp.com
Source: https://restful-booker.herokuapp.com/apidoc/index.html (fetched live)

PURPOSE
A hotel booking REST API used for API test automation practice. Manages "booking"
resources (a guest's room reservation) plus a token-based auth endpoint and a health
check. Used here as the API target for TestMu AI's regression test generation (Task 2)
and API test automation (Task 1/3).

AUTHENTICATION
POST /auth
  Body: { "username": "admin", "password": "password123" }
  Response 200: { "token": "<token>" }
  Notes: default credentials are the literal values above (public demo, not secret).
  The returned token is used to authorize PUT/PATCH/DELETE on /booking/:id, either via:
    - Cookie header: "Cookie: token=<token>"
    - Basic auth header: "Authorization: Basic <base64(admin:password123)>"
  Wrong username/password on /auth returns 200 with a "Bad credentials" body rather than
  a 4xx status (known quirk — worth a test case that explicitly checks this).

ENDPOINTS

GET /ping
  Health check. Success: 201 Created, no body validation needed.

POST /booking  (no auth required)
  Creates a booking.
  Body fields (all required per docs, but API is lenient about missing fields in
  practice — worth testing):
    firstname (string), lastname (string), totalprice (number),
    depositpaid (boolean),
    bookingdates: { checkin (date, CCYY-MM-DD), checkout (date, CCYY-MM-DD) },
    additionalneeds (string)
  Response 200: { "bookingid": <number>, "booking": { ...same fields... } }
  Also accepts Content-Type: text/xml and application/x-www-form-urlencoded, and
  Accept: application/xml for XML responses — useful for schema/content-negotiation
  test cases.

GET /booking
  Returns array of booking IDs: [{ "bookingid": 1 }, ...]
  Optional query filters: firstname, lastname, checkin, checkout (date format
  CCYY-MM-DD). checkin/checkout filter as "greater than or equal to".

GET /booking/:id
  Returns the full booking object for a given id (no auth required).
  Response 200 with booking fields as above.
  Invalid/non-existent id: 404 Not Found.

PUT /booking/:id  (auth required — Cookie token or Basic auth)
  Full update, all booking fields required in body (same shape as POST).
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

PATCH /booking/:id  (auth required)
  Partial update — any subset of booking fields.
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

DELETE /booking/:id  (auth required)
  Response: 201 Created (not 200 — known quirk, worth a schema/status-code test case).
  Missing/invalid auth: 403 Forbidden.
  Deleting a non-existent id: 405 Method Not Allowed (known quirk, not 404).

KNOWN QUIRKS / GAPS (relevant for the "error handling 4xx/5xx" and "rate limiting"
requirements in the ticket — flag these explicitly in prompts/notes rather than
assuming standard REST behavior):
  - No rate limiting is implemented on this public instance. Rate-limiting test cases
    can be generated/documented but won't be executable against the live target.
  - Auth failures return 403, not 401.
  - DELETE on a missing id returns 405, not 404.
  - /auth with bad credentials returns 200, not 401.
  - Field validation on POST /booking is inconsistent (some invalid types are silently
    accepted) — good source of edge-case test material for schema validation.


Write the full regression test plan for the api-description-restful-booker module.
```

### Step 2 — Critique (sent to mistral-large-latest)

**System message:**

```
You are reviewing a generated regression test suite against a fixed checklist. You judge coverage and correctness only — you do NOT rewrite or add test cases.

For every checklist item:
- covered=true only if at least one test case in the suite clearly exercises it; name the covering test id(s) in `note`.
- covered=false otherwise; in `note`, state precisely what is missing or wrong (missing scenario, wrong expected result, step contradicting the application context, duplicate case).

Set complete=true only if EVERY checklist item is covered AND you found no incorrect expectations, contradictions with the application context, or duplicates. Be strict: an item vaguely brushed by a test is not covered.
```

**Human message:**

```
Checklist for the api-description-restful-booker module:
1. Auth token creation with valid credentials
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
    status code and/or body expectation

Application context:
TARGET: Restful Booker API
Base URL: https://restful-booker.herokuapp.com
Source: https://restful-booker.herokuapp.com/apidoc/index.html (fetched live)

PURPOSE
A hotel booking REST API used for API test automation practice. Manages "booking"
resources (a guest's room reservation) plus a token-based auth endpoint and a health
check. Used here as the API target for TestMu AI's regression test generation (Task 2)
and API test automation (Task 1/3).

AUTHENTICATION
POST /auth
  Body: { "username": "admin", "password": "password123" }
  Response 200: { "token": "<token>" }
  Notes: default credentials are the literal values above (public demo, not secret).
  The returned token is used to authorize PUT/PATCH/DELETE on /booking/:id, either via:
    - Cookie header: "Cookie: token=<token>"
    - Basic auth header: "Authorization: Basic <base64(admin:password123)>"
  Wrong username/password on /auth returns 200 with a "Bad credentials" body rather than
  a 4xx status (known quirk — worth a test case that explicitly checks this).

ENDPOINTS

GET /ping
  Health check. Success: 201 Created, no body validation needed.

POST /booking  (no auth required)
  Creates a booking.
  Body fields (all required per docs, but API is lenient about missing fields in
  practice — worth testing):
    firstname (string), lastname (string), totalprice (number),
    depositpaid (boolean),
    bookingdates: { checkin (date, CCYY-MM-DD), checkout (date, CCYY-MM-DD) },
    additionalneeds (string)
  Response 200: { "bookingid": <number>, "booking": { ...same fields... } }
  Also accepts Content-Type: text/xml and application/x-www-form-urlencoded, and
  Accept: application/xml for XML responses — useful for schema/content-negotiation
  test cases.

GET /booking
  Returns array of booking IDs: [{ "bookingid": 1 }, ...]
  Optional query filters: firstname, lastname, checkin, checkout (date format
  CCYY-MM-DD). checkin/checkout filter as "greater than or equal to".

GET /booking/:id
  Returns the full booking object for a given id (no auth required).
  Response 200 with booking fields as above.
  Invalid/non-existent id: 404 Not Found.

PUT /booking/:id  (auth required — Cookie token or Basic auth)
  Full update, all booking fields required in body (same shape as POST).
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

PATCH /booking/:id  (auth required)
  Partial update — any subset of booking fields.
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

DELETE /booking/:id  (auth required)
  Response: 201 Created (not 200 — known quirk, worth a schema/status-code test case).
  Missing/invalid auth: 403 Forbidden.
  Deleting a non-existent id: 405 Method Not Allowed (known quirk, not 404).

KNOWN QUIRKS / GAPS (relevant for the "error handling 4xx/5xx" and "rate limiting"
requirements in the ticket — flag these explicitly in prompts/notes rather than
assuming standard REST behavior):
  - No rate limiting is implemented on this public instance. Rate-limiting test cases
    can be generated/documented but won't be executable against the live target.
  - Auth failures return 403, not 401.
  - DELETE on a missing id returns 405, not 404.
  - /auth with bad credentials returns 200, not 401.
  - Field validation on POST /booking is inconsistent (some invalid types are silently
    accepted) — good source of edge-case test material for schema validation.


Test suite under review:
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/unstructuredtestplan-api-description-restful-booker.txt was inserted here >>>
```

### Step 3 — Revise (sent to mistral-large-latest)

**System message:**

```
You are revising a regression test suite for the api-description-restful-booker module based on a critique. Fix ONLY what the critique flags:
- Add cases for checklist items marked covered=false.
- Correct cases the critique calls out as wrong.
- Keep every other test case unchanged — do not churn passing cases.
- Return the FULL suite (all cases, old and new), not a diff.

FORMAT LOCK — the revised suite must keep EXACTLY the same structure as the input suite. Do not change the format, reorder categories, or reword untouched lines:
- Categories open with a bold label + 1-2 sentence description + priority.
- Every test case is ONE single line: <specific test case with concrete values> - <expected outcome>.
- API test lines start with the exact endpoint (method + path).
- New cases are inserted under the category they belong to, in the same one-line form. No JSON, no Gherkin, no given/when/then, no code blocks.

New cases follow the same grounding rules as generation: based only on the application context, quirks treated as real expected behavior.
```

**Human message:**

```
Application context:
TARGET: Restful Booker API
Base URL: https://restful-booker.herokuapp.com
Source: https://restful-booker.herokuapp.com/apidoc/index.html (fetched live)

PURPOSE
A hotel booking REST API used for API test automation practice. Manages "booking"
resources (a guest's room reservation) plus a token-based auth endpoint and a health
check. Used here as the API target for TestMu AI's regression test generation (Task 2)
and API test automation (Task 1/3).

AUTHENTICATION
POST /auth
  Body: { "username": "admin", "password": "password123" }
  Response 200: { "token": "<token>" }
  Notes: default credentials are the literal values above (public demo, not secret).
  The returned token is used to authorize PUT/PATCH/DELETE on /booking/:id, either via:
    - Cookie header: "Cookie: token=<token>"
    - Basic auth header: "Authorization: Basic <base64(admin:password123)>"
  Wrong username/password on /auth returns 200 with a "Bad credentials" body rather than
  a 4xx status (known quirk — worth a test case that explicitly checks this).

ENDPOINTS

GET /ping
  Health check. Success: 201 Created, no body validation needed.

POST /booking  (no auth required)
  Creates a booking.
  Body fields (all required per docs, but API is lenient about missing fields in
  practice — worth testing):
    firstname (string), lastname (string), totalprice (number),
    depositpaid (boolean),
    bookingdates: { checkin (date, CCYY-MM-DD), checkout (date, CCYY-MM-DD) },
    additionalneeds (string)
  Response 200: { "bookingid": <number>, "booking": { ...same fields... } }
  Also accepts Content-Type: text/xml and application/x-www-form-urlencoded, and
  Accept: application/xml for XML responses — useful for schema/content-negotiation
  test cases.

GET /booking
  Returns array of booking IDs: [{ "bookingid": 1 }, ...]
  Optional query filters: firstname, lastname, checkin, checkout (date format
  CCYY-MM-DD). checkin/checkout filter as "greater than or equal to".

GET /booking/:id
  Returns the full booking object for a given id (no auth required).
  Response 200 with booking fields as above.
  Invalid/non-existent id: 404 Not Found.

PUT /booking/:id  (auth required — Cookie token or Basic auth)
  Full update, all booking fields required in body (same shape as POST).
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

PATCH /booking/:id  (auth required)
  Partial update — any subset of booking fields.
  Response 200 with the updated booking object.
  Missing/invalid auth: 403 Forbidden.

DELETE /booking/:id  (auth required)
  Response: 201 Created (not 200 — known quirk, worth a schema/status-code test case).
  Missing/invalid auth: 403 Forbidden.
  Deleting a non-existent id: 405 Method Not Allowed (known quirk, not 404).

KNOWN QUIRKS / GAPS (relevant for the "error handling 4xx/5xx" and "rate limiting"
requirements in the ticket — flag these explicitly in prompts/notes rather than
assuming standard REST behavior):
  - No rate limiting is implemented on this public instance. Rate-limiting test cases
    can be generated/documented but won't be executable against the live target.
  - Auth failures return 403, not 401.
  - DELETE on a missing id returns 405, not 404.
  - /auth with bad credentials returns 200, not 401.
  - Field validation on POST /booking is inconsistent (some invalid types are silently
    accepted) — good source of edge-case test material for schema validation.


Current test suite:
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/unstructuredtestplan-api-description-restful-booker.txt was inserted here >>>

Critique of this suite (JSON):
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/critiques_api-description-restful-booker.txt was inserted here >>>

Return the full revised suite addressing every uncovered checklist item.
```

### Step 4 — Structurize (structured output constrained to the Pydantic schemas in llm_resources/pydantic_case_models.py via with_structured_output; large plans are sent in category batches of ~60 cases)

**System message:**

```
You convert a prose regression test plan into structured test case records. You EXTRACT ONLY — never invent, merge, drop, or reword test cases.

Rules:
- Every bullet line of the form '<test case> - <expected outcome>' becomes EXACTLY ONE record. The number of records must equal the number of bullet lines.
- Split each line at its FINAL ' - ' separator: title = left half (verbatim), expected = right half (verbatim).
- category = the bold section label the line sits under; priority = the P1-P4 level stated in that section's description.
- Lines marked (NOT EXECUTABLE): executable=false and add tag "documented-only". All other lines: executable=true.
- Lines that mention a known quirk: add tag "quirk".
- Leave id null on every record — ids are assigned by code afterwards.
```

**Human message:**

```
Test plan to structure:

<<< verbatim content of task2-testcasegenarationengine/result-artifacts/revisedtestplan_api-description-restful-booker.txt was inserted here >>>
```


## Module: UI (Login + Dashboard) — `ui-description-saucedemo`

### Step 1 — Generate (sent to mistral-large-latest)

**System message:**

```
You are a senior SDET writing an elaborate regression test plan for the ui-description-saucedemo module, in plain readable markdown — NOT JSON, NOT Gherkin, no code blocks, no given/when/then structure. A structuring pass happens later; your job is coverage and clarity.

Ground every test only in the application context provided. Do not invent features, fields, or behaviors not present in it. If the context lists known quirks (e.g. unusual status codes), treat them as the real expected behavior.

Format:
- Organize the plan into categories, each opening with a bold label and a 1-2 sentence description of what the category covers and its priority, e.g.:
  **Core functionality:** Basic successful operations (creating a booking, retrieving it, updating it, deleting it). These are P1.
- Under each category, list every test case as ONE single line in the form:
  - <specific test case with concrete values> - <expected outcome>
  No multi-line elaboration; everything needed must fit in that one line.
- For API modules, start each line with the exact endpoint the test targets (method + path), e.g.:
  - POST /booking: create booking with all valid fields - 200 with bookingid and echoed booking body
- Cover positive, negative, boundary, and error-handling cases. Be exhaustive — an elaborate plan is expected, not a summary.
```

**Human message:**

```
Application context:
TARGET: Sauce Demo / Swag Labs (Login + Inventory/Dashboard)
Base URL: https://www.saucedemo.com

NOTE ON SOURCE: This site is a JS-rendered SPA, and the browser tool wasn't able to
render it live in this session (Chrome extension not connected). This description is
based on well-established, publicly documented behavior of this widely used QA practice
site (it has been stable and unchanged for years). Recommend a quick manual sanity check
against the live site before finalizing prompts — flag anything that doesn't match.

LOGIN PAGE (index.html / "/")
  Fields: username (input#user-name), password (input#password), Login button
  (input#login-button). Error banner appears above the form on failure
  (data-test="error").

  Standard test accounts (password is "secret_sauce" for all):
    standard_user            - normal login, full access
    locked_out_user          - login blocked, shows:
                                "Epic sadface: Sorry, this user has been locked out."
                                (this is the closest thing to a brute-force/lockout
                                scenario on this demo — it's a static locked account,
                                not a dynamic lockout-after-N-attempts mechanism, so
                                brute-force test cases can be generated/documented but
                                not executed as true brute-force against this target)
    problem_user              - logs in fine, but product images are broken/wrong
                                (useful for visual/data-accuracy negative cases)
    performance_glitch_user   - logs in fine but with an artificial delay (useful for
                                performance/timeout-adjacent test cases)
    error_user                 - logs in fine, triggers UI errors on certain actions
                                (e.g. cart interactions)
    visual_user                - logs in fine, has visual/layout bugs

  Invalid credentials (wrong user/pass combo) error text:
    "Epic sadface: Username and password do not match any user in this service"
  Empty username: "Epic sadface: Username is required"
  Empty password: "Epic sadface: Password is required"

  GAPS vs. the ticket's Login scenarios (flag these, don't fake them):
    - No real "forgot password" flow exists on this demo.
    - No session-expiry/timeout mechanism exists (sessions don't naturally expire).
    - No true brute-force lockout counter — only the one static locked_out_user.
  These three should be generated as documented-but-not-executable test cases, or
  written against expected/typical behavior for a login system and explicitly marked
  as not runnable against this target.

INVENTORY / DASHBOARD PAGE (inventory.html, requires login)
  Header: "Products" title, hamburger menu (button#react-burger-menu-btn) containing
  links: All Items, About, Logout, Reset App State. Cart icon top-right
  (.shopping_cart_link) with a numeric badge showing item count.

  Sort control: dropdown (select.product_sort_container) with four options —
  "Name (A to Z)", "Name (Z to A)", "Price (low to high)", "Price (high to low)".
  This is the direct target for "filter/sort behavior" test cases.

  Product grid: 6 fixed products, each rendered as a card with image, name (clickable,
  links to a detail page), price, short description, and an "Add to cart" / "Remove"
  toggle button. Products: Sauce Labs Backpack, Sauce Labs Bike Light, Sauce Labs Bolt
  T-Shirt, Sauce Labs Fleece Jacket, Sauce Labs Onesie, Test.allTheThings() T-Shirt (Red).

  Data accuracy test cases: compare card price/name against the same product's detail
  page and against the cart line item after adding it.

  Responsive layout: page uses a fairly basic responsive layout (reflows at mobile
  widths) but has no distinct mobile-specific UI — test at a couple of breakpoints
  (e.g. 375px, 768px, 1280px) for layout breakage rather than expecting a redesigned
  mobile experience.

  GAPS vs. the ticket's Dashboard scenarios:
    - No real permission/role-based visibility exists. All standard-behaving accounts
      (standard_user, problem_user, performance_glitch_user, error_user, visual_user)
      see the identical product set and controls — the only account-based differences
      are the simulated bugs described above, not access control. Permission-based
      visibility test cases should be generated against expected/typical RBAC behavior
      for a dashboard and marked as not executable against this target, same treatment
      as the Login gaps above.

  "Widget loading" (per the ticket's Dashboard wording) maps to: product card images
  loading correctly (broken for problem_user), and page load without console errors
  (error_user surfaces some deliberately).


Write the full regression test plan for the ui-description-saucedemo module.
```

### Step 2 — Critique (sent to mistral-large-latest)

**System message:**

```
You are reviewing a generated regression test suite against a fixed checklist. You judge coverage and correctness only — you do NOT rewrite or add test cases.

For every checklist item:
- covered=true only if at least one test case in the suite clearly exercises it; name the covering test id(s) in `note`.
- covered=false otherwise; in `note`, state precisely what is missing or wrong (missing scenario, wrong expected result, step contradicting the application context, duplicate case).

Set complete=true only if EVERY checklist item is covered AND you found no incorrect expectations, contradictions with the application context, or duplicates. Be strict: an item vaguely brushed by a test is not covered.
```

**Human message:**

```
Checklist for the ui-description-saucedemo module:
1. Valid login for every test account listed in the context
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
    outcome is concrete and asserted (no vague 'works correctly')

Application context:
TARGET: Sauce Demo / Swag Labs (Login + Inventory/Dashboard)
Base URL: https://www.saucedemo.com

NOTE ON SOURCE: This site is a JS-rendered SPA, and the browser tool wasn't able to
render it live in this session (Chrome extension not connected). This description is
based on well-established, publicly documented behavior of this widely used QA practice
site (it has been stable and unchanged for years). Recommend a quick manual sanity check
against the live site before finalizing prompts — flag anything that doesn't match.

LOGIN PAGE (index.html / "/")
  Fields: username (input#user-name), password (input#password), Login button
  (input#login-button). Error banner appears above the form on failure
  (data-test="error").

  Standard test accounts (password is "secret_sauce" for all):
    standard_user            - normal login, full access
    locked_out_user          - login blocked, shows:
                                "Epic sadface: Sorry, this user has been locked out."
                                (this is the closest thing to a brute-force/lockout
                                scenario on this demo — it's a static locked account,
                                not a dynamic lockout-after-N-attempts mechanism, so
                                brute-force test cases can be generated/documented but
                                not executed as true brute-force against this target)
    problem_user              - logs in fine, but product images are broken/wrong
                                (useful for visual/data-accuracy negative cases)
    performance_glitch_user   - logs in fine but with an artificial delay (useful for
                                performance/timeout-adjacent test cases)
    error_user                 - logs in fine, triggers UI errors on certain actions
                                (e.g. cart interactions)
    visual_user                - logs in fine, has visual/layout bugs

  Invalid credentials (wrong user/pass combo) error text:
    "Epic sadface: Username and password do not match any user in this service"
  Empty username: "Epic sadface: Username is required"
  Empty password: "Epic sadface: Password is required"

  GAPS vs. the ticket's Login scenarios (flag these, don't fake them):
    - No real "forgot password" flow exists on this demo.
    - No session-expiry/timeout mechanism exists (sessions don't naturally expire).
    - No true brute-force lockout counter — only the one static locked_out_user.
  These three should be generated as documented-but-not-executable test cases, or
  written against expected/typical behavior for a login system and explicitly marked
  as not runnable against this target.

INVENTORY / DASHBOARD PAGE (inventory.html, requires login)
  Header: "Products" title, hamburger menu (button#react-burger-menu-btn) containing
  links: All Items, About, Logout, Reset App State. Cart icon top-right
  (.shopping_cart_link) with a numeric badge showing item count.

  Sort control: dropdown (select.product_sort_container) with four options —
  "Name (A to Z)", "Name (Z to A)", "Price (low to high)", "Price (high to low)".
  This is the direct target for "filter/sort behavior" test cases.

  Product grid: 6 fixed products, each rendered as a card with image, name (clickable,
  links to a detail page), price, short description, and an "Add to cart" / "Remove"
  toggle button. Products: Sauce Labs Backpack, Sauce Labs Bike Light, Sauce Labs Bolt
  T-Shirt, Sauce Labs Fleece Jacket, Sauce Labs Onesie, Test.allTheThings() T-Shirt (Red).

  Data accuracy test cases: compare card price/name against the same product's detail
  page and against the cart line item after adding it.

  Responsive layout: page uses a fairly basic responsive layout (reflows at mobile
  widths) but has no distinct mobile-specific UI — test at a couple of breakpoints
  (e.g. 375px, 768px, 1280px) for layout breakage rather than expecting a redesigned
  mobile experience.

  GAPS vs. the ticket's Dashboard scenarios:
    - No real permission/role-based visibility exists. All standard-behaving accounts
      (standard_user, problem_user, performance_glitch_user, error_user, visual_user)
      see the identical product set and controls — the only account-based differences
      are the simulated bugs described above, not access control. Permission-based
      visibility test cases should be generated against expected/typical RBAC behavior
      for a dashboard and marked as not executable against this target, same treatment
      as the Login gaps above.

  "Widget loading" (per the ticket's Dashboard wording) maps to: product card images
  loading correctly (broken for problem_user), and page load without console errors
  (error_user surfaces some deliberately).


Test suite under review:
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/unstructuredtestplan-ui-description-saucedemo.txt was inserted here >>>
```

### Step 3 — Revise (sent to mistral-large-latest)

**System message:**

```
You are revising a regression test suite for the ui-description-saucedemo module based on a critique. Fix ONLY what the critique flags:
- Add cases for checklist items marked covered=false.
- Correct cases the critique calls out as wrong.
- Keep every other test case unchanged — do not churn passing cases.
- Return the FULL suite (all cases, old and new), not a diff.

FORMAT LOCK — the revised suite must keep EXACTLY the same structure as the input suite. Do not change the format, reorder categories, or reword untouched lines:
- Categories open with a bold label + 1-2 sentence description + priority.
- Every test case is ONE single line: <specific test case with concrete values> - <expected outcome>.
- API test lines start with the exact endpoint (method + path).
- New cases are inserted under the category they belong to, in the same one-line form. No JSON, no Gherkin, no given/when/then, no code blocks.

New cases follow the same grounding rules as generation: based only on the application context, quirks treated as real expected behavior.
```

**Human message:**

```
Application context:
TARGET: Sauce Demo / Swag Labs (Login + Inventory/Dashboard)
Base URL: https://www.saucedemo.com

NOTE ON SOURCE: This site is a JS-rendered SPA, and the browser tool wasn't able to
render it live in this session (Chrome extension not connected). This description is
based on well-established, publicly documented behavior of this widely used QA practice
site (it has been stable and unchanged for years). Recommend a quick manual sanity check
against the live site before finalizing prompts — flag anything that doesn't match.

LOGIN PAGE (index.html / "/")
  Fields: username (input#user-name), password (input#password), Login button
  (input#login-button). Error banner appears above the form on failure
  (data-test="error").

  Standard test accounts (password is "secret_sauce" for all):
    standard_user            - normal login, full access
    locked_out_user          - login blocked, shows:
                                "Epic sadface: Sorry, this user has been locked out."
                                (this is the closest thing to a brute-force/lockout
                                scenario on this demo — it's a static locked account,
                                not a dynamic lockout-after-N-attempts mechanism, so
                                brute-force test cases can be generated/documented but
                                not executed as true brute-force against this target)
    problem_user              - logs in fine, but product images are broken/wrong
                                (useful for visual/data-accuracy negative cases)
    performance_glitch_user   - logs in fine but with an artificial delay (useful for
                                performance/timeout-adjacent test cases)
    error_user                 - logs in fine, triggers UI errors on certain actions
                                (e.g. cart interactions)
    visual_user                - logs in fine, has visual/layout bugs

  Invalid credentials (wrong user/pass combo) error text:
    "Epic sadface: Username and password do not match any user in this service"
  Empty username: "Epic sadface: Username is required"
  Empty password: "Epic sadface: Password is required"

  GAPS vs. the ticket's Login scenarios (flag these, don't fake them):
    - No real "forgot password" flow exists on this demo.
    - No session-expiry/timeout mechanism exists (sessions don't naturally expire).
    - No true brute-force lockout counter — only the one static locked_out_user.
  These three should be generated as documented-but-not-executable test cases, or
  written against expected/typical behavior for a login system and explicitly marked
  as not runnable against this target.

INVENTORY / DASHBOARD PAGE (inventory.html, requires login)
  Header: "Products" title, hamburger menu (button#react-burger-menu-btn) containing
  links: All Items, About, Logout, Reset App State. Cart icon top-right
  (.shopping_cart_link) with a numeric badge showing item count.

  Sort control: dropdown (select.product_sort_container) with four options —
  "Name (A to Z)", "Name (Z to A)", "Price (low to high)", "Price (high to low)".
  This is the direct target for "filter/sort behavior" test cases.

  Product grid: 6 fixed products, each rendered as a card with image, name (clickable,
  links to a detail page), price, short description, and an "Add to cart" / "Remove"
  toggle button. Products: Sauce Labs Backpack, Sauce Labs Bike Light, Sauce Labs Bolt
  T-Shirt, Sauce Labs Fleece Jacket, Sauce Labs Onesie, Test.allTheThings() T-Shirt (Red).

  Data accuracy test cases: compare card price/name against the same product's detail
  page and against the cart line item after adding it.

  Responsive layout: page uses a fairly basic responsive layout (reflows at mobile
  widths) but has no distinct mobile-specific UI — test at a couple of breakpoints
  (e.g. 375px, 768px, 1280px) for layout breakage rather than expecting a redesigned
  mobile experience.

  GAPS vs. the ticket's Dashboard scenarios:
    - No real permission/role-based visibility exists. All standard-behaving accounts
      (standard_user, problem_user, performance_glitch_user, error_user, visual_user)
      see the identical product set and controls — the only account-based differences
      are the simulated bugs described above, not access control. Permission-based
      visibility test cases should be generated against expected/typical RBAC behavior
      for a dashboard and marked as not executable against this target, same treatment
      as the Login gaps above.

  "Widget loading" (per the ticket's Dashboard wording) maps to: product card images
  loading correctly (broken for problem_user), and page load without console errors
  (error_user surfaces some deliberately).


Current test suite:
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/unstructuredtestplan-ui-description-saucedemo.txt was inserted here >>>

Critique of this suite (JSON):
<<< verbatim content of task2-testcasegenarationengine/result-artifacts/critiques_ui-description-saucedemo.txt was inserted here >>>

Return the full revised suite addressing every uncovered checklist item.
```

### Step 4 — Structurize (structured output constrained to the Pydantic schemas in llm_resources/pydantic_case_models.py via with_structured_output; large plans are sent in category batches of ~60 cases)

**System message:**

```
You convert a prose regression test plan into structured test case records. You EXTRACT ONLY — never invent, merge, drop, or reword test cases.

Rules:
- Every bullet line of the form '<test case> - <expected outcome>' becomes EXACTLY ONE record. The number of records must equal the number of bullet lines.
- Split each line at its FINAL ' - ' separator: title = left half (verbatim), expected = right half (verbatim).
- category = the bold section label the line sits under; priority = the P1-P4 level stated in that section's description.
- Lines marked (NOT EXECUTABLE): executable=false and add tag "documented-only". All other lines: executable=true.
- Lines that mention a known quirk: add tag "quirk".
- Leave id null on every record — ids are assigned by code afterwards.
```

**Human message:**

```
Test plan to structure:

<<< verbatim content of task2-testcasegenarationengine/result-artifacts/revisedtestplan_ui-description-saucedemo.txt was inserted here >>>
```

---

## Notes per module — what didn't work first time, and what changed

### Login
The first generate attempt asked for "test cases" with no format contract: the
model returned JSON-shaped output with field names it invented itself
(`description` instead of `scenario`/`title`) and drifted between runs.
Fixed by splitting concerns: generation now produces a prose plan under a
strict one-line format ("test case - expected outcome"), and JSON comes from a
separate structured-output pass constrained by a Pydantic schema. Exact error
message strings ("Epic sadface: ...") were added to the app context so
expected outcomes became concrete and assertable instead of vague.

### Dashboard
Early output invented features saucedemo doesn't have (role-based visibility,
session expiry) and asserted textbook behavior for them. The fix was
grounding: the context file lists these explicitly as gaps, and the prompt
rule "write the case but mark it (NOT EXECUTABLE), never fake it as runnable"
turned hallucinations into documented-only cases. The checklist-grounded
critique step then caught remaining coverage holes (whitespace and
case-sensitivity boundary cases) that the first generation missed, and the
revise step added exactly those without churning passing cases.

### API
The first plan asserted standard status codes (401 for bad auth, 404 for
deleting a missing booking) — restful-booker actually returns 200+"Bad
credentials", 403, and 405, so the tests would have failed against real
behavior. Fixed by adding a "known quirks" section to the API context plus the
rule that quirks ARE the expected behavior; quirk cases are tagged and the
Task 1 suite passes against the live API. Separately, Mistral's revise step
drifted from the format lock (switched to `##` headers) and expanded the UI
plan to 217 cases, making the single structurize response so large it hit
read timeouts — fixed by batching structurize calls per category section
(~60 cases max per call), with a bullet-vs-extracted count check to verify
no cases were lost or invented.
