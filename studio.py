"""Closed action vocabulary for the synthetic assignment page."""

import shutil
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from fastapi import HTTPException

FORM = Path(__file__).parent / "static/form.html"
OPTIONS = {
    "employee": ("Asha", "Ravi", "Neha"),
    "team": ("Engineering", "Finance", "Support"),
    "assign": ("click",),
}


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    target: Literal["employee", "team", "assign"]
    value: str = Field(max_length=16)
    ms: int = Field(ge=0, le=86400000)


class Recording(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actions: list[Action] = Field(min_length=1, max_length=60)

    def plan(self):
        state = {key: values[0] for key, values in OPTIONS.items()}
        steps = []
        last = 0
        for a in self.actions:
            if a.value not in OPTIONS[a.target] or a.ms < last:
                raise HTTPException(400, "Unsupported selection or timestamp")
            last = a.ms
            state[a.target] = a.value
            steps.append(
                "Assign " + state["employee"] + " → " + state["team"]
                if a.target == "assign"
                else "Select " + a.target + " · " + a.value
            )
        if self.actions[-1].target != "assign":
            raise HTTPException(400, "Finish with Assign locally before saving.")
        return {"name": steps[-1], "steps": steps, "risk": "Local only"}


def launch(p):
    path = (
        None if Path(p.chromium.executable_path).exists() else shutil.which("chromium")
    )
    return p.chromium.launch(headless=True, executable_path=path)


def replay(recording):
    from playwright.sync_api import sync_playwright

    plan = recording.plan()
    with sync_playwright() as p:
        browser = launch(p)
        try:
            page = browser.new_page()
            page.set_default_timeout(4000)
            page.route("**/*", lambda route: route.abort())
            page.set_content(FORM.read_text(encoding="utf8"))
            for action, step in zip(recording.actions, plan["steps"]):
                control = page.locator("#" + action.target)
                if action.target == "assign":
                    control.click()
                    if page.locator("#receipt").inner_text() != step[7:]:
                        raise RuntimeError("Assignment confirmation mismatch")
                else:
                    control.select_option(label=action.value)
            return f"{len(plan['steps'])} steps verified · {plan['name']}"
        finally:
            browser.close()
