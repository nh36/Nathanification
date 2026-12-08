"""Freeze the local reference-selection comparison without contacting any provider."""

import argparse
import random
import re
import subprocess
import unicodedata
from pathlib import Path

import yaml

from src.rewriting.experiment import load_config
from src.rewriting.pipeline import atomic, json_text, parse_object
from src.rewriting.prepared import (
    BASELINE,
    BASELINE_REQUEST_SHA,
    PLAN,
    REFERENCE_END,
    REFERENCE_SELECTION,
    REFERENCE_START,
    ROOT,
    WORKSPACE,
    read_request,
    target_input,
)
from src.rewriting.resources import sha

HAY = "0391bbef78a7e81a42ecb3bba8036faff59e1f11"
CAPR = "8e801227698ddd19bfc63addacd13185451e1c90"
ASSEMBLY = "Germanic/docs/assembly/"
TARGETS = {
    "T1": (HAY, "Germanic/articles/hay/DRAFT.md", 171, 175),
    "T2": (CAPR, ASSEMBLY + "capr_book_draft_alpha_01.md", 6439, 6493),
    "T3": (CAPR, ASSEMBLY + "capr_book_intro_alpha_01.md", 67, 77),
}
PUBLISHED = Path("corpus/07 final published")
SEED = 20261208
MIN_WORDS, MAX_WORDS = 9500, 10500
BAD_TEXT = re.compile(r"[\x00-\x08\x0b-\x1f\ue000-\uf8ff\ufffd]|\(cid:\d+\)")
PAGE_HYPHENS = {
    ("ersu", 3): ("unsatis-", "factory"),
    ("ersu", 4): ("con-", "ditioning"),
    ("scholarship", 20): ("respon-", "sible"),
}


def load(path):
    return parse_object(path.read_text("utf-8"))


def read_targets(repo):
    known = load(WORKSPACE / "proposed-requests.json")
    replication = load(ROOT / "hay-direct-imitation-replication-v1/proposed-requests.json")
    corrective = load(ROOT / "hay-style-correction/scope.json")
    previous = [
        known["ordinary-edit"]["input"],
        *(pair["ordinary-edit"]["input"] for pair in replication.values()),
        *corrective["targets"].values(),
    ]
    targets = {}
    for target, (commit, path, first, last) in TARGETS.items():
        raw = subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{path}"])
        text = "".join(raw.decode("utf-8").splitlines(keepends=True)[first - 1:last]).rstrip("\n")
        if not 300 <= len(text.split()) <= 500:
            raise ValueError(f"{target}: expected 300–500 target words")
        if any(overlap(text, other, 18) for other in previous):
            raise ValueError(f"{target}: overlaps an earlier experimental target")
        targets[target] = (text, {
            "repository": "nh36/caprWIP", "commit": commit, "path": path,
            "lines": [first, last], "source_sha256": sha(raw), "original_sha256": sha(text),
            "words": len(text.split()),
        })
    return targets


def ngrams(text, n):
    words = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text).casefold())
    return set(zip(*(words[i:] for i in range(n))))


def overlap(left, right, n):
    return bool(ngrams(left, n) & ngrams(right, n))


def sample(pool, excerpts):
    shuffled = sorted(pool)
    random.Random(SEED).shuffle(shuffled)
    chosen, total = [], 0
    for slug in shuffled:
        words = excerpts[slug][1]["words"]
        if total + words <= MAX_WORDS:
            chosen.append(slug)
            total += words
        if total >= MIN_WORDS:
            return chosen
    raise ValueError(f"Random pool produced only {total} words")


def read_excerpts(selection):
    result = {}
    for slug, entry in selection["excerpts"].items():
        witness = PUBLISHED / entry["pdf"]
        edition = sha(witness.read_bytes())
        if edition != entry["source_sha256"]:
            raise ValueError(f"{slug}: publication witness differs")
        mapping = Path("editorial/maps") / f"{entry['map']}.yaml"
        published = yaml.safe_load(mapping.read_text("utf-8"))["source"]
        if published["authors"] != "Nathan W. Hill":
            raise ValueError(f"{slug}: not a sole-authored publication")
        pages = subprocess.check_output(
            ["pdftotext", "-q", "-layout", str(witness), "-"]
        ).decode().split("\f")
        parts = []
        previous = None
        for page, first, last in entry["ranges"]:
            lines = pages[page - 1].splitlines()
            if not 1 <= first <= last <= len(lines):
                raise ValueError(f"{slug}: invalid extraction range")
            if previous and previous[0] == page and first > previous[1] + 1:
                parts.append("")
            if previous and previous[0] != page and (slug, page) in PAGE_HYPHENS:
                left, right = PAGE_HYPHENS[slug, page]
                if not parts[-1].endswith(left) or not lines[first - 1].lstrip().startswith(right):
                    raise ValueError(f"{slug}: unexpected hyphenated page break")
                parts[-1] = parts[-1].removesuffix("-") + lines[first - 1].lstrip()
                first += 1
            parts.extend(line.rstrip() for line in lines[first - 1:last])
            previous = page, last
        text = "\n".join(parts).strip()
        text = unicodedata.normalize("NFC", text.translate(str.maketrans({
            "ﬁ": "fi", "ﬀ": "ff", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "\u00ad": "",
        })))
        text = re.sub(r"\n{3,}", "\n\n", text)
        if BAD_TEXT.search(text) or len(text.split()) < 200 or "\n\n" not in text:
            raise ValueError(f"{slug}: corrupt or insufficient extracted prose")
        result[slug] = (text, {
            **entry, "title": published["title"], "edition": published["edition"],
            "rendition_sha256": sha(text), "words": len(text.split()),
        })
    return result


