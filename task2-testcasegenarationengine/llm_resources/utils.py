"""Processing utilities: context loading, prompt input building, result saving,
structurize helpers."""

from pathlib import Path

from llm_resources.pydantic_case_models import APITestSuite, UITestSuite
from llm_resources.prompt_templates import CHECKLISTS

SUITE_MODELS = {"ui": UITestSuite, "api": APITestSuite}
SUITE_ID_PREFIX = {"ui": "UI", "api": "API"}

TASK2_ROOT = Path(__file__).parent.parent
CONTEXT_DIR = TASK2_ROOT / "business-context"
RESULTS_DIR = TASK2_ROOT / "result-artifacts"


def load_context_files(context_dir: Path = CONTEXT_DIR) -> list[Path]:
    """All context txt files, sorted for a stable run order."""
    return sorted(context_dir.glob("*.txt"))


def build_generate_inputs(context_file: Path) -> dict:
    """Fill the generate_prompt variables from a context file."""
    return {
        "module": context_file.stem,
        "app_context": context_file.read_text(encoding="utf-8"),
    }


def layer_of(context_file: Path) -> str:
    return "ui" if "ui" in context_file.stem.lower() else "api"


def build_critique_inputs(context_file: Path, suite_text: str) -> dict:
    """Fill the critique_prompt variables from a context file + generated plan."""
    return {
        "module": context_file.stem,
        "checklist": CHECKLISTS[layer_of(context_file)],
        "app_context": context_file.read_text(encoding="utf-8"),
        "suite": suite_text,
    }


def build_revise_inputs(context_file: Path, suite_text: str, critique_text: str) -> dict:
    """Fill the revise_prompt variables from context + plan + its critique."""
    return {
        "module": context_file.stem,
        "app_context": context_file.read_text(encoding="utf-8"),
        "suite": suite_text,
        "critique_json": critique_text,
    }


def assign_ids(suite, prefix: str):
    """Sequential ids assigned by code — never by the LLM."""
    for number, case in enumerate(suite.test_cases, start=1):
        case.id = f"{prefix}-{number:03d}"
    return suite


def split_plan_into_batches(plan_text: str, max_bullets: int = 60) -> list[str]:
    """Split a prose plan into batches of whole category sections, each batch
    holding at most max_bullets test-case lines. Keeps single structurize
    calls small enough that the LLM's response doesn't hit read timeouts."""
    sections: list[str] = []
    current: list[str] = []
    for line in plan_text.splitlines():
        if line.lstrip().startswith(("**", "#")) and current:
            sections.append("\n".join(current))
            current = []
        current.append(line)
    if current:
        sections.append("\n".join(current))

    batches: list[str] = []
    batch: list[str] = []
    batch_bullets = 0
    for section in sections:
        bullets = count_bullet_lines(section)
        if batch and batch_bullets + bullets > max_bullets:
            batches.append("\n\n".join(batch))
            batch, batch_bullets = [], 0
        batch.append(section)
        batch_bullets += bullets
    if batch:
        batches.append("\n\n".join(batch))
    return batches


def count_bullet_lines(text: str) -> int:
    """Number of '- ' test case lines in a prose plan (extraction sanity check)."""
    return sum(1 for line in text.splitlines() if line.lstrip().startswith("- "))


def save_result(content: str, name: str, results_dir: Path = RESULTS_DIR) -> Path:
    """Write raw LLM output into results/ and return the path."""
    results_dir.mkdir(parents=True, exist_ok=True)
    out_file = results_dir / name
    out_file.write_text(content, encoding="utf-8")
    return out_file
