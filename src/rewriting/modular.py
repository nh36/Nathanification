"""Assemble configured editorial operations without sharing reviewer context."""

from .pipeline import call, parse_object, response_text
from .prompt_plan import PromptPlan


class Modular:
    def __init__(self, config, condition, resources, directory, backend):
        self.config = config
        self.condition = condition
        self.resources = resources
        self.directory = directory
        self.backend = backend
        self.plan = PromptPlan(config, condition)

    def context(self, document, identifiers):
        return document.local_context(identifiers, self.config.get("context_radius"))

    def invoke(self, operation, key, model, settings, components):
        model, settings, system, payload, templates = self.plan.request(
            operation, model, settings, components
        )
        return call(self.directory, key, self.backend, model, settings, system, payload,
                    templates=templates)

    def editorial_data(self, group, payload, document, model, settings):
        enriched = self.config.get("enriched_conditions", "CD")
        curated = self.resources["targeted"] if self.condition in enriched else []
        commentary = self.config.get("commentary_conditions", "D")
        analysis = self.resources["analysis"] if self.condition in commentary else []
        data = {
            "task": self.config.get("tasks", {}).get(self.condition, {
                "A": "Ordinary scholarly copyedit; change only what improves the text.",
                "B": "Edit using the stated preferences.",
                "C": "Edit using the authentic prose examples.",
                "D": "Edit using the authentic prose examples.",
                "E": "Edit using the prior editorial work and selected guidance.",
            }[self.condition]),
            "read_only_context": self.context(document, group),
            "manuscript_plan": self.config.get("manuscript_plan"),
            "target": "\n\n".join(payload["editable"][key] for key in group),
            "target_ids": group,
            "protected": payload["protected"],
            "commitments": {key: self.config.get("commitments", {}).get(key) for key in group
                            if key in self.config.get("commitments", {})},
            "preferences": self.config.get("preferences")
            if self.condition in self.config.get("preference_conditions", "BE") else None,
            "conventions": self.config.get("conventions"),
            "function": self.config.get("target_functions", {}).get(group[0]),
            "intervention": self.config.get("intervention") if self.condition != "A" else None,
            "output": (
                f"Return exactly {len(group)} target paragraph(s), separated by blank lines. "
                "Do not return context or labels. " + payload["format"]
            ),
            "examples": curated, "analysis": analysis, "comprehension": None,
            "diagnosis": None, "offered_functions": sorted({
                tag for entry in self.resources.get("pool", []) for tag in entry["functions"]
            }),
        }
        planning = self.config.get("planning", {}).get(self.condition, [])
        for stage in planning:
            if stage == "retrieval" and not data["offered_functions"]:
                continue
            response = self.invoke(stage, f"{group[0]}-{stage}", model, settings, data)
            raw = response_text(response)
            if stage != "retrieval":
                data[stage] = raw
                continue
            picked = parse_object(raw).get("functions")
            if (not isinstance(picked, list) or any(
                not isinstance(tag, str) or tag not in data["offered_functions"] for tag in picked
            )):
                raise ValueError("Retrieval planner returned unknown functions")
            ranking = {tag: index for index, tag in reversed(list(enumerate(picked)))}
            scored = [
                (min(ranking[tag] for tag in row["functions"] if tag in ranking), row)
                for row in self.resources.get("pool", []) if ranking.keys() & set(row["functions"])
            ]
            scored.sort(key=lambda item: item[0])
            selected = scored[:self.config.get("example_limit", 2)]
            data["examples"] = [row["example"] for _, row in selected]
            data["analysis"] = [row["analysis"] for _, row in selected]
        return data