def reference(slugs, excerpts, rationales):
    parts, records, works, total = [], [], set(), 0
    seen = set()
    for slug in slugs:
        text, entry = excerpts[slug]
        if entry["map"] in works:
            raise ValueError("Do not use multiple excerpts of one work in the same corpus")
        phrases = ngrams(text, 24)
        if seen.intersection(phrases):
            raise ValueError(f"{slug}: repeated prose across reference works")
        seen.update(phrases)
        works.add(entry["map"])
        parts.append(f"<reference-work>\n{entry['title']} ({entry['year']})\n\n"
                     f"{text}\n</reference-work>")
        records.append({**entry, "id": slug, "selection_rationale": rationales[slug]})
        total += entry["words"]
    if not MIN_WORDS <= total <= MAX_WORDS:
        raise ValueError(f"Reference corpus outside word window: {total}")
    return "\n\n".join(parts), {"words": total, "passages": records}


def prepare(repo, selection_path):
    selection = yaml.safe_load(selection_path.read_text("utf-8"))
    excerpts = read_excerpts(selection)
    targets = read_targets(repo)
    manifest = load(BASELINE / "manifest.json")
    if manifest["sha256"]["proposed-requests.json"] != BASELINE_REQUEST_SHA:
        raise ValueError("Expected the exact v1 baseline request bundle")
    for name in (
        "proposed-requests.json", "authentic-reference.txt", "reference-and-preflight.json",
    ):
        if sha((BASELINE / name).read_bytes()) != manifest["sha256"][name]:
            raise ValueError(f"Baseline changed: {name}")
    frozen = load(BASELINE / "proposed-requests.json")["direct-imitation"]
    fixed = (BASELINE / "authentic-reference.txt").read_text("utf-8").removesuffix("\n")
    if not frozen["input"].startswith(REFERENCE_START + fixed + REFERENCE_END):
        raise ValueError("The fixed corpus does not match the successful request")
    fixed_meta = load(BASELINE / "reference-and-preflight.json")
    randomized = sample(selection["random_pool"], excerpts)
    prices = load_config(PLAN)["openai"]["pricing_usd_per_million"]
    requests, metadata, renditions = {}, {}, {}
    for target, (original, source) in targets.items():
        corpora = {
            "A": (fixed, {"words": fixed_meta["reference_words_excluding_labels"],
                          "passages": [{**work, "selection_rationale": "Frozen baseline"}
                                       for work in fixed_meta["works"]]}),
            "B": reference(randomized, excerpts, dict.fromkeys(randomized, "Seeded random draw")),
        }
        for arm in ("C", "D"):
            chosen = selection["matches"][target][arm]
            corpora[arm] = reference(chosen, excerpts, chosen)
        requests[target], entries = {}, {}
        for arm, (text, corpus) in corpora.items():
            if any(overlap(text, t, 18) for t, _ in targets.values()):
                raise ValueError(f"{target}/{arm}: target/reference verbatim overlap")
            body = {**frozen, "input": REFERENCE_START + text + REFERENCE_END
                    + target_input(original)}
            digest = sha(json_text(body))
            _, reserve = read_request(body, digest, original, prices)
            requests[target][arm] = body
            entries[arm] = {
                **corpus, "body_sha256": digest, "reference_sha256": sha(text),
                "reservation_usd": str(reserve),
            }
            renditions[Path("references") / target / f"{arm}.txt"] = text
        metadata[target] = {**source, "requests": entries}
        renditions[Path("targets") / f"{target}.md"] = original
    REFERENCE_SELECTION.mkdir(mode=0o700)
    atomic(REFERENCE_SELECTION / "proposed-requests.json", json_text(requests))
    atomic(REFERENCE_SELECTION / "reference-and-preflight.json", json_text({
        "protocol": "reference-selection-v1", "targets": metadata, "seed": SEED,
        "random_pool": selection["random_pool"], "random_draw": randomized,
        "selection_sha256": sha(selection_path.read_bytes()),
        "baseline_requests_sha256": manifest["sha256"]["proposed-requests.json"],
        "extractor": subprocess.run(["pdftotext", "-v"], check=True, capture_output=True,
                                    text=True).stderr.splitlines()[0],
    }))
    for name, text in renditions.items():
        atomic(REFERENCE_SELECTION / name, text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capr", type=Path, default=Path.home() / "Code/capr")
    parser.add_argument("--selection", type=Path,
                        default=Path("editorial/reference-selection-v1.yaml"))
    args = parser.parse_args()
    prepare(args.capr, args.selection)
