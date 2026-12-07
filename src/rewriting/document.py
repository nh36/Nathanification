"""Lossless block reconstruction and conservative span protection."""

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
    def read(cls, path: Path, locks: list[str] | None = None) -> "Document":
        if path.suffix.lower() not in {".md", ".markdown", ".txt"}:
            raise ValueError("Only UTF-8 .md, .markdown, and .txt are supported")
        return cls.prepare(path.read_bytes().decode("utf-8"), locks)

    @classmethod
    def prepare(cls, text: str, locks: list[str] | None = None) -> "Document":
        if "⟦" in text or "⟧" in text:
            raise ValueError("Input contains reserved protection delimiters")
        explicit = [re.compile(pattern) for pattern in locks or []]
        blocked = [(m.start(), m.end()) for m in SPECIAL.finditer(text)]
        blocks = []
        reference_section = False
        for number, match in enumerate(re.finditer(r"(?s)\S.*?(?=\r?\n[ \t]*\r?\n|\Z)", text)):
            original = match[0].rstrip()
            if re.match(r"(?i)^#{1,6}\s+(?:notes|references|bibliography)\b", original):
                reference_section = True
            elif re.match(r"^#{1,6}\s", original):
                reference_section = False
            if (reference_section or STRUCTURE.search(original)
                    or any(match.start() < end and match.end() > start for start, end in blocked)
                    or any(pattern.search(original) for pattern in explicit)
                    or not re.search(r"[a-zA-Z]{2}", original)
                    or re.search(r"(?m)^(?:\s*[-=]{3,}|\s{2}\S)", original)
                    or re.search(r"\[\w+\]:|!\[|\\[a-zA-Z]+\{|\$[^$]+\$", original)):
                continue
            spans = {}

            def mask(span):
                key = f"⟦P{len(spans) + 1}⟧"
                spans[key] = span[0]
                return key

            if len(original) >= 100000:
                raise ValueError("Paragraph too large; split the input into smaller sections")
            masked = re.sub(r"\r?\n", " ", RAW.sub(mask, original))
            if not re.search(r"[a-zA-Z]{2}", TOKEN.sub("", masked)):
                continue
            blocks.append(Block(f"p{number + 1}", match.start(), match.start() + len(original),
                                original, masked, spans))
        return cls(text, blocks)

    def reconstruct(self, revisions: dict[str, str]) -> str:
        if set(revisions) != {block.id for block in self.blocks}:
            raise ValueError("The candidate must return every editable paragraph ID exactly once")
        output = self.text
        for block in reversed(self.blocks):
            output = output[:block.start] + block.restore(revisions[block.id]) + output[block.end:]
        return output
