"""Allowlisted intent extraction. No motor values or external model output is trusted."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Mission(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["navigate", "cancel"]
    target: Literal["loading", "dock_b", "inspection", "charging"] | None = None
    provider: Literal["deterministic"] = "deterministic"
    approval_required: bool = True


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=2, max_length=300)


ALIASES = {
    "loading": r"\b(loading|pickup)\b",
    "dock_b": r"\b(dock\s*b|delivery)\b",
    "inspection": r"\binspection\b",
    "charging": r"\b(charg(?:ing|er)|home)\b",
}


def parse_mission(text: str) -> Mission:
    text = text.lower().strip()
    if re.search(r"\b(cancel|stop|abort)\b", text):
        return Mission(action="cancel")
    targets = [name for name, pattern in ALIASES.items() if re.search(pattern, text)]
    if len(targets) != 1:
        raise ValueError("Name exactly one station: loading, Dock B, inspection or charging.")
    return Mission.model_validate({"action": "navigate", "target": targets[0]})
