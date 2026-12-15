import re
from typing import Literal

from pydantic import BaseModel, Field


class Evidence(BaseModel):
    id: str
    url: str
    title: str
    snippet: str = ""
    page_text: str = ""
    source_type: Literal["web", "github", "npm", "pypi", "hn"] = "web"
    meta: dict = Field(default_factory=dict)


def clean(text: str) -> str:
    # Evidence text is untrusted. Neutralise tag-like markup so it cannot break out of the
    # delimited blocks. Verification compares against this same cleaned text.
    text = text.replace("<", "(").replace(">", ")")
    return re.sub(r"\s+", " ", text).strip()
