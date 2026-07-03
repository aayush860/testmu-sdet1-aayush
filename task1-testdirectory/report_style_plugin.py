"""pytest-html cosmetics: report title + extra sortable columns so mixed
suite runs stay readable (Layer ui/api, Priority P1-P3, Description from the
test docstring). Pure reporting — no LLM involvement."""

import pytest


def pytest_html_report_title(report):
    report.title = "TestMu SDET-1 — regression run"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Copy marker/docstring info onto the report object so the table-row
    hook below (which only sees the report) can render it."""
    outcome = yield
    report = outcome.get_result()

    doc = (item.function.__doc__ or "").strip()
    report.description = doc.split("\n")[0]

    markers = {marker.name for marker in item.iter_markers()}
    report.layer = "ui" if "ui" in markers else ("api" if "api" in markers else "")
    report.priority = next(
        (m.upper() for m in ("p1", "p2", "p3") if m in markers), ""
    )


def pytest_html_results_table_header(cells):
    cells.insert(2, "<th>Description</th>")
    cells.insert(3, '<th class="sortable" data-column-type="layer">Layer</th>')
    cells.insert(4, '<th class="sortable" data-column-type="priority">Priority</th>')


def pytest_html_results_table_row(report, cells):
    cells.insert(2, f"<td>{getattr(report, 'description', '')}</td>")
    cells.insert(3, f"<td>{getattr(report, 'layer', '')}</td>")
    cells.insert(4, f"<td>{getattr(report, 'priority', '')}</td>")
