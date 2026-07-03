"""pytest plugin: wires the Task 3 LLM failure explainer into the Task 1 framework.

Lives in task1-testdirectory because it IS test-framework integration (a pytest
hook); everything LLM-side (model, prompt, the real API call) stays in
task3-testfailureengine/failure_explainer.py, imported below.

Flow per failing test (call phase only):
  hook fires -> capture live state from the test's own fixtures
  (item.funcargs) -> one LLM call -> analysis attached to the pytest-html
  report row + saved as JSON under reports/failure-analysis/.

Guardrails: analyses capped per run, LLM call wrapped in try/except with a
timeout — an LLM outage can never turn a test failure into a run crash, and
passing tests cost zero LLM tokens.
"""

import json
from pathlib import Path

import pytest

from failure_explainer import explain_failure

MAX_ANALYSES_PER_RUN = 5
REPORTS_DIR = Path(__file__).parent.parent / "reports" / "failure-analysis"

_analyses_done = 0


def _capture_state(item) -> tuple[str, bytes | None]:
    """Pull live evidence from the failing test's own fixtures."""
    screenshot = None

    if "page" in item.funcargs:  # UI test — browser is still open
        page = item.funcargs["page"]
        try:
            screenshot = page.screenshot()
        except Exception:
            pass
        dom = page.content()
        state = f"Page URL: {page.url}\n\nPage DOM (truncated):\n{dom[:8000]}"

    elif "api" in item.funcargs:  # API test — client still holds last exchange
        api = item.funcargs["api"]
        state = (
            f"Last request:\n{json.dumps(api.last_request, indent=2, default=str)}\n\n"
            f"Last response:\n{json.dumps(api.last_response, indent=2, default=str)}"
        )
    else:
        state = "(no page or api fixture on this test — traceback only)"

    return state, screenshot


def _attach_to_report(report, analysis, screenshot):
    """Append the analysis (and screenshot, for UI) to the pytest-html row."""
    try:
        import pytest_html

        extras = getattr(report, "extras", [])
        badge = f"{analysis.failure_type} | confidence: {analysis.confidence}"
        extras.append(
            pytest_html.extras.html(
                "<div style='border:1px solid #999; padding:10px; margin:8px 0;"
                "background:#f6f8fa; font-size:13px'>"
                f"<b>AI failure analysis</b> <code>[{badge}]</code><br>"
                f"<b>Probable cause:</b> {analysis.probable_cause}<br>"
                f"<b>Explanation:</b> {analysis.explanation}<br>"
                f"<b>Suggested fix:</b> {analysis.suggested_fix}"
                "</div>"
            )
        )
        if screenshot is not None:
            import base64

            extras.append(pytest_html.extras.png(base64.b64encode(screenshot).decode()))
        report.extras = extras
    except ImportError:
        pass  # pytest-html not installed — JSON artifact still gets written


def _save_json(item, analysis):
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = item.nodeid.replace("/", "_").replace("::", "-").replace("[", "_").replace("]", "")
    out_file = REPORTS_DIR / f"{safe_name}-analysis.json"
    out_file.write_text(analysis.model_dump_json(indent=2), encoding="utf-8")
    return out_file


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    # Only real test-body failures — not setup/teardown, not passes.
    if report.when != "call" or not report.failed:
        return

    global _analyses_done
    if _analyses_done >= MAX_ANALYSES_PER_RUN:
        return

    try:
        state, screenshot = _capture_state(item)
        analysis = explain_failure(
            {
                "test_name": item.nodeid,
                "intent": item.function.__doc__ or "(no docstring)",
                "error": report.longreprtext[-3000:],
                "state": state,
            }
        )
        _analyses_done += 1

        _attach_to_report(report, analysis, screenshot)
        out_file = _save_json(item, analysis)
        print(f"\n[failure-explainer] analysis saved -> {out_file}")

    except Exception as exc:  # never let the explainer break the test run
        print(f"\n[failure-explainer] analysis unavailable: {exc}")
