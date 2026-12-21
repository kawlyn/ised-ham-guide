# Agent Notes — ised-ham-guide

> Last updated: 2026-12-21 (post-B-001 complete pipeline)
> Next: B-002 through B-008 production runs

## Project State

**B-001 is FULLY COMPLETE** — all 5 stages done, 199 final pages in `output/markdown/B-001/`.

- **199/199 drafts** — 196 model + 3 manual, all clean
- **199/199 reviews** — 147 pass, 52 patched (was fix)
- **1/1 SVG diagram** — B-001-017-003 (RF chain measurement points)
- **199/199 assembled** final Markdown pages
- 196 model-drafted by local Gemma 12B, 3 manually drafted (see Known Issues)
- Stages 2-5 (review, fix, diagrams, assembly) NOT yet run

## Model Configuration (config.toml)

| Stage | Model | Provider | Cost |
|---|---|---|---|
| 1 — Draft | `lemonade:Gemma-4-12B-it-GGUF` | Local Lemonade | FREE |
| 2 — Review | `mistral:mistral-5-flash` | Hosted Mistral | $0.21/$0.60 per 1M |
| 2b — Fix | `mistral:mistral-5-nano` | Hosted Mistral | $0.105/~$0.30 per 1M |
| 3 — SVG | `mistral:mistral-5-nano` | Hosted Mistral | $0.105/~$0.30 per 1M |

## aichat Config Changes Made

File: `~/.config/aichat/config.yaml`

1. Added `google` provider (type: gemini) with `gemma-4-26b-a4b-it` and `gemma-4-31b-it`
2. Added `Gemma-4-12B-it-GGUF` to `lemonade` provider
3. Added `mistral-5-flash` and `mistral-5-nano` to `mistral` provider

## Code Fixes Applied This Session

### 1. Reasoning leakage strip (`bin/draft-section.fish`)
Models emit chain-of-thought before Markdown. Added `awk` post-processing that:
- Skips `<think>...</think>` blocks
- Skips `# ` inside backticks (reasoning references)
- Extracts from first real `# ` heading onward (handles mid-line headings)

### 2. Exponential backoff (`config.toml` + `bin/draft-section.fish` + `bin/review-section.fish`)
- `rateLimitBackoffSec = 120` (was 30)
- `rateLimitBackoffMultiplier = 2` (new)
- `maxRetryCount = 5` (was 3)
- Backoff sequence: 120s → 240s → 480s → 960s
- `review-section.fish` previously had NO retry loop — added one

### 3. TOML key normalization (`bin/lib-config.fish`)
`readTomlKey` now handles case-insensitive matching and aliases:
- `questionId` also matches `Id`, `question_id`
- `needsDiagram` also matches `needs_diagram`
- `diagramSpec` also matches `diagram_spec`

### 4. Prompt strengthening (`roles/ham-drafter.md`, `roles/ham-editor.md`)
- Drafter: "first character must be `#`"
- Editor: flag preamble as `status = "fix"`, use exact key `questionId`
- NOTE: Prompt changes had limited effect — models still leak reasoning and use `Id` key

### 5. Pacing adjusted for local model
- `drafterDelaySec = 1` (was 5) — local model has no rate limits

### 6. SVG code-fence fix (`roles/ham-svg.md`)
aichat strips raw `<svg>` tags from model output. Fixed by asking models to wrap
SVG in markdown code fences — `generate-diagrams.fish` already strips fences.

### 7. Fix model separation (`config.toml` + `bin/apply-fixes.fish`)
Added `fixModel` config option. `apply-fixes.fish` now uses `fixModel` instead of
`drafterModel`, with reasoning strip and heading normalization added.

## Known Issues

### 3 questions break the local Gemma 12B (manually drafted)
These caused infinite `<think>` reasoning loops — model never produced output:
- **B-001-010-007:** 70cm secondary service / interference — all options are amateur bands, confusing
- **B-001-016-006:** 30m bandwidth < 6 kHz — model second-guesses which band
- **B-001-016-011:** Prohibited freq/mode combos — model flip-flops between sources

Manually drafted with verified ISED facts. May need review attention.

### Editor model produces malformed TOML
`mistral-large-latest` sometimes outputs `Id = "..."` instead of `questionId = "..."` and occasionally drops the key prefix entirely. Fix D (normalization) handles most cases but malformed files may still cause issues. Switching to `mistral-5-flash` may or may not fix this — needs testing.

### Hosted Google Gemma models unreliable
`google:gemma-4-26b-a4b-it` and `google:gemma-4-31b-it` frequently return `UNAVAILABLE` (high demand). Not suitable for production runs. Local Gemma 12B is the replacement.

### HRX Loom not available for RX 9070
AMD's experimental HRX Loom runtime (integrated in Lemonade 2026.49+) doesn't have settings for the RX 9070 (Navi 48) yet. Loom models also need to fit entirely in VRAM — 26B models won't fit on 16GB.

## Performance Notes

- Local Gemma 12B on Lemonade: **~36 tok/s** while actively using computer
- Runs alongside ESO (game): **55 FPS vs 90 FPS** — acceptable for crafting, noticeable in trials
- Full B-001 draft run (199 questions): **~30-45 minutes** when idle, slower under GPU load
- First inference after idle: **~60s** (VRAM loading)

## Next Steps

1. **B-002 through B-008 production runs** — same 5-stage pipeline per section
   - Slice: `./bin/slice-section.fish B-002` (etc.)
   - Draft: `./bin/draft-section.fish B-002` (local Gemma 12B, ~30-45 min/section)
   - Review: `./bin/review-section.fish B-002` (5 Flash, ~15-20 min/section)
   - Fix: `./bin/apply-fixes.fish B-002` (5 Nano)
   - Diagrams: `./bin/generate-diagrams.fish B-002` (5 Nano)
   - Assemble: `./bin/assemble-section.fish B-002`

2. **B-004/B-005 are better SVG test candidates** — circuit diagrams, electronics
   - B-001 had only 1 diagram (regulatory section)
   - B-004 (Circuit Components) and B-005 (Basic Electronics) will need many more
   - If Nano struggles with complex schematics, switch svgModel to 5 Flash

3. **Watch for these recurring issues:**
   - 12B model loops on tricky regulatory questions (manual draft needed)
   - Nano/Flash truncate TOML keys and SVG opening tags (handled by normalization)
   - Nano drops question ID from headings (handled by normalization)

4. **Optional: re-review patched drafts** — run review again on the 52 patched
   - Verifies fixes didn't introduce new errors
   - Can compare 5 Flash vs 5 Nano vs Large 4 as reviewer

## Key File Paths

- Config: `config.toml`
- Drafts: `work/drafts/B-001/*.md` (199 files, ready for review)
- Seeds: `data/seeds/B-001/*.txt` (199 files)
- Raw bank: `data/raw/amat_basic_quest_delim.txt`
- Roles: `roles/ham-drafter.md`, `roles/ham-editor.md`, `roles/ham-svg.md`
- aichat config: `~/.config/aichat/config.yaml`
- aichat roles: `~/.config/aichat/roles/` (symlinked to repo)

## Hardware

- GPU: Radeon RX 9070/9070 XT (Navi 48, RDNA 4, 16GB VRAM) + HawkPoint1 iGPU
- Lemonade: 2026.50.10
- Ollama: installed but NOT running (port 11434 closed)
