"""Compose versioned prompt fragments and a configured sequence of data components."""

import json
import re
from pathlib import Path

from .resources import sha

ROOT = Path(__file__).resolve().parent.parent / "prompts" / "rewrite"
ISSUE_KEYS = ("original", "revised", "discrepancy", "certainty", "repairable")
REVIEW_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["verdict", "issues"],
    "properties": {
        "verdict": {"type": "string", "enum": ["pass", "fail", "uncertain"]},
        "issues": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": list(ISSUE_KEYS),
            "properties": {
                "original": {"type": "string"}, "revised": {"type": "string"},
                "discrepancy": {"type": "string"},
                "certainty": {"type": "string", "enum": ["established", "uncertain"]},
                "repairable": {"type": "boolean"},
            },
        }},
    },
}
RETRIEVAL_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["functions"],
    "properties": {"functions": {"type": "array", "items": {"type": "string"}}},
}
COMMITMENT_SCHEMA = {
    **REVIEW_SCHEMA,
    "required": [*REVIEW_SCHEMA["required"], "commitments"],
    "properties": {
        **REVIEW_SCHEMA["properties"],
        "commitments": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["label", "original", "revised", "status"],
            "properties": {
                "label": {"type": "string"}, "original": {"type": "string"},
                "revised": {"type": "string"},
                "status": {"type": "string", "enum": ["preserved", "changed", "uncertain"]},
            },
        }},
    },
}
IDENTIFIED_COMMITMENT_SCHEMA = {
    **COMMITMENT_SCHEMA,
    "properties": {
        **COMMITMENT_SCHEMA["properties"],
        "commitments": {
            **COMMITMENT_SCHEMA["properties"]["commitments"],
            "items": {
                **COMMITMENT_SCHEMA["properties"]["commitments"]["items"],
                "required": ["id", "label", "original", "revised", "status"],
                "properties": {
                    **COMMITMENT_SCHEMA["properties"]["commitments"]["items"]["properties"],
                    "id": {"type": "string"},
                },
            },
        },
    },
}


class PromptPlan:
    def __init__(self, plan: dict, condition: str = "A"):
        self.plan = plan
        self.condition = condition

    def stage(self, operation: str) -> dict:
        stage = self.plan["operations"][operation]
        override = self.plan.get("conditions", {}).get(self.condition, {}).get(operation, {})
        return {**stage, **override}

    def template(self, name: str) -> str:
        if not re.fullmatch(r"v[1-9]\d*/[a-z][a-z0-9-]*", name):
            raise ValueError(f"Invalid versioned prompt name: {name!r}")
        return (ROOT / f"{name}.md").read_text("utf-8").strip()

    def hashes(self) -> dict[str, str]:
        operations = list(self.plan["operations"].values())
        operations.extend(
            stage for arm in self.plan.get("conditions", {}).values()
            for stage in arm.values()
        )
        names = sorted({n for stage in operations for n in stage.get("templates", [])})
        return {name: sha(self.template(name)) for name in names}

    def build(self, operation: str, data: dict) -> tuple[str, str, dict]:
        stage = self.stage(operation)
        names = stage["templates"]
        system = "\n\n".join(self.template(name) for name in names)
        components = stage["components"]
        if len(components) != len(set(components)):
            raise ValueError(f"{operation}: repeated prompt component")
        parts = []
        for key in components:
            if key not in data:
                raise ValueError(f"{operation}: unknown or unavailable prompt component {key!r}")
            value = data[key]
            if value:
                body = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                parts.append(f"## {key.replace('_', ' ').capitalize()}\n{body}")
        return system, "\n\n".join(parts), {name: sha(self.template(name)) for name in names}

    def request(self, operation: str, model: str, settings: dict, data: dict):
        stage = self.stage(operation)
        system, payload, templates = self.build(operation, data)
        params = {**settings, **stage.get("settings", {})}
        schema = stage.get("schema")
        if schema:
            params["text"] = {"format": {
                "type": "json_schema", "name": schema, "strict": True,
                "schema": {
                    "review": REVIEW_SCHEMA, "scholarly_review": COMMITMENT_SCHEMA,
                    "identified_scholarly_review": IDENTIFIED_COMMITMENT_SCHEMA,
                    "retrieval": RETRIEVAL_SCHEMA,
                }[schema],
            }}
        return stage.get("model", model), params, system, payload, templates
