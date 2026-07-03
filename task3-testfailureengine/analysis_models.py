"""Pydantic schema for the failure explainer's structured output.

Same pattern as task2's case_models.py: field descriptions travel inside the
JSON schema sent to the LLM and act as per-field instructions.
"""

from typing import Literal

from pydantic import BaseModel, Field


class FailureAnalysis(BaseModel):
    probable_cause: str = Field(
        description="One sentence: the single most likely reason this test failed"
    )
    explanation: str = Field(
        description=(
            "Plain-English walkthrough of the evidence for a mixed audience "
            "(devs, QA, PMs): what the test tried to do, what actually "
            "happened, and why that points to the probable cause"
        )
    )
    suggested_fix: str = Field(
        description="Concrete next action: exact code/config change or investigation step"
    )
    failure_type: Literal["app_bug", "test_bug", "environment", "unclear"] = Field(
        description=(
            "app_bug = application misbehaves; test_bug = wrong "
            "locator/expectation in test code; environment = auth, network, "
            "config or infra problem; unclear = evidence insufficient"
        )
    )
    confidence: Literal["high", "medium", "low"] = Field(
        description="How strongly the captured evidence supports the probable cause"
    )
