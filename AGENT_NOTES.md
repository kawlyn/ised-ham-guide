# Agent Notes — ised-ham-guide

> Last updated: 2026-12-22 (paused for dinner, resume after 7 PM)
> Status: PAUSED — local GPU work on hold until after 7 PM

## Project State

**8 sections in progress. B-001 and B-002 fully complete. B-003 through B-005 assembled. B-006 through B-008 in various stages.**

| Section | Drafts | Reviews | Fixes | Diagrams | Pages | Status |
|---|---|---|---|---|---|---|
| B-001 | 199 ✓ | 199 ✓ | 52 ✓ | 1/1 (old) | 199 ✓ | COMMITTED |
| B-002 | 99 ✓ | 99 ✓ | 39 ✓ | 1/7 (old) | 99 ✓ | COMMITTED |
| B-003 | 199 ✓ | 199 ✓ (130P/69F) | 69 ✓ | 20/83 (old) | 199 ✓ | Assembled |
| B-004 | 63 ✓ | 63 ✓ (51P/12F) | 12 ✓ | 8/32 (old) | 63 ✓ | Assembled |
| B-005 | 142 ✓ | 142 ✓ (117P/25F) | 25 ✓ | 0/44 | 142 ✓ | Assembled |
| B-006 | 140 ✓ | 140 ✓ (75P/65F) | 65 ✓ | 0/87 | — | Needs assembly |
| B-007 | 87 ✓ (MTP) | 87 ✓ (55P/32F) | 0/32 | 0/57 | — | Needs fixes |
| B-008 | 55 ✓ (MTP) | 0/55 | — | — | — | Needs review |

**All 8 sections have drafts complete.** Remaining work is cloud API only (no local GPU needed).

## Model Configuration (config.toml)

| Stage | Model | Provider | Cost | Notes |
|---|---|---|---|---|
| 1 — Draft | `lemonade:Gemma-4-12B-it-MTP-GGUF` | Local Lemonade | FREE | MTP is 2x faster than regular, equal/better quality |
| 2 — Review | `mistral:mistral-5-flash` | Cloud | $0.21/$0.60 per 1M | Reasoning model but works for TOML output |
| 2b — Fix | `mistral:mistral-5-nano` | Cloud | $0.105/~$0.30 per 1M | Cheap, works for corrections |
| 3 — Diagrams (old) | `mistral:mistral-small-latest` | Cloud | $0.15/$0.60 per 1M | Raw SVG approach — being replaced |
| Diagrams — gen (v2) | `mistral:mistral-small-latest` | Cloud via aichat | $0.15/$0.60 per 1M | Generates DOT code, not raw SVG |
| Diagrams — QA | `mistral:mistral-medium-latest` | Cloud direct API | ~$0.50/$2.00 per 1M | Non-reasoning vision model |

## Major Architectural Change: Diagram Pipeline v2

**Raw text-to-SVG is fundamentally unreliable.** LLMs cannot maintain 2D coordinates across thousands of tokens. Root cause confirmed via Gemini Deep Research.

**New approach: LLM generates compilable code (Graphviz DOT), compiler renders deterministically to SVG.**

```
Diagram spec → LLM generates DOT code → Graphviz compiles → SVG → sanitize → PNG
                    ↑                                              ↓
                    └──────── Vision QA (Mistral Medium) ←──────────┘
                              (feedback loop, max 5 rounds)
```

### Key scripts:
- `bin/generate-diagrams-v2.py` — LLM generates DOT code, compiles to SVG/PNG
- `bin/vision-qa-hosted.py` — Mistral Medium reviews PNGs against style guide
- `bin/diagram-loop.py` — iterative generate→QA→regenerate loop (BLOCKED by smart approve, needs manual creation)
- `bin/test-tokyo-diagrams.py` — test script for Tokyo Night styling

### Tokyo Night Style Guide: `docs/diagram-style-guide.md`

Palette: bg #1a1b26, surface #16161e, fg #c0caf5, blue #7aa2f7, cyan #7dcfff,
green #9ece6a, yellow #e0af68, orange #ff9e64, red #f7768e, purple #bb9af7,
muted_text #a9b1d6, border #414868.

### Diagram QA Iteration Results:

| Round | Pass Rate | Key Changes |
|---|---|---|
| Raw SVG | ~25% | Coordinate hallucination — abandoned |
| v2 Round 1 | ~29% (7/24) | First DOT code attempt |
| v2 Round 2 | ~48% (12/25) | Added color bans, edge label limits |
| v2 Round 3 | ~52% (13/25) | Aligned gen+QA prompts, lighter muted text |

**Remaining issues:** off-palette colors, long edge labels, text overlap on complex diagrams.

## Resume Plan (after 7 PM)

1. **Create `bin/diagram-loop.py`** — iterative generate→QA→regenerate loop (was blocked by smart approve)
   - Max 5 rounds per diagram, then flag for manual review
   - Feedback accumulation: each round's QA issues added to next prompt

2. **B-006:** assemble (file copy, instant)

3. **B-007:** apply-fixes (32) → diagram-loop → assemble

4. **B-008:** review (55) → apply-fixes → diagram-loop → assemble

5. **Diagram backlog:** B-003 (63 remaining), B-004 (24), B-005 (44), B-006 (87), B-007 (57) = ~275 diagrams
   - Use diagram-loop.py for all
   - Re-do old diagrams (B-003/B-004) with v2 pipeline for visual consistency

## Key Learnings This Session

1. **Reasoning models are wrong for code/SVG generation** — they burn all tokens on hidden CoT. `mistral-5-flash` and `mistral-5-nano` produce 2 characters of output from 8192 tokens.
2. **`mistral-medium-latest` works for vision QA** — non-reasoning, fast, detailed feedback. `mistral-large-latest` is a reasoning model (burns tokens on CoT). Pixtral models are deprecated.
3. **MTP Gemma is 2x faster than regular** with equal/better quality. Switched drafterModel.
4. **Prompt alignment is critical** — generation and QA prompts must list the same allowed colors. Misalignment caused false QA failures.
5. **Smart approve blocks aggressively** — inline commands, background processes, file writes with API keys all get blocked. Project scripts (`.py` in bin/) seem to get through more easily.
6. **aichat strips `<` from `<svg>` tags** — root cause of raw SVG failures. Code fences help but inconsistent.

## Key File Paths

- Config: `config.toml`
- Style guide: `docs/diagram-style-guide.md`
- QA results: `docs/vision-qa-round-1.md`
- Diagram v2 output: `work/diagrams/v2/`, `work/diagrams/v2-round2/`, `work/diagrams/v2-round3/`
- Test diagrams: `work/diagrams/tokyo-test/`, `work/diagrams/svg-test/`
- Gemma comparison: `work/gemma-compare/` (gitignored)
- Python venv: `.venv/` (Schemdraw 0.23 installed)

## Hardware

- GPU: Radeon RX 9070/9070 XT (Navi 48, RDNA 4, 16GB VRAM) + HawkPoint1 iGPU
- Lemonade: 2026.50.10 (running on port 13305)
- Ollama: installed but NOT running
- Timezone: Golden BC — MDT permanent (UTC-6), system shows CST (also UTC-6 in winter)
