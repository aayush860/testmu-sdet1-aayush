"""The LLM side of the failure explainer: one real Gemini call per failure.

WHY OPTION A (Failure Explainer) OVER OPTION B (Flaky Classifier):
- Option A's value is per-failure and immediate: the person opening the report
  gets a plain-English diagnosis + fix next to the traceback, cutting the
  5-15 minutes of manual triage every failure normally costs. Option B only
  pays off once a team has a long history of runs to classify — this repo has
  neither the run volume nor the retry data that make flakiness classification
  meaningful.
- Option A exercises richer evidence (live page state / API exchange captured
  at the moment of failure), which is only possible wired inside the framework
  — exactly what this task is testing. Option B consumes post-run logs, which
  an external script could do.
- The two compose: A's per-failure analyses (failure_type field) are the
  labeled data a future B classifier would aggregate. Building A first makes B
  a follow-up, not an alternative.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from analysis_models import FailureAnalysis
from prompt_templates import explain_prompt

load_dotenv(Path(__file__).parent.parent / ".env")

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.environ["GOOGLE_API_KEY"],
    temperature=0,
    timeout=30,
)

explain_chain = explain_prompt | llm.with_structured_output(FailureAnalysis)


def explain_failure(ctx: dict) -> FailureAnalysis:
    """One structured LLM call: failure context in, validated analysis out.

    ctx keys: test_name, intent, error, state (all strings).
    Raises on LLM/network errors — the calling hook decides how to degrade.
    """
    return explain_chain.invoke(ctx)
