"""Pydantic schemas — the single source of truth for structured test cases.

Used by the structurize step: llm.with_structured_output(UITestSuite / APITestSuite)
converts the prose test plan into these models. Field descriptions travel inside
the JSON schema sent to the LLM, so they act as per-field extraction instructions.

id is assigned by code AFTER parsing (sequential, prefix per layer) — LLMs skip
and duplicate ids; a for-loop doesn't.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Priority = Literal["P1", "P2", "P3", "P4"]


class UITestCase(BaseModel):
    id: Optional[str] = Field(
        default=None, description="Leave null - assigned by code after parsing"
    )
    page: Literal["login", "dashboard"] = Field(
        description="'login' for Login Page sections, 'dashboard' for Inventory Page sections"
    )
    category: str = Field(
        description="The bold category label this line sits under, e.g. 'Login Page - Negative Scenarios'"
    )
    priority: Priority = Field(
        description="Priority stated in the category description ('These are P1.')"
    )
    title: str = Field(
        description="The test case half of the line, before the final ' - ', verbatim"
    )
    expected: str = Field(
        description="The expected outcome half of the line, after the final ' - ', verbatim"
    )
    executable: bool = Field(
        description="False only for lines marked (NOT EXECUTABLE) / documented-only"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="'documented-only' for NOT EXECUTABLE lines; 'quirk' for lines noting a known quirk",
    )


class UITestSuite(BaseModel):
    module: Literal["ui"] = "ui"
    test_cases: List[UITestCase]


class APITestCase(BaseModel):
    id: Optional[str] = Field(
        default=None, description="Leave null - assigned by code after parsing"
    )
    endpoint: Optional[str] = Field(
        default=None,
        description="Exact method + path prefixing the line, e.g. 'POST /booking'; null only if the line has no endpoint prefix",
    )
    category: str = Field(
        description="The bold category label this line sits under, e.g. 'Authentication'"
    )
    priority: Priority = Field(
        description="Priority stated in the category description ('These are P1.')"
    )
    title: str = Field(
        description="The test case text between the endpoint prefix and the final ' - ', verbatim"
    )
    expected: str = Field(
        description="The expected outcome half of the line, after the final ' - ', verbatim"
    )
    executable: bool = Field(
        description="False only for lines marked (NOT EXECUTABLE) / documented-only"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="'documented-only' for NOT EXECUTABLE lines; 'quirk' for lines noting a known quirk",
    )


class APITestSuite(BaseModel):
    module: Literal["api"] = "api"
    test_cases: List[APITestCase]


class ChecklistItem(BaseModel):
    item: str
    covered: bool
    note: str


class Critique(BaseModel):
    items: List[ChecklistItem]
    complete: bool
