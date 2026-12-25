#!/usr/bin/env python3
"""Retry failed V3 diagrams. 503s get normal retry, token-limit failures get 32K budget."""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error

def load_api_key():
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

MISTRAL_API_KEY = load_api_key()
API_URL = "https://api.mistral.ai/v1/chat/completions"
MODEL = "mistral-large-latest"
PROGRESS_FILE = "work/diagrams/v3-progress.json"

STYLE_GUIDE = """You are a technical illustrator generating clean, self-contained inline SVG diagrams for a Canadian Amateur Radio study guide.

STRICT VISUAL CONTRACT — Tokyo Night theme:

COLOR PALETTE (use ONLY these colors):
- Background: #1a1b26 (canvas)
- Surface: #16161e (box fills)
- Foreground: #c0caf5 (primary text)
- Blue: #7aa2f7 (signal path, primary components)
- Cyan: #7dcfff (secondary signal, annotations)
- Green: #9ece6a (ground, correct/positive)
- Yellow: #e0af68 (warning, current flow)
- Orange: #ff9e64 (high power, caution)
- Red: #f7768e (error, harmonic, prohibited)
- Purple: #bb9af7 (special components, highlights)
- Gray: #565f89 (muted text, secondary labels)
- Border: #414868 (box borders, dividers)

TYPOGRAPHY:
- Font family: system-ui, -apple-system, sans-serif (sans-serif ONLY, never serif)
- Title: 16px bold, #c0caf5
- Box labels: 14px, #c0caf5
- Annotations: 12px, #565f89
- Minimum font size: 11px

GEOMETRY:
- Canvas: viewBox="0 0 600 320" (or 600 400 for complex diagrams)
- Box corner radius: rx="6"
- Box stroke width: 2px
- Arrow stroke width: 2px
- Minimum spacing between elements: 20px
- Minimum margin from canvas edge: 20px

RULES:
- Root element MUST have xmlns="http://www.w3.org/2000/svg" and viewBox
- Include <title> element
- Background rect: fill #1a1b26
- All boxes: fill #16161e, stroke #414868
- Signal flow: left to right
- Arrows: #7aa2f7 for signal, #e0af68 for power/current
- NO text overlapping other text or graphics
- NO serif fonts
- NO colors outside the palette
- All elements within canvas bounds

Output ONLY the raw <svg>...</svg> markup. No markdown fences. No explanation. No code block."""

# Failed diagrams with their retry config
RETRY_LIST = [
    ("B-003", "B-003-012-009", 16000, "HTTP 503 retry"),
    ("B-003", "B-003-014-005", 16000, "HTTP 503 retry"),
    ("B-006", "B-006-002-004", 32000, "token limit - higher budget"),
    ("B-006", "B-006-005-002", 32000, "token limit - higher budget"),
    ("B-008", "B-008-004-002", 32000, "token limit - higher budget"),
]


def read_diagram_spec(section: str, question_id: str) -> str:
    """Read diagramSpec from review TOML."""
    path = f"work/reviews/{section}/{question_id}.toml"
    try:
        with open(path) as f:
            for line in f:
                if line.startswith("diagramSpec"):
                    match = re.search(r'diagramSpec\s*=\s*"(.*)"', line)
                    if match:
                        return match.group(1)
    except FileNotFoundError:
        pass
    return ""


def call_mistral(spec: str, max_tokens: int) -> dict:
    """Send a diagram spec to Mistral Large."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": STYLE_GUIDE},
            {"role": "user", "content": f"Generate an SVG diagram for this specification:\n\n{spec}"},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.3,
    }

    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {MISTRAL_API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            elapsed = time.time() - start
            data = json.loads(resp.read().decode())
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return {
                "content": content,
                "elapsed": elapsed,
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
            }
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.read().decode()[:200]}"}
    except Exception as e:
        return {"error": str(e)}


def extract_svg(content) -> str:
    """Extract SVG from model output."""
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        content = "\n".join(text_parts)

    if not isinstance(content, str):
        return ""

    match = re.search(r'<svg[^>]*>.*?</svg>', content, re.DOTALL)
    if match:
        return match.group(0)
    return ""


def main():
    if not MISTRAL_API_KEY:
        print("ERROR: MISTRAL_API_KEY not found")
        sys.exit(1)

    # Load progress
    with open(PROGRESS_FILE) as f:
        progress = json.load(f)

    print("=== V3 Failure Retry ===")
    print(f"Retrying {len(RETRY_LIST)} failed diagrams")
    print()

    for section, question_id, max_tokens, reason in RETRY_LIST:
        print(f"--- {question_id} ({reason}, max_tokens={max_tokens}) ---")

        spec = read_diagram_spec(section, question_id)
        if not spec:
            print(f"  ERROR: No spec found")
            continue

        result = call_mistral(spec, max_tokens)
        if "error" in result:
            print(f"  ERROR: {result['error']}")
            continue

        print(f"  Time: {result['elapsed']:.1f}s | Tokens: {result['prompt_tokens']}+{result['completion_tokens']}")

        svg = extract_svg(result["content"])
        if not svg:
            print(f"  FAIL: No SVG in output")
            continue

        output_dir = f"work/diagrams/v3-{section}"
        os.makedirs(output_dir, exist_ok=True)

        svg_path = os.path.join(output_dir, f"{question_id}.svg")
        with open(svg_path, "w") as f:
            f.write(svg)

        # Validate
        xml_result = subprocess.run(["xmllint", "--noout", svg_path], capture_output=True)
        xml_valid = xml_result.returncode == 0

        png_path = os.path.join(output_dir, f"{question_id}.png")
        png_result = subprocess.run(["rsvg-convert", "-o", png_path, svg_path], capture_output=True)
        png_ok = png_result.returncode == 0

        if xml_valid and png_ok:
            print(f"  OK: {len(svg.encode())}b, XML valid, PNG rendered")
            # Move from failed to completed
            if question_id in progress["failed"]:
                progress["failed"].remove(question_id)
            if question_id not in progress["completed"]:
                progress["completed"].append(question_id)
            progress["total_tokens"] = progress.get("total_tokens", 0) + result["prompt_tokens"] + result["completion_tokens"]
            progress["total_time"] = progress.get("total_time", 0.0) + result["elapsed"]
        else:
            print(f"  FAIL: XML valid={xml_valid}, PNG ok={png_ok}")

        print()
        time.sleep(2)

    # Save progress
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2)

    print("=== Retry Complete ===")
    print(f"Completed: {len(progress['completed'])}")
    print(f"Failed: {len(progress['failed'])}")
    if progress["failed"]:
        print(f"Still failing: {progress['failed']}")


if __name__ == "__main__":
    main()
