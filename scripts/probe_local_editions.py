"""Propose private PDF leads for sole-authored articles using front-page text."""

import argparse
import csv
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_publication_register import key


def scan(path):
    try:
        result = subprocess.run(
            ["pdftotext", "-f", "1", "-l", "3", str(path), "-"],
            capture_output=True, timeout=8, check=True,
        )
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        return path, None
    return path, key(result.stdout.decode("utf-8", "replace"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("coverage", type=Path)
    parser.add_argument("summary", type=Path)
    parser.add_argument("private_matches", type=Path)
    args = parser.parse_args()
    with args.coverage.open(encoding="utf-8") as file:
        candidates = {
            row["work_id"]: key(row["title"])
            for row in csv.DictReader(file, delimiter="\t")
            if row["genre"] == "article" and row["authorship"] == "sole"
        }

    hits = Counter()
    paths = sorted(path for path in args.archive.rglob("*") if path.suffix.casefold() == ".pdf")
    if not paths:
        parser.error("No PDFs found under the archive root")
    errors = 0
    with (ThreadPoolExecutor(8) as pool,
          args.private_matches.open("w", encoding="utf-8", newline="") as file):
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["work_id", "local_path"])
        for path, content in pool.map(scan, paths):
            if content is None:
                errors += 1
                continue
            if "nathanwhill" in content:
                for work, title in candidates.items():
                    if len(title) >= 18 and title in content:
                        hits[work] += 1
                        writer.writerow([work, path])

    with args.summary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["work_id", "front_page_title_hits", "probe_state"])
        for work, title in sorted(candidates.items()):
            if len(title) < 18:
                writer.writerow([work, "", "title too short"])
            else:
                writer.writerow([work, hits[work], "candidate found" if hits[work] else "no hit"])
    print(f"{len(paths)} PDFs, {errors} extraction errors, {sum(hits.values())} file hits")


if __name__ == "__main__":
    main()
