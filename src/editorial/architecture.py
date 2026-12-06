"""Line-located structural inventory for Pandoc Markdown manuscripts."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re

from markdown_it import MarkdownIt


NOTE = re.compile(r"^ {0,3}\[\^([^\]\s]+)\]:")
NOTE_REF = re.compile(r"\[\^([^\]\s]+)\](?!:)")
CAPTION = re.compile(r"^ {0,3}(?::|Table:)\s+")


def _note_reference(state, silent):
    match = NOTE_REF.match(state.src, state.pos, state.posMax)
    if match is None:
        return False
    if not silent:
        state.push("footnote_reference", "", 0).content = match[1]
    state.pos = match.end()
    return True


PARSER = MarkdownIt("commonmark").enable("table")
PARSER.inline.ruler.before("link", "footnote_reference", _note_reference)


def inventory(path: Path) -> dict:
    raw = path.read_bytes()
    lines = raw.decode("utf-8-sig").splitlines()
    body = lines.copy()
    front_matter = None
    if body and body[0] == "---":
        end = next((i for i, line in enumerate(body[1:], 1) if line in {"---", "..."}), None)
        if end is not None:
            front_matter = [1, end + 1]
            body[:end + 1] = [""] * (end + 1)

    protected = set()
    for token in PARSER.parse("\n".join(body)):
        if token.type in {"fence", "code_block", "html_block"} and token.map:
            protected.update(range(*token.map))

    notes = []
    i = 0
    while i < len(body):
        match = NOTE.match(body[i])
        if i in protected or match is None:
            i += 1
            continue
        start = i
        i += 1
        while i < len(body):
            if body[i].startswith(("    ", "\t")):
                i += 1
            elif not body[i].strip() and i + 1 < len(body) and body[i + 1].startswith(("    ", "\t")):
                i += 1
            else:
                break
        notes.append({"id": match[1], "lines": [start + 1, i]})
        body[start:i] = [""] * (i - start)

    sections = []
    blocks = []
    references = defaultdict(list)
    stack = []
    tokens = PARSER.parse("\n".join(body))
    row_span = None
    for index, token in enumerate(tokens):
        if token.type == "tr_open" and token.map:
            row_span = [token.map[0] + 1, token.map[1]]
        elif token.type == "tr_close":
            row_span = None

        if token.type == "inline":
            # Report the containing block, or the row for inline table cells.
            span = [token.map[0] + 1, token.map[1]] if token.map else row_span
            if span:
                for child in token.children or []:
                    if child.type == "footnote_reference":
                        references[child.content].append(span)

        if not token.map:
            continue
        start, end = token.map
        span = [start + 1, end]
        if token.type == "heading_open" and token.level == 0:
            level = int(token.tag[1:])
            while stack and stack[-1]["level"] >= level:
                stack.pop()["lines"][1] = start
            heading = {
                "title": tokens[index + 1].content,
                "level": level,
                "lines": [start + 1, len(lines)],
                "heading_lines": span,
                "parent": stack[-1]["heading_lines"][0] if stack else None,
                "children": [],
                "direct_blocks": [],
            }
            if stack:
                stack[-1]["children"].append(start + 1)
            sections.append(heading)
            stack.append(heading)

        if token.level != 0:
            continue
        kinds = {
            "paragraph_open": "paragraph", "table_open": "table",
            "blockquote_open": "quotation", "bullet_list_open": "list",
            "ordered_list_open": "list", "fence": "code", "code_block": "code",
        }
        kind = kinds.get(token.type)
        if kind is None:
            continue
        if kind == "paragraph" and CAPTION.match(body[start]):
            kind = "caption"
        block = {"lines": span, "kind": kind, "section": stack[-1]["heading_lines"][0] if stack else None}
        blocks.append(block)
        if stack:
            stack[-1]["direct_blocks"].append(start + 1)

    note_ids = {note["id"] for note in notes}
    return {
        "version": 1,
        "source": {"file": path.name, "sha256": sha256(raw).hexdigest(), "lines": len(lines)},
        "front_matter": front_matter,
        "sections": sections,
        "blocks": blocks,
        "empty_parents": [
            section["heading_lines"][0] for section in sections
            if section["children"] and not section["direct_blocks"]
        ],
        "notes": notes,
        "note_references": dict(references),
        "undefined_note_ids": sorted(references.keys() - note_ids),
        "unreferenced_note_ids": sorted(note_ids - references.keys()),
    }
