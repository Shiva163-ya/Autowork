"""Local assignment grammar and demonstration comparison. No remote calls."""

import re
from pydantic import BaseModel, Field
from fastapi import HTTPException
from studio import Action, Recording, OPTIONS


class Intent(BaseModel):
    instruction: str = Field(min_length=1, max_length=150)


def parse(text):
    match = re.fullmatch(
        r"(?:assign|move|add)\s+([a-z]+)\s+to\s+([a-z]+)[.!]?",
        text.strip(),
        re.I | re.ASCII,
    )
    if not match:
        raise HTTPException(
            400, "Specify one employee and one team, e.g. Assign Neha to Finance."
        )
    actions = []
    for key, value in zip(("employee", "team"), match.groups()):
        if value.title() not in OPTIONS[key]:
            raise HTTPException(
                400, "Choose " + key + " from " + ", ".join(OPTIONS[key])
            )
        actions.append(Action(target=key, value=value.title(), ms=0))
    return Recording(actions=actions + [Action(target="assign", value="click", ms=0)])


def compare(records):
    groups = {}
    for record in records:
        signature = tuple(a.target for a in record.actions)
        groups.setdefault(signature, []).append(record.actions)
    result = []
    for signature, examples in groups.items():
        if len(examples) < 2:
            continue
        variables = [
            f"{i + 1}. {key}"
            for i, key in enumerate(signature)
            if len({row[i].value for row in examples}) > 1
        ]
        result.append(
            {
                "sequence": " → ".join(signature),
                "examples": len(examples),
                "variables": variables,
            }
        )
    return result
