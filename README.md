# ISED Canadian Amateur Radio Study Guide Pipeline (`ised-ham-guide`)

Automated, local-first pipeline that converts the official **ISED Basic Qualification** delimited question bank into individual Markdown study pages for `paniclab.org` and downstream Pandoc/Typst ebook compilation.

## Architecture

Each ISED section (`B-001` through `B-008`) runs independently through a three-stage loop:

1. **Fetch & Slice (`bin/fetch-ised-bank.fish`, `bin/slice-section.fish`)**  
   Downloads the official ISED Basic delimited TXT ZIP archive and splits a chosen section into normalized per-question seed files.
2. **Stage 1 — Draft (`bin/draft-section.fish`)**  
   Pipes each question seed into `aichat` using the hosted **Gemma 4 MoE** model (`ham-drafter` role) with rate-limit pacing, backoff, and resume-on-restart support.
3. **Stage 2 — Fact-Check & Diagram Triage (`bin/review-section.fish`, `bin/apply-fixes.fish`)**  
   Sends each draft to a larger model (`ham-editor` role) that outputs a compact **TOML verdict** (`status = "pass" | "fix"`, `needs_diagram = true | false`, `diagram_spec`). Returning a short verdict avoids paying frontier output token rates to rewrite accurate pages. Flagged pages are patched by `bin/apply-fixes.fish`.
4. **Stage 3 — Local SVG Diagrams & Assembly (`bin/generate-diagrams.fish`, `bin/assemble-section.fish`)**  
   Generates uniform inline SVGs via your local **AMD Lemonade Server** model (`ham-svg` role) only for questions flagged `needs_diagram = true`, validates XML with `xmllint`, and assembles final Markdown pages in `output/markdown/<section>/`.

## Prerequisites

- **Fish shell** (`fish`)
- **`aichat`** configured with your hosted Google/Mistral keys and local Lemonade endpoint
- Standard CLI tools: `curl`, `unzip`, `grep`, `awk`, `sed`
- Optional (recommended): `xmllint` (from `libxml2`) for strict SVG XML validation
- Optional (ebook build): `pandoc` and `typst`

## Quick Start

```fish
# 1. Verify model identifiers in config.toml match your aichat setup
aichat --list-models

# 2. Install the aichat roles into ~/.config/aichat/roles/
./bin/install-roles.fish

# 3. Download and extract the official ISED Basic delimited question bank
./bin/fetch-ised-bank.fish

# 4. Slice a single section (for example, B-001 Regulations and Policies)
./bin/slice-section.fish B-001

# 5. Run Stage 1 (Gemma MoE drafting with rate-limit pacing)
./bin/draft-section.fish B-001

# 6. Run Stage 2 (Larger model fact-check + diagram triage)
./bin/review-section.fish B-001
./bin/apply-fixes.fish B-001

# 7. Run Stage 3 (Local Lemonade SVG generation + final page assembly)
./bin/generate-diagrams.fish B-001
./bin/assemble-section.fish B-001
```

## Resuming Interrupted Runs

Every stage checks for existing non-empty output files before calling `aichat`. If a rate limit hits or you stop a run mid-section, re-running the same command skips completed questions and resumes where it left off.

## Configuration

All model IDs, rate-limit delays, backoff timings, and paths live in `config.toml`. You can override the `aichat` roles directory by setting `AICHAT_CONFIG_DIR`.
