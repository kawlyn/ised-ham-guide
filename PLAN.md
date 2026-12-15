# Implementation & Execution Plan

Sequential milestones to bring the `ised-ham-guide` pipeline from scaffold to full 8-section Basic Qualification study guide.

## Milestone 1: Environment & Role Setup
- Verify `fish`, `aichat`, `curl`, `unzip`, and `xmllint` are installed.
- Confirm exact model identifiers for hosted Gemma 4 MoE, your larger editor model, and your local Lemonade SVG model in `config.toml`.
- Install the three `aichat` roles with `./bin/install-roles.fish`.

**Verification:**
```fish
for scriptPath in bin/*.fish; fish -n $scriptPath; or exit 1; end
./bin/install-roles.fish
ls -l ~/.config/aichat/roles/ham-*.md
```

## Milestone 2: Fetch & Verify ISED Delimited Bank
- Run `./bin/fetch-ised-bank.fish` to pull the official ISED Basic Qualification delimited TXT ZIP.
- Inspect the first 3 lines of the extracted TXT file to verify column ordering and delimiter character (`;` vs `|`), adjusting `bin/slice-section.fish` if ISED changed the column layout in the July 2025+ bank.
- Slice `B-001` into `data/seeds/B-001/`.

**Verification:**
```fish
./bin/fetch-ised-bank.fish
./bin/slice-section.fish B-001
count data/seeds/B-001/*.txt
cat (ls data/seeds/B-001/*.txt | head -n 1)
```

## Milestone 3: Single-Question End-to-End Dry Run
- Run Stages 1, 2, 2b, 3, and assembly on a single test question (using `--limit 1` or a 1-file test section) before processing a full section.
- Inspect the generated draft, TOML review verdict, and (if triggered) local SVG diagram.
- Tune `drafterDelaySec` in `config.toml` if Google AI Studio returns HTTP 429 rate-limit errors.

**Verification:**
```fish
./bin/draft-section.fish B-001 --limit 2
./bin/review-section.fish B-001 --limit 2
./bin/apply-fixes.fish B-001 --limit 2
./bin/generate-diagrams.fish B-001 --limit 2
./bin/assemble-section.fish B-001
ls -lh output/markdown/B-001/
```

## Milestone 4: Section-by-Section Production Runs (`B-001` through `B-008`)
- Process one section at a time (`B-001`, then `B-002`, ..., `B-008`) to keep rate limits, review costs, and QA manageable.
- Spot-check `work/reviews/<section>/*.toml` after each section to monitor pass/fix ratios and diagram counts.

**Verification:**
```fish
grep -l 'status = "fix"' work/reviews/B-001/*.toml | wc -l
grep -l 'needs_diagram = true' work/reviews/B-001/*.toml | wc -l
```

## Milestone 5: Publishing & Ebook Packaging
- Sync `output/markdown/` into the `paniclab.org` static site content tree.
- Add a Pandoc + Typst build script in `bin/` to compile all 8 sections and inline SVGs into the print-ready PDF/ebook edition.

**Verification:**
```fish
find output/markdown -name '*.md' | wc -l
```
