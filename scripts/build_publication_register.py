"""Reconcile bibliographic leads from saved TCD and SOAS profile pages."""

import argparse
import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import yaml
from lxml import html

TCD_GENRES = {
    "Journal Article": "article", "Book Chapter": "chapter", "Book": "book",
    "Review": "review", "Review Article": "review article", "Translation": "translation",
    "Journal Title": "editorial role", "Conference Paper": "conference paper",
}
SOAS_GENRES = {
    "authored-books": "book", "articles": "article", "book-chapters": "chapter",
    "book-reviews": "review", "edited-book-or-journal-volume": "edited volume",
    "monographs-and-working-papers": "working paper", "conference-items": "conference paper",
}
HILL = re.compile(r"Hill, Nathan(?:\.? W\.?)?|Nathan W\. Hill", re.I)


def clean(text):
    return " ".join(text.split())


def key(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text).casefold() if c.isalnum())


def role(authors):
    if HILL.fullmatch(authors):
        return "sole"
    if HILL.search(authors):
        return "joint"
    return "unverified"


def tcd_rows(path):
    for row in html.parse(str(path)).xpath("//li[@data-pubid]"):
        labels = row.xpath("./span[1]/text()[1]")
        if not labels:
            continue
        category, _, date = labels[0].partition(",")
        if category not in TCD_GENRES:
            continue
        before = clean(row.text or "")
        italic = row.xpath("./i[1]")
        italic_title = clean(italic[0].text_content()) if italic else ""
        citation = clean("".join(row.xpath("./text() | ./i//text()")))
        kind = TCD_GENRES[category]
        authors = ""
        if kind == "chapter":
            title = before.split(" in,")[0]
            match = re.search(r"\[([^\[\]]+)\]\s*$", citation)
            if match:
                authors = match[1]
        elif kind == "book":
            title, authors = italic_title, before.strip(" ,")
        else:
            # One trailing author ends in a comma-space before the title.
            match = re.match(r"^(.*?Hill, Nathan(?:\.? W\.?)?(?:;[^,]+,\s*[^,;]+)*),\s*(.*)$", before, re.I)
            if match and not re.search(r";\s*[A-Z]", match[2]):
                authors, title = match[1], match[2].strip(" ,")
            else:
                title = before
            if not title:
                title = italic_title
        links = row.xpath(".//a/@href")
        yield dict(id="tcd:" + row.get("data-pubid"), category=category, kind=kind,
                   year=date.strip(" ,"), title=title or citation, authors=authors,
                   citation=citation, links=list(dict.fromkeys(links)))


def soas_rows(path):
    for heading in html.parse(str(path)).xpath('//div[starts-with(@id,"tab-content-")]//h4'):
        tab = heading.xpath('ancestor::div[starts-with(@id,"tab-content-")][1]/@id')[0]
        category = tab.removeprefix("tab-content-").rsplit("-", 1)[0]
        if category not in SOAS_GENRES:
            continue
        links = heading.getparent().xpath("./a/@href")
        citation = clean(heading.getnext().text_content())
        year = re.search(r"(?:\(|,\s*)(19\d\d|20\d\d)\b", citation)
        yield dict(id="soas:" + links[0].rsplit("/", 1)[-1],
                   category=category, kind=SOAS_GENRES[category], year=year[1] if year else "",
                   title=clean(heading.text_content()), authors=citation[:year.start()].strip(" ,")
                   if year else "", citation=citation, links=links)


def write_tsv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0], delimiter="\t", lineterminator="\n",
                                quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tcd", type=Path)
    parser.add_argument("soas", type=Path)
    parser.add_argument("--catalog", type=Path, default=Path("editorial/catalog"))
    args = parser.parse_args()
    catalog = args.catalog
    overrides = yaml.safe_load((catalog / "reconciliations.yaml").read_text())
    rows = {r["id"]: r for r in [*tcd_rows(args.tcd), *soas_rows(args.soas)]}
    write_tsv(catalog / "institutional-records.tsv", [
        {**r, "links": " | ".join(r["links"])} for r in rows.values()
    ])

    grouped = {id: list(record["records"]) for id, record in overrides.items()}
    assigned = {id for ids in grouped.values() for id in ids}
    assert len(assigned) == sum(map(len, grouped.values())) and assigned.issubset(rows)
    by_title = defaultdict(list)
    for id, row in rows.items():
        if id not in assigned:
            by_title[key(row["title"])].append(id)
    for ids in by_title.values():
        # Merge a unique exact title pair only if the source classifications and dates agree.
        if len(ids) == 2:
            a, b = map(rows.__getitem__, ids)
            if (a["id"].split(":")[0] != b["id"].split(":")[0]
                and a["kind"] == b["kind"] and a["year"] == b["year"]
                and a["year"] and role(a["authors"]) == role(b["authors"])
                and len(key(a["title"])) >= 18):
                grouped[ids[0]] = ids
                continue
        grouped.update((id, [id]) for id in ids)
    register = []
    for id, ids in grouped.items():
        override = overrides.get(id, {})
        witnesses = [rows[item] for item in ids]
        display = next((r for r in witnesses if r["id"].startswith("soas:")),
                       witnesses[0] if witnesses else {
                           "authors": override["authors"],
                           "title": override["title"],
                           "kind": override["genre"],
                       })
        authors = override.get("authors", display["authors"])
        identity = "matched leads" if len(witnesses) > 1 else "single lead"
        if override.get("excluded"):
            identity = "excluded"
        elif override.get("verified"):
            identity = "verified"
        register.append(dict(
            work_id=id, title=override.get("title", display["title"]),
            genre=override.get("genre", display["kind"]), authorship=role(authors), authors=authors,
            profile_years=" | ".join(sorted({r["year"] for r in witnesses if r["year"]})),
            identity=identity,
            records=" | ".join(ids), published_edition=override.get("published_edition", ""),
            source_state=override.get("source_state", "unassessed"),
            analysis_state="candidate map" if override.get("map") else "pending",
            map=override.get("map", ""), note=override.get("note", ""),
        ))
    write_tsv(catalog / "coverage.tsv", sorted(register, key=lambda row: (
        row["genre"], row["authorship"], row["profile_years"], row["title"].casefold()
    )))


if __name__ == "__main__":
    main()
