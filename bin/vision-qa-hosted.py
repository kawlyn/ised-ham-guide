#!/usr/bin/env python3
"""Vision QA via Mistral Large API: code + rendered output + style guide.

Sends DOT/source code AND rendered PNG to Mistral Large (hosted, vision-capable).
Batches 2-3 diagrams per call. Aggregates feedback to find common issues.

Usage:
  .venv/bin/python3 bin/vision-qa-hosted.py work/diagrams/v2 --batch-size 3 --limit 6
"""

import os
import sys
import base64
import json
import urllib.request
import urllib.error
import re

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _load_api_key():
    key = os.environ.get("MISTRAL_API_KEY", "")
    if key:
        return key
    secrets_path = os.path.expanduser("~/.config/fish/conf.d/secrets.fish")
    try:
        with open(secrets_path) as f:
            for line in f:
                if "MISTRAL_API_KEY" in line:
                    match = re.search(r'"([^"]+)"', line)
                    if match:
                        return match.group(1)
    except FileNotFoundError:
        pass
    return ""

MISTRAL_API_KEY = _load_api_key()
MISTRAL_URL = "https://api.mistral.ai/v1/chat/completions"
VISION_MODEL = "mistral-medium-latest"

STYLE_GUIDE = """Review this ham radio diagram against these rules:

PALETTE (Tokyo Night) — ALL these colors are ALLOWED:
- bg #1a1b26, box fill #16161e, border #414868
- text #c0caf5, signal #7aa2f7, cyan #7dcfff
- power #e0af68, ground #9ece6a, warn #ff9e64
- error #f7768e, highlight #bb9af7, muted #565f89

CHECK:
1. Text readable, no overlaps
2. Nothing clipped at canvas edges
3. No black-on-dark text (text #c0caf5 on box #16161e is correct)
4. Sans-serif fonts only
5. Arrows don't cross boxes/text
6. Colors from palette above (purple #bb9af7 and cyan #7dcfff are ALLOWED)
7. Muted #565f89 should be used sparingly (low contrast on dark bg)
8. Aspect ratio fits a page (not extremely wide/tall)
9. No external image references (all graphics must be inline)
10. Edge labels max 4 words

For each diagram respond:
VERDICT: PASS or FAIL
ISSUES: [list specific problems]
RULE: [generalizable rule if common pattern]"""


def encode_image(path):
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"data:image/png;base64,{data}"


def read_source_code(diagram_dir, qid):
    """Read the DOT or Python source code for a diagram."""
    for ext in [".dot", ".py"]:
        path = os.path.join(diagram_dir, qid + ext)
        if os.path.exists(path):
            with open(path, "r") as f:
                return f.read(), ext
    return "", ""


def call_mistral_vision(messages, max_tokens=2048):
    """Call Mistral API with vision input. Handles reasoning model response format."""
    payload = {
        "model": VISION_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        MISTRAL_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {MISTRAL_API_KEY}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            d = json.loads(resp.read())
            content = d["choices"][0]["message"]["content"]
            # Handle reasoning model format: content may be a list of blocks
            if isinstance(content, list):
                text_parts = []
                for block in content:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                    elif isinstance(block, str):
                        text_parts.append(block)
                return "\n".join(text_parts)
            return content
    except urllib.error.HTTPError as e:
        return f"API ERROR {e.code}: {e.read().decode()[:300]}"
    except Exception as e:
        return f"ERROR: {e}"


def review_batch(diagram_dir, qids):
    """Review a batch of diagrams: code + PNG + style guide."""
    content = [{"type": "text", "text": STYLE_GUIDE}]

    for qid in qids:
        png_path = os.path.join(diagram_dir, qid + ".png")
        if not os.path.exists(png_path):
            continue

        source_code, ext = read_source_code(diagram_dir, qid)

        content.append({"type": "text", "text": f"\n\n=== Diagram: {qid} ==="})
        if source_code:
            # Truncate very long source code
            code_preview = source_code[:3000] if len(source_code) > 3000 else source_code
            content.append({"type": "text", "text": f"Source code ({ext}):\n{code_preview}"})
        content.append({
            "type": "image_url",
            "image_url": {"url": encode_image(png_path)},
        })

    messages = [{"role": "user", "content": content}]
    return call_mistral_vision(messages)


def extract_rules(results):
    """Extract generalizable rules from feedback."""
    rules = set()
    for result in results:
        for line in result.split("\n"):
            if line.strip().startswith("RULE:"):
                rule = line.replace("RULE:", "").strip()
                if rule:
                    rules.add(rule)
    return rules


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", help="Directory with PNGs and source code")
    parser.add_argument("--batch-size", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    if not MISTRAL_API_KEY:
        print("ERROR: MISTRAL_API_KEY not set")
        sys.exit(1)

    # Find all PNGs
    pngs = sorted(
        f.replace(".png", "")
        for f in os.listdir(args.directory)
        if f.endswith(".png")
    )
    if args.limit > 0:
        pngs = pngs[:args.limit]

    print(f"=== Hosted Vision QA (Mistral Large) ===")
    print(f"Model: {VISION_MODEL}")
    print(f"Diagrams: {len(pngs)}")
    print(f"Batch size: {args.batch_size}")
    print()

    all_results = []
    for i in range(0, len(pngs), args.batch_size):
        batch = pngs[i:i + args.batch_size]
        batch_num = i // args.batch_size + 1
        total = (len(pngs) + args.batch_size - 1) // args.batch_size
        print(f"Batch {batch_num}/{total}: {', '.join(batch)}")
        result = review_batch(args.directory, batch)
        all_results.append(result)
        # Print first 500 chars of each result
        print(f"  {result[:500]}")
        print()

    # Extract rules
    rules = extract_rules(all_results)

    # Write output
    output = args.output or os.path.join(args.directory, "vision-qa-hosted.md")
    with open(output, "w") as f:
        f.write("# Hosted Vision QA Results (Mistral Large)\n\n")
        f.write(f"Diagrams reviewed: {len(pngs)}\n\n")
        f.write("## Extracted Rules\n\n")
        for rule in sorted(rules):
            f.write(f"- {rule}\n")
        f.write("\n## Detailed Feedback\n\n")
        f.write("\n\n---\n\n".join(all_results))

    print(f"=== Complete ===")
    print(f"Rules extracted: {len(rules)}")
    for r in sorted(rules):
        print(f"  - {r}")
    print(f"\nFull results: {output}")


if __name__ == "__main__":
    main()
