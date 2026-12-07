"""Lossless block reconstruction and conservative span protection."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import regex as re

TOKEN = re.compile(r"⟦P\d+⟧")
FORM = r"[\p{L}\p{M}\p{N}\[\]ʰˤːˀ'-]"
RAW = re.compile(
    r"`[^`\n]+`|!?\[[^\]\n]+\]\([^\n)]+\)|"
    r"(?m:<!--.*?-->)|"
    r"\([^()\n]*\b(?:1[5-9]|20)\d{2}[a-z]?\b[^()\n]*\)|"
    r"[A-Z][\w’'-]*(?: (?:and|&|[A-Z][\w’'-]*)){0,5}"
    r" \((?:1[5-9]|20)\d{2}[a-z]?[^()\n]*\)|"
    r"“[^”\n]+”|‘[^’\n]+’|(?<!\w)\"[^\"\n]+\"|(?<!\w)'[^'\n]+?'(?!\w)|"
    r"<[^<>\n]+>|https?://[^\s<>]+|"
    r"\*\*[^*\n]+\*\*|(?<!\w)\*[^*\n]+\*|(?<!\w)_[^_\n]+_|"
    rf"\\?\*(?:[CN]\.(?!{FORM})|{FORM}+(?:\.{FORM}+)*)|\[[^\]\n]+\]|"
    r"[\p{Han}\p{Tibetan}\p{Myanmar}\p{Devanagari}]+|"
    r"[\w\p{M}ːʰˤ]*[\u0250-\u02af\u1d00-\u1d7f⁰¹²³⁴⁵⁶⁷⁸⁹]"
    r"[\w\p{M}ːʰˤ]*|"
    r"(?<!\w)[+-]?\d+(?:[.,:/–-]\d+)*(?:%|[a-z](?!\w))?"
)
# A closing emphasis delimiter cannot follow whitespace or begin another form.
_LEGACY_EMPHASIS = r"(?<!\w)\*[^*\n]+\*"
FLEX_RAW = re.compile(RAW.pattern.replace(
    _LEGACY_EMPHASIS, r"(?<![\w\\])\*(?![\s*])[^*\n]*?(?<!\s)\*(?![\p{L}\p{M}])"
))
PANDOC_INLINE = r"\\(?:emph|textsuperscript)\{[^{}\r\n\\]+\}"
PANDOC_RAW = re.compile(
    PANDOC_INLINE + r"|⟨[^⟨⟩\r\n]+⟩|(?<![\w/])/[^/\s]+/(?![\w/])|"
    r"\b(?:Section|Appendix|Table|Figure) (?:\d+|[A-Z])\b|" + FLEX_RAW.pattern
)
NOTE_DEFINITION = re.compile(r"(?m)^ {0,3}\[\^[^\]\n]+\]:")
LITERAL_ABSTRACT = re.compile(r"(?m)^abstract: \|\n  (?P<text>\S[^\n]*(?:\n  \S[^\n]*)*)")
NOTE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\[\^[^\]\n]+\]")


def note_anchors(text: str, scanner=FLEX_RAW) -> Counter:
    """Track callouts immediately attached to a recognized form or quoted gloss."""
    matches = list(scanner.finditer(text))
    return Counter(
        (left[0], right[0]) for left, right in zip(matches, matches[1:])
        if NOTE.fullmatch(right[0]) and not NOTE.fullmatch(left[0])
        and text[left.end():right.start()] in ("", ",")
    )
STRUCTURE = re.compile(r"(?m)^\s*(?:#{1,6}\s|[-+*]\s|\d+[.)]\s|>| {4}|\t|\|)")
SPECIAL = re.compile(
    r"(?ms)^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n"
    r".*?(?:^ {0,3}(?P=fence)[ \t]*(?=\n|$)|\Z)"
    r"|<!--.*?(?:-->|\Z)|\A---[ \t]*\n.*?^---[ \t]*(?=\n|$)"
)


@dataclass
class Block:
    id: str
    start: int
    end: int
    original: str
    masked: str
    spans: dict[str, str]
    pandoc: bool = False

    def normalize_revision(self, text: str, *, masked: bool) -> str:
        """Preserve exact atoms while allowing order changes subject to fresh review."""
        if text == self.original or (masked and text == self.masked):
            return self.original
        if self.pandoc and self.original.startswith(": "):
            raise ValueError(f"{self.id}: keep the Pandoc table caption unchanged")
        text = " ".join(line.strip() for line in text.strip().splitlines())
        if masked:
            tokens = TOKEN.findall(text)
            if Counter(tokens) != Counter(self.spans.keys()):
                raise ValueError(f"{self.id}: protected placeholders lost, added or duplicated")
            text = TOKEN.sub(lambda m: self.spans[m[0]], text)
        scanner = PANDOC_RAW if self.pandoc else FLEX_RAW
        found = [m[0] for m in scanner.finditer(text)]
        if Counter(found) != Counter(self.spans.values()):
            raise ValueError(f"{self.id}: protected forms, citations or markers changed")
        if note_anchors(text, scanner) != note_anchors(self.original, scanner):
            raise ValueError(f"{self.id}: note marker detached from its protected anchor")
        remainder = scanner.sub("", text)
        if (not text or STRUCTURE.match(text)
                or re.search(r"[*_`<>|⟦⟧]|\[[^\]]*\]", remainder)
                or (self.pandoc and re.search(r"[\\${}⟨⟩]", remainder))):
            raise ValueError(f"{self.id}: expected ordinary prose without new markup")
        for punctuation in ("..", ",,", ".;", ".,"):
            if text.count(punctuation) > self.original.count(punctuation):
                raise ValueError(f"{self.id}: doubled punctuation")
        if self.original.endswith(":") and not text.endswith(":"):
            raise ValueError(f"{self.id}: retain the colon introducing the fixed display")
        return text

    def mask_candidate(self, revision: str) -> str:
        if revision == self.original:
            return self.masked
        if [m[0] for m in RAW.finditer(revision)] != list(self.spans.values()):
            raise ValueError(f"{self.id}: protected text changed or moved")
        identifiers = iter(self.spans)
        return RAW.sub(lambda _: next(identifiers), revision)

    def restore(self, revision: str) -> str:
        if revision == self.masked:
            return self.original
        if not revision or revision != revision.strip() or revision.splitlines() != [revision]:
            raise ValueError(f"{self.id}: expected one nonempty paragraph")
        if TOKEN.findall(revision) != list(self.spans):
            raise ValueError(f"{self.id}: protected spans missing, duplicated, or reordered")
        remainder = TOKEN.sub("", revision)
        if (RAW.search(remainder) or "⟦" in remainder or "⟧" in remainder
                or re.search(r"[*_`<>|]|\[[^\]]*\]", remainder)
                or STRUCTURE.match(revision)):
            raise ValueError(f"{self.id}: new protected material or markup")
        restored = TOKEN.sub(lambda m: self.spans[m[0]], revision)
        for punctuation in ("..", ",,", ".;", ".,"):
            if restored.count(punctuation) > self.original.count(punctuation):
                raise ValueError(f"{self.id}: new doubled punctuation at a protected boundary")
        return restored


@dataclass
class Document:
    text: str
    blocks: list[Block]

    @classmethod
    def read(cls, path: Path, locks: list[str] | None = None, *,
             flexible=False, pandoc=False, abstract=False) -> "Document":
        if path.suffix.lower() not in {".md", ".markdown", ".txt"}:
            raise ValueError("Only UTF-8 .md, .markdown, and .txt are supported")
        return cls.prepare(path.read_bytes().decode("utf-8"), locks,
                           flexible=flexible, pandoc=pandoc, abstract=abstract)

    @classmethod
    def prepare(cls, text: str, locks: list[str] | None = None, *,
                flexible=False, pandoc=False, abstract=False) -> "Document":
        if "⟦" in text or "⟧" in text:
            raise ValueError("Input contains reserved protection delimiters")
        explicit = [re.compile(pattern) for pattern in locks or []]
        blocked = [(m.start(), m.end()) for m in SPECIAL.finditer(text)]
        blocks = []
        scanner = PANDOC_RAW if pandoc else FLEX_RAW if flexible else RAW

        def make_block(identifier, original, start):
            spans = {}

            def mask(span):
                key = f"⟦P{len(spans) + 1}⟧"
                spans[key] = span[0]
                return key

            masked = re.sub(r"\r?\n", " ", scanner.sub(mask, original))
            return Block(identifier, start, start + len(original), original, masked, spans, pandoc)

        if abstract:
            frontmatter = SPECIAL.match(text) if text.startswith("---\n") else None
            match = LITERAL_ABSTRACT.search(frontmatter[0]) if frontmatter else None
            if not match:
                raise ValueError("Expected a single-paragraph indented literal YAML abstract")
            blocks.append(make_block("abstract", match["text"], match.start("text")))
        reference_section = False
        for number, match in enumerate(re.finditer(r"(?s)\S.*?(?=\r?\n[ \t]*\r?\n|\Z)", text)):
            original = match[0].rstrip()
            if re.match(r"(?i)^#{1,6}\s+(?:notes|references|bibliography)\b", original):
                reference_section = True
            elif re.match(r"^#{1,6}\s", original):
                reference_section = False
            untrusted_markup = re.sub(PANDOC_INLINE, "", original) if pandoc else original
            if (reference_section or STRUCTURE.search(original)
                    or (pandoc and NOTE_DEFINITION.search(original))
                    or any(match.start() < end and match.end() > start for start, end in blocked)
                    or any(pattern.search(original) for pattern in explicit)
                    or not re.search(r"[a-zA-Z]{2}", original)
                    or re.search(r"(?m)^(?:\s*[-=]{3,}|\s{2}\S)", original)
                    or re.search(r"\[\w+\]:|!\[|\\[a-zA-Z]+\{|\$[^$]+\$", untrusted_markup)):
                continue
            if len(original) >= 100000:
                raise ValueError("Paragraph too large; split the input into smaller sections")
            block = make_block(f"p{number + 1}", original, match.start())
            if not re.search(r"[a-zA-Z]{2}", TOKEN.sub("", block.masked)):
                continue
            blocks.append(block)
        return cls(text, blocks)

    def reconstruct(self, revisions: dict[str, str]) -> str:
        if set(revisions) != {block.id for block in self.blocks}:
            raise ValueError("The candidate must return every editable paragraph ID exactly once")
        output = self.text
        for block in reversed(self.blocks):
            output = output[:block.start] + block.restore(revisions[block.id]) + output[block.end:]
        return output

    def render(self, revisions: dict[str, str]) -> str:
        """Reconstruct locally from already validated paragraph replacements."""
        if set(revisions) - {block.id for block in self.blocks}:
            raise ValueError("Revision refers to an unknown or read-only block")
        output = self.text
        for block in reversed(self.blocks):
            if block.id in revisions:
                output = output[:block.start] + revisions[block.id] + output[block.end:]
        return output

    def following_apparatus(self, identifier: str) -> str:
        """Return the immutable gap after a target in its original bytes."""
        for index, block in enumerate(self.blocks):
            if block.id == identifier:
                end = self.blocks[index + 1].start if index + 1 < len(self.blocks) else None
                return self.text[block.end:end].strip()
        raise ValueError("Unknown target")

    def local_context(self, identifiers: list[str], radius: int | None = None) -> str:
        if radius is None:
            return self.text
        first, last = self.context_bounds(identifiers, radius)
        start = self.blocks[first - 1].end if first else 0
        end = self.blocks[last + 1].start if last + 1 < len(self.blocks) else None
        return self.text[start:end]

    def context_bounds(self, identifiers: list[str], radius: int) -> tuple[int, int]:
        if type(radius) is not int or radius < 0:
            raise ValueError("context_radius must be a nonnegative integer")
        positions = [i for i, block in enumerate(self.blocks) if block.id in identifiers]
        first = max(0, min(positions) - radius)
        last = min(len(self.blocks) - 1, max(positions) + radius)
        return first, last

    def context(self, editable: set[str], revisions: dict[str, str] | None = None) -> list[dict]:
        """Expose the complete section in reading order, including immutable apparatus."""
        result = []
        cursor = 0
        for block in self.blocks:
            fixed = self.text[cursor:block.start]
            if fixed.strip():
                result.append({"role": "read-only", "text": fixed.strip()})
            result.append({
                "role": "target" if block.id in editable else "read-only",
                "id": block.id, "text": (revisions or {}).get(block.id, block.original),
            })
            cursor = block.end
        if self.text[cursor:].strip():
            result.append({"role": "read-only", "text": self.text[cursor:].strip()})
        return result
