# Nathanification Machine - Quick Start

A prose-style analysis tool for Nathan Hill's scholarly writing.

## Installation

```bash
cd /path/to/Nathanification
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

### Rewrite with the OpenAI API

See [API setup and the synthetic preflight](editorial/REWRITING_API.md)
before sending any manuscript or excerpt. Install the optional SDK with
`pip install -e '.[llm]'`.

For the frozen Hay trial, use the
[standalone Mac launcher](editorial/REWRITING_API.md#run-the-prepared-hay-comparison-on-your-mac).

### Rewrite scholarly prose locally

For local model setup and blind comparisons, see
[rewriting and experiments](editorial/REWRITING.md).

```sh
nathanify rewrite draft.md --output revised.md --condition B \
  --config config/rewrite/local-prose-v2.yaml \
  --endpoint http://127.0.0.1:18088/v1
```

### Analyze a document

```bash
python -m src.cli analyze path/to/draft.txt
python -m src.cli analyze path/to/article.pdf -o outputs/reports
```

### Quick analysis of text

```bash
python -m src.cli quick "This delves into the complexities of the data."
```

Or pipe text:
```bash
echo "It is important to note that the analysis was conducted." | python -m src.cli quick
```

### Options

- `-o, --output DIR` — Save reports to directory
- `-s, --min-severity` — Filter by severity (info, low, medium, high)
- `-f, --format` — Output format (rich, markdown, json)
- `-c, --config` — Custom config directory

## What It Detects

### High Priority (AI markers)
- "delve into", "navigate the complexities"
- "in today's world", "play a crucial role"
- "rich tapestry", "shed light on"

### Medium Priority
- Passive voice constructions
- Academic padding ("It is important to note that")
- Nominalizations ("make a determination" → "determine")

### Low Priority
- Weak hedging ("somewhat", "quite", "rather")
- Weak expletive openings ("There is", "It is")

### Script Detection
- Tibetan, Chinese, Devanagari, Greek, Burmese
- Alerts when non-Latin scripts may need transliteration

## Configuration

Edit files in `config/` to customize:
- `preferences.yaml` — Preferred terms and patterns
- `dispreferred.yaml` — Clichés and AI markers
- `transliteration_rules.yaml` — Script conventions
- `rhetorical_patterns.yaml` — Argument structure

## Output

Reports include:
- Word count, sentence count
- Passive voice density (per 100 words)
- AI prose score (0 = human, 1 = AI-like)
- Script distribution
- Detailed flags with suggestions

## Example

```
$ python -m src.cli analyze my_draft.txt

╭────────── Summary ──────────╮
│ Word count: 1500            │
│ Passive density: 2.3        │
│ AI score: 0.15              │
│ Issues found: 8             │
╰─────────────────────────────╯
```
