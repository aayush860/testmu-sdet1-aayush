"""Test case generation pipeline (Mistral). For every context txt in business-context/:
  refine      = generate -> critique -> revise (3 LLM calls, saves 3 txt files)
  structurize = revised txt (from disk) -> Pydantic JSON (1 LLM call per batch)

All intermediate artifacts go to result-artifacts/; the FINAL deliverables
(revised test plan + structured JSON) are additionally copied into
reports/test-plan/.

Usage:
  python mistral_llm_test_case_generator.py               # both stages
  python mistral_llm_test_case_generator.py refine        # only generate/critique/revise
  python mistral_llm_test_case_generator.py structurize   # only structurize
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_mistralai import ChatMistralAI

from llm_resources.prompt_templates import (
    critique_prompt,
    generate_prompt,
    revise_prompt,
    structurize_prompt,
)
from llm_resources.utils import (
    SUITE_ID_PREFIX,
    SUITE_MODELS,
    assign_ids,
    build_critique_inputs,
    build_generate_inputs,
    build_revise_inputs,
    count_bullet_lines,
    layer_of,
    load_context_files,
    save_result,
    split_plan_into_batches,
)

load_dotenv()

RESULTS_DIR = Path(__file__).parent / "result-artifacts"
FINAL_DIR = Path(__file__).parent.parent / "reports" / "test-plan"

llm = ChatMistralAI(
    model="mistral-large-latest",
    api_key=os.environ["MISTRAL_API_KEY"],
    temperature=0,
    timeout=300,
)

generate_chain = generate_prompt | llm
critique_chain = critique_prompt | llm
revise_chain = revise_prompt | llm


def run_refine(context_file):
    """Steps 1-3: generate -> critique -> revise. Saves all three artifacts."""

    # Test Case Generation Stage
    print(f"generating from {context_file.name} ...")
    plan = generate_chain.invoke(build_generate_inputs(context_file))
    out_file = save_result(plan.content, f"unstructuredtestplan-{context_file.stem}.txt", results_dir=RESULTS_DIR)
    print(f"saved -> {out_file}")

    # Critique Stage
    print(f"critiquing {context_file.stem} ...")
    critique = critique_chain.invoke(build_critique_inputs(context_file, plan.content))
    out_file = save_result(critique.content, f"critiques_{context_file.stem}.txt", results_dir=RESULTS_DIR)
    print(f"saved -> {out_file}")

    # Revise Stage
    print(f"revising {context_file.stem} ...")
    revised = revise_chain.invoke(build_revise_inputs(context_file, plan.content, critique.content))
    out_file = save_result(revised.content, f"revisedtestplan_{context_file.stem}.txt", results_dir=RESULTS_DIR)
    save_result(revised.content, f"revisedtestplan_{context_file.stem}.txt", results_dir=FINAL_DIR)
    print(f"saved -> {out_file} (+ copy in reports/test-plan/)")


def run_structurize(plan_file):
    """Step 4: one revisedtestplan_*.txt -> structured LLM calls -> JSON.
    Large plans are split into category batches (~60 bullets each) so a single
    call never has to emit a huge response (avoids read timeouts)."""
    stem = plan_file.stem.removeprefix("revisedtestplan_")
    print(f"structurizing {plan_file.name} ...")

    revised_text = plan_file.read_text(encoding="utf-8")
    layer = layer_of(plan_file)
    structurize_chain = structurize_prompt | llm.with_structured_output(SUITE_MODELS[layer])

    batches = split_plan_into_batches(revised_text)
    suite = None
    for index, batch in enumerate(batches, start=1):
        print(f"  batch {index}/{len(batches)} ({count_bullet_lines(batch)} bullets) ...")
        part = structurize_chain.invoke({"plan": batch})
        if suite is None:
            suite = part
        else:
            suite.test_cases.extend(part.test_cases)

    suite = assign_ids(suite, SUITE_ID_PREFIX[layer])

    print(f"  bullet lines: {count_bullet_lines(revised_text)}, extracted cases: {len(suite.test_cases)}")
    out_file = save_result(suite.model_dump_json(indent=2), f"structuredtestcases_{stem}.json", results_dir=RESULTS_DIR)
    save_result(suite.model_dump_json(indent=2), f"structuredtestcases_{stem}.json", results_dir=FINAL_DIR)
    print(f"saved -> {out_file} (+ copy in reports/test-plan/)")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage not in ("all", "refine", "structurize"):
        sys.exit(f"unknown stage {stage!r} (use: refine | structurize | no arg for both)")

    if stage in ("all", "refine"):
        for context_file in load_context_files():
            run_refine(context_file)

    if stage in ("all", "structurize"):
        plan_files = sorted(RESULTS_DIR.glob("revisedtestplan_*.txt"))
        if not plan_files:
            sys.exit(f"no revisedtestplan_*.txt found in {RESULTS_DIR} (run refine first)")
        for plan_file in plan_files:
            run_structurize(plan_file)
