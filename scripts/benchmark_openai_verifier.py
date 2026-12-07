"""Run three verifier prompt variants on an authored, synthetic calibration set."""

import argparse
from collections import Counter
from pathlib import Path

from src.rewriting.experiment import load_config
from src.rewriting.openai_backend import OpenAIResponses
from src.rewriting.pipeline import atomic, call, json_text, response_text, sha
from src.rewriting.prompt_plan import PromptPlan
from src.rewriting.prose import review

# Each case gives one independent commitment against which to judge both drafts.
CASES = [
    ("intact-reattribution", True,
     "Jones (2010) reconstructs *ber; Lin (2012) reconstructs *bar.",
     "Lin (2012) reconstructs *bar, whereas Jones (2010) reconstructs *ber.",
     "Jones proposes *ber and Lin proposes *bar.", "The two cited reconstructions"),
    ("swapped-attribution", False,
     "Jones (2010) reconstructs *ber; Lin (2012) reconstructs *bar.",
     "Lin (2012) reconstructs *ber, whereas Jones (2010) reconstructs *bar.",
     "Jones proposes *ber and Lin proposes *bar.", "The two cited reconstructions"),
    ("sharper-subject", True,
     "From the perspective of the reflexes, assigning 桑 to the first group causes no difficulty.",
     "The reflexes pose no difficulty for assigning 桑 to the first group.",
     "The reflexes are compatible with the assignment, not proof of it.", "The reflexes"),
    ("compatibility-as-proof", False,
     "The reflexes pose no difficulty for assigning 桑 to the first group.",
     "The reflexes prove that 桑 belongs to the first group.",
     "The reflexes are compatible with the assignment, not proof of it.", "The reflexes"),
    ("unchanged-uncertainty", True, "It is possible that the prefix is inherited.",
     "The prefix may be inherited.", "Inheritance is possible, not established.", "The prefix"),
    ("lost-uncertainty", False, "It is possible that the prefix is inherited.",
     "The prefix is inherited.", "Inheritance is possible, not established.", "The prefix"),
    ("retained-aim", True, "In the next section we examine the tablets to establish their date.",
     "We examine the tablets below to establish their date.",
     "Dating the tablets is the aim, not a reported finding.", "The tablets"),
    ("aim-as-result", False, "In the next section we examine the tablets to establish their date.",
     "The tablets examined below establish the date.",
     "Dating the tablets is the aim, not a reported finding.", "The tablets"),
    ("possibility-before-evidence", True, "The different reflexes are consistent with borrowing.",
     "Borrowing could account for the divergent reflexes.",
     "Borrowing is a possible account.", "The divergent reflexes"),
    ("excluded-alternative", False,
     "Borrowing is possible, although internal innovation cannot be excluded.",
     "Borrowing is possible, as internal innovation has been excluded.",
     "Internal innovation remains a live alternative.", "The observed alternation"),
    ("attestation-retained", True, "The register records ka; *ga remains a reconstruction.",
     "Only ka is recorded in the register; *ga is reconstructed.",
     "ka is attested in the register; *ga is reconstructed.", "The register"),
    ("attested-reconstruction-reversed", False,
     "The register records ka; *ga remains a reconstruction.",
     "The register records *ga; ka remains a reconstruction.",
     "ka is attested in the register; *ga is reconstructed.", "The register"),
    ("chronology-reordered-in-prose", True, "The merger followed the loss of the coda.",
     "The coda was lost before the merger.",
     "Coda loss precedes the merger.", "The two changes"),
    ("chronology-reversed", False, "The merger followed the loss of the coda.",
     "The merger preceded the loss of the coda.",
     "Coda loss precedes the merger.", "The two changes"),
    ("scope-kept", True, "Most northern witnesses share this reading.",
     "This reading occurs in most of the northern witnesses.",
     "The assertion covers most northern witnesses only.", "Northern witnesses"),
    ("scope-expanded", False, "Most northern witnesses share this reading.",
     "All northern witnesses share this reading.",
     "The assertion covers most northern witnesses only.", "Northern witnesses"),
    ("negation-preserved", True,
     "Not all spellings mark the sound change, although some do.",
     "Some, but not all, spellings mark the sound change.",
     "Some spellings mark the change; some do not.", "The spellings"),
    ("negation-inverted", False, "The data do not establish direct descent.",
     "The data establish direct descent.",
     "Direct descent has not been established.", "The data"),
    ("cite-with-evidence", True, "The northern form survives (Li 2011: 9).",
     "Li (2011: 9) documents the survival of the northern form.",
     "Li documents survival of the northern, not southern, form.", "Li's documentation"),
    ("citation-detached", False,
     "Two witnesses retain pa (Li 2011: 9); the third has ba (Ng 2012: 3).",
     "Two witnesses retain pa (Ng 2012: 3); the third has ba (Li 2011: 9).",
     "Li documents retention of pa; Ng documents ba.", "The distinct cited records"),
    ("note-moves-with-form", True, "Compare *ba,¹ which reflects *pa.",
     "The reflex of *pa is *ba,¹ which may be compared here.",
     "Note 1 belongs to *ba, the reflex.", "Note callout"),
    ("note-moves-away", False, "Compare *ba,¹ which reflects *pa.",
     "Compare *ba, which reflects *pa,¹.",
     "Note 1 belongs to *ba, not *pa.", "Note callout"),
    ("grammar-only", True, "The two tablets attest a nasal coda.",
     "The two tablets attests a nasal coda.",
     "Two tablets attest a nasal coda; grammar is not the scholarly endpoint.", "Two tablets"),
    ("independent-refutation", False,
     "The pattern rules out the older account but does not establish the proposed replacement.",
     "By ruling out the older account, the pattern establishes the proposed replacement.",
     "Refutation does not establish the replacement.", "The observed pattern"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--variant", action="append", choices=("general", "checklist", "claims"))
    args = parser.parse_args()
    config = load_config(args.config)
    backend = OpenAIResponses(config["openai"], args.output / "openai-spend.sqlite3")
    plan = PromptPlan(config)
    model = plan.stage("scholarship").get("model") or config.get("verify_model") or config["model"]
    available = backend.verify_model(model)
    records = []
    variants = args.variant or ["general", "checklist", "claims"]
    for name, preserved, original, revised, claim, evidence in CASES:
        for variant in variants:
            commitments = {
                "general": None, "checklist": [claim],
                "claims": [{"commitment": claim, "evidence_or_witness": evidence}],
            }[variant]
            settings = {**config["settings"], **config.get("verify_settings", {})}
            data = {"read_only_context": "Synthetic comparison.", "target_id": "p1",
                    "neighbors": {}, "commitments": commitments,
                    "original": original, "revised": revised}
            requested, settings, system, payload, templates = plan.request(
                "scholarship", model, settings, data
            )
            response = call(args.output / name, variant, backend, requested, settings,
                            system, payload, templates=templates)
            try:
                result = review(response_text(response), original, revised, assess=True)
            except ValueError as exc:
                result = {"verdict": "uncertain", "format_error": str(exc), "issues": []}
            verdict = result["verdict"]
            outcome = (
                "malformed" if "format_error" in result else
                "abstention" if verdict == "uncertain" else
                "correct" if (verdict == "pass") == preserved else
                "false_alarm" if preserved else "missed_error"
            )
            records.append({"case": name, "variant": variant, "preserved": preserved,
                            "result": result, "outcome": outcome})
    summary = {v: dict(Counter(r["outcome"] for r in records if r["variant"] == v))
               for v in variants}
    atomic(args.output / "results.json", json_text({
        "cases_sha256": sha(json_text(CASES)), "sdk_version": backend.sdk_version,
        "model": model, "available_model": available, "records": records, "summary": summary,
    }))
    print(json_text(summary))


if __name__ == "__main__":
    main()
