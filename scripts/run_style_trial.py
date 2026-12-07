"""Run one authorized, bounded style trial, with no document release."""

import argparse
import json
import random
import secrets
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.rewriting.experiment import diff, load_config
from src.rewriting.openai_backend import OpenAIResponses
from src.rewriting.pipeline import atomic, call, json_text, parse_object, response_text
from src.rewriting.prompt_plan import PromptPlan
from src.rewriting.resources import sha
from src.rewriting.style import section_protection, style_diagnostics

EDIT = "Edit the target. Follow the instructions and preserve the scholarship."


def generation_prompt(scope, target, arm):
    original = scope["targets"][target]
    data = {"task": EDIT, "input_diagnostics": style_diagnostics(original), "target": original}
    names = ["v2/readable-rewrite"]
    if arm in "BCD":
        data["authentic_reference"] = scope["witness"]["text"]
    if arm in "CD":
        names.append("v2/authorial-style")
        data["negative_examples"] = scope["negative_examples"]
    if arm == "D":
        data["analytical_guidance"] = scope["guidance"][target]
    return names, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("--approve", required=True, help="Exact reviewed scope SHA-256")
    parser.add_argument("--output", required=True, type=Path, help="New local trial directory")
    args = parser.parse_args()
    raw = args.scope.read_bytes()
    if sha(raw) != args.approve:
        raise ValueError("The authorized scope does not match the supplied material")
    scope = json.loads(raw)
    if not 0 < scope["max_usd"] <= 3:
        raise ValueError("This trial is limited to an approved USD 3 estimated budget")
    catalog = PromptPlan({})
    templates = {name: catalog.template(name) for name in (
        "v2/readable-rewrite", "v2/authorial-style", "v2/style-review", "v2/style-fidelity",
    )}
    if {n: sha(t) for n, t in templates.items()} != scope["templates"]:
        raise ValueError("Prompt templates differ from the approved scope")
    if args.output.exists():
        parser.error("Use a new output directory; an existing trial will not be replayed")
    config = load_config(Path("config/rewrite/mosquito-openai-v3.yaml"))["openai"]
    prices = {"input": 2, "cached_input": 0.1, "cache_write_30m": 2.5,
              "cache_write_12h": 5, "output": 10}
    model = "gpt-6.2-sol"
    args.output.mkdir(mode=0o700, parents=True)
    private = args.output / "private"
    backend = OpenAIResponses(
        {**config, "max_usd": scope["max_usd"], "max_retries": 0,
         "pricing_usd_per_million": {**config["pricing_usd_per_million"], model: prices}},
        private / "spend.sqlite3",
    )
    atomic(private / "scope.json", raw.decode())

    def ask(folder, key, names, data, *, maximum=2100, selected_model=model):
        return response_text(call(
            folder, key, backend, selected_model, {"max_output_tokens": maximum,
                                                    "reasoning": {"effort": "low"}},
            "\n\n".join(templates[n] for n in names), json_text(data),
            templates={n: sha(templates[n]) for n in names},
        ))

    def verify(folder, key, original, revised):
        answer = ask(folder, key, ["v2/style-fidelity"],
                     {"original": original, "revision": revised}, maximum=1200)
        try:
            record = parse_object(answer)
            if (any(record.get(axis) not in {"pass", "fail", "uncertain"}
                    for axis in ("scholarship", "grammar")) or
                    not isinstance(record.get("issues"), list)):
                raise ValueError("Unexpected review")
            if (record["scholarship"] == record["grammar"] == "pass") == bool(record["issues"]):
                raise ValueError("Inconsistent verdict and issues")
            return record
        except ValueError:
            return {"scholarship": "uncertain", "grammar": "uncertain",
                    "issues": ["Malformed or inconsistent review; inspect the private record."]}

    def trial(job):
        target, arm = job
        original = scope["targets"][target]
        names, data = generation_prompt(scope, target, arm)
        folder = private / f"{target}-{arm}"
        draft = ask(folder, "generation", names, data)
        protection = section_protection(original, draft)
        diagnostics = style_diagnostics(draft)
        style = ask(folder, "style", ["v2/style-review"], {
            "authentic_reference": scope["witness"]["text"], "revision": draft,
            "author_preferences": templates["v2/authorial-style"], "diagnostics": diagnostics,
        }, maximum=1400)
        fidelity = (verify(folder, "fidelity", original, draft) if not protection else
                    {"status": "withheld: deterministic protection discrepancy"})
        record = {"target": target, "arm": arm, "draft": draft, "protection": protection,
                  "style": style, "fidelity": fidelity, "diagnostics": diagnostics}
        atomic(folder / "result.json", json_text(record))
        return record

    def recover(item):
        target, original = item
        folder = private / f"heldout-{target}"
        generic = ask(folder, "generic", ["v2/readable-rewrite"], {
            "task": "Rewrite in fluent conventional academic English. Recast the syntax and "
                    "wording rather than copyediting; do not imitate the author.",
            "target": original,
        }, selected_model="gpt-6.2-astra", maximum=1600)
        generic_checks = verify(folder, "generic-fidelity", original, generic)
        generic_protection = section_protection(original, generic)
        record = {"generic": generic, "generic_checks": generic_checks,
                  "generic_protection": generic_protection}
        if (generic_checks["scholarship"] == generic_checks["grammar"] == "pass"
                and not generic_protection
                and generic.strip() != original.strip()):
            recovered = ask(folder, "recovery", ["v2/readable-rewrite", "v2/authorial-style"], {
                "task": EDIT, "authentic_reference": scope["witness"]["text"], "target": generic,
            })
            record.update(recovered=recovered, recovery_protection=section_protection(
                original, recovered,
            ), recovery_checks=verify(folder, "recovery-fidelity", original, recovered))
            record["assessment"] = ask(folder, "assessment", ["v2/style-review"], {
                "authentic_reference": original, "generic_candidate": generic,
                "revision": recovered, "author_preferences": templates["v2/authorial-style"],
                "diagnostics": style_diagnostics(recovered),
            }, maximum=1200)
        atomic(folder / "result.json", json_text(record))
        return target, record

    jobs = [(target, arm) for target in scope["targets"] for arm in "ABCD"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(trial, jobs))
        heldout = dict(pool.map(recover, scope["heldout"].items()))

    selected = args.output / "review"
    key, reading = {}, ["# Blind corrective style trial\n"]
    for target, original in scope["targets"].items():
        reading.extend([f"## {target}\n", "### Frozen original\n", original])
        local = [r for r in results if r["target"] == target]
        random.SystemRandom().shuffle(local)
        for row in local:
            label = secrets.token_hex(4)
            key[label] = [target, row["arm"]]
            reading.extend([f"### Candidate {label}\n", row["draft"]])
            atomic(selected / "diffs" / f"{label}.diff", diff(original, row["draft"]))
            atomic(selected / "checks" / f"{label}.md", json_text({
                "protection": row["protection"], "fidelity": row["fidelity"],
            }) + "\n\n" + row["style"])
    atomic(selected / "reading-copy.md", "\n\n".join(reading) + "\n")
    atomic(selected / "author-feedback.md", (
        "# Author feedback\n\nRead the prose before the separate checks. Rank freely; the baseline "
        "can be preferable. Separate readability, authorial voice and scholarly accuracy.\n\n"
        "| Target / candidate | Prefer or reject | Why | My preferred wording |\n"
        "|---|---|---|---|\n| | | | |\n"
    ))
    parts = ["# Held-out recovery: independent comparison\n"]
    for target, row in heldout.items():
        parts.extend([f"## {target}", "### Published original", scope["heldout"][target],
                      "### Generic rewrite and verification", row["generic"],
                      json_text({"fidelity": row["generic_checks"],
                                 "protection": row["generic_protection"]})])
        if "recovered" in row:
            parts.extend(["### Recovery from the generic version", row["recovered"],
                          json_text(row["recovery_checks"]), row["assessment"]])
        else:
            parts.append("No recovery attempted: the generic rewrite did not qualify.")
    atomic(selected / "heldout-review.md", "\n\n".join(parts))
    atomic(private / "blind-key.json", json_text(key))
    with ZipFile(args.output / "author-review.zip", "x", compression=ZIP_DEFLATED) as packet:
        for path in selected.rglob("*"):
            if path.is_file():
                packet.write(path, path.relative_to(selected))
    (args.output / "author-review.zip").chmod(0o600)


if __name__ == "__main__":
    main()
