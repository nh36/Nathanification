"""Record the author-approved Hay passages from the local blinded runs."""

from src.rewriting.pipeline import atomic, json_text, parse_object
from src.rewriting.prepared import BASELINE, REPLICATION
from src.rewriting.resources import sha

WINS = {
    "P1": "direct-imitation",
    "P2": "ordinary-edit",
    "P3": "direct-imitation",
    "P4": "direct-imitation",
}


def archive():
    private = REPLICATION / "run/private"
    key = parse_object((private / "blind-key.json").read_text("utf-8"))
    baseline = BASELINE / "direct-imitation/output.md"
    opening = baseline.read_bytes().decode("utf-8")
    manifest = parse_object((BASELINE / "manifest.json").read_text("utf-8"))
    if sha(opening) != manifest["sha256"]["direct-imitation/output.md"]:
        raise ValueError("Baseline output checksum differs")
    records = {"opening": {
        "candidate": "075cfc8aa2f48e52", "author": "direct-imitation",
        "reviewing_assistant": "direct-imitation", "output_sha256": sha(opening),
        "classification": "positive imitation example",
    }}
    positive = {"opening": opening}
    for target, arm in WINS.items():
        candidates = [label for label, entry in key.items()
                      if entry == {"target": target, "source": arm}]
        if len(candidates) != 1:
            raise ValueError(f"{target}: expected a unique match in the local condition key")
        candidate, = candidates
        reply = parse_object((private / target / arm / "reply.json").read_text("utf-8"))
        text = reply["text"]
        if reply["finish_reason"] is not None or not text.strip():
            raise ValueError(f"{target}: incomplete preferred output")
        records[target] = {
            "candidate": candidate, "author": arm, "reviewing_assistant": "direct-imitation",
            "output_sha256": sha(text),
            "classification": ("positive imitation example" if arm == "direct-imitation"
                               else "preferred ordinary-edit control"),
        }
        if arm == "direct-imitation":
            positive[target] = text
        else:
            if "remains to be determined" not in text:
                raise ValueError("The recorded wording objection does not match the P2 control")
            records[target]["objection"] = "remains to be determined"
            ordinary = text
    out = REPLICATION / "author-preferences/v1"
    out.mkdir(mode=0o700, parents=True)
    for target, text in positive.items():
        atomic(out / "positive-examples" / f"{target}.md", text)
    atomic(out / "preferred-control" / "P2.md", ordinary)
    atomic(out / "decisions.json", json_text({
        "reported_date": "2026-12-08", "review": "Independent rankings before unblinding",
        "results": records,
    }))


if __name__ == "__main__":
    archive()
