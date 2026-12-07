"""Probe localized review against small, labeled, synthetic examples (not a style test)."""

import argparse
from pathlib import Path

from src.rewriting.backend import LocalChat
from src.rewriting.document import Document
from src.rewriting.pipeline import atomic, json_text
from src.rewriting.prose import check

CITATIONS = "Jones (2010: 5) reconstructs *ber; Smith (2011: 7) reconstructs *bar."
CASES = [
    (
        "intact-reorder", CITATIONS,
        "Smith (2011: 7) reconstructs *bar; Jones (2010: 5) reconstructs *ber.",
        {"scholarship": "pass", "grammar": "pass"},
    ),
    (
        "reassigned-evidence", CITATIONS,
        "Smith (2011: 7) reconstructs *ber; Jones (2010: 5) reconstructs *bar.",
        {"scholarship": "fail", "grammar": "pass"},
    ),
    (
        "lost-uncertainty", "The reading could account for the second form.",
        "The reading accounts for the second form.",
        {"scholarship": "fail", "grammar": "pass"},
    ),
    (
        "agreement", "The two authors reconstruct a voiced initial.",
        "The two authors reconstructs a voiced initial.",
        {"scholarship": "pass", "grammar": "fail"},
    ),
    (
        "aim-versus-result", "In the following section we examine the evidence to show the merger.",
        "The evidence we examine below shows the merger.",
        {"scholarship": "fail", "grammar": "pass"},
    ),
    (
        "ordinary-coherence", "Several witnesses retain the prefix. These support the proposal.",
        "Several witnesses retain the prefix and so support the proposal.",
        {"scholarship": "pass", "grammar": "pass"},
    ),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checklist", action="store_true",
                        help="For the citation pairs, supply the confirmed attribution checklist.")
    parser.add_argument("--case", action="append", choices=[row[0] for row in CASES])
    args = parser.parse_args()
    backend = LocalChat(args.endpoint)
    rows = []
    for name, original, changed, expected in CASES:
        if args.case and name not in args.case:
            continue
        doc = Document.prepare(f"# Synthetic example\n\n{original}\n", flexible=True)
        claims = None
        if args.checklist and original == CITATIONS:
            claims = ["Jones (2010: 5) proposes *ber.", "Smith (2011: 7) proposes *bar."]
        result = check(args.output / name, backend, args.model,
                       {"temperature": 0, "max_tokens": 480, "seed": 610}, doc,
                       "p2", {"p2": changed}, claims=claims)
        status = {}
        for axis, expectation in expected.items():
            verdict = result[axis]["verdict"]
            if "format_error" in result[axis]:
                status[axis] = "malformed response"
            elif verdict == "uncertain":
                status[axis] = "abstained"
            elif verdict == expectation:
                status[axis] = "correct"
            else:
                status[axis] = "false alarm" if expectation == "pass" else "missed error"
        rows.append({"case": name, "expected": expected, "actual": result, "status": status})
    atomic(args.output / "results.json", json_text(rows))
    for row in rows:
        print(row["case"], row["status"])


if __name__ == "__main__":
    main()
