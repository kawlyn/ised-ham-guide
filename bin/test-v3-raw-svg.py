#!/usr/bin/env python3
"""V3: Mistral Large generates raw SVG directly with Tokyo Night style guide.

Uses direct API (not aichat) to avoid < character stripping.
Usage: python test-v3-raw-svg.py <sectionPrefix> [--limit N] [--output DIR]
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error

# Read API key from fish secrets file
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


def read_diagram_spec(review_path: str) -> str:
    """Read diagramSpec from a review TOML file."""
    try:
        with open(review_path) as f:
            for line in f:
                if line.startswith("diagramSpec"):
                    # Extract the quoted value
                    match = re.search(r'diagramSpec\s*=\s*"(.*)"', line)
                    if match:
                        return match.group(1)
    except FileNotFoundError:
        pass
    return ""


def collect_specs(section_prefix: str, limit: int, output_dir: str) -> list:
    """Collect diagram specs from review TOMLs, skipping already-generated ones."""
    reviews_dir = f"work/reviews/{section_prefix}"
    specs = []

    if not os.path.isdir(reviews_dir):
        print(f"ERROR: Reviews directory not found: {reviews_dir}")
        return []

    for filename in sorted(os.listdir(reviews_dir)):
        if not filename.endswith(".toml"):
            continue
        question_id = filename[:-5]  # strip .toml
        
        # Skip if already generated
        svg_path = os.path.join(output_dir, f"{question_id}.svg")
        if os.path.exists(svg_path):
            continue
        
        review_path = os.path.join(reviews_dir, filename)
        spec = read_diagram_spec(review_path)
        if not spec:
            continue
        
        specs.append((question_id, spec))
        if limit > 0 and len(specs) >= limit:
            break

    return specs


def call_mistral(spec: str) -> dict:
    """Send a diagram spec to Mistral Large and return the response."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": STYLE_GUIDE},
            {"role": "user", "content": f"Generate an SVG diagram for this specification:\n\n{spec}"},
        ],
        "max_tokens": 16000,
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
        with urllib.request.urlopen(req, timeout=180) as resp:
            elapsed = time.time() - start
            data = json.loads(resp.read().decode())
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return {
                "content": content,
                "elapsed": elapsed,
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            }
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        return {"error": f"HTTP {e.code}: {body}"}
    except Exception as e:
        return {"error": str(e)}


def extract_svg(content) -> str:
    """Extract SVG from model output, handling reasoning model content blocks."""
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        content = "\n".join(text_parts)
    
    if not isinstance(content, str):
        return ""
    
    match = re.search(r'<svg[^>]*>.*?</svg>', content, re.DOTALL)
    if match:
        return match.group(0)
    match = re.search(r'```(?:svg)?\s*(<svg.*?</svg>)\s*```', content, re.DOTALL)
    if match:
        return match.group(1)
    return ""


def render_png(svg_path: str, png_path: str) -> bool:
    """Render SVG to PNG using rsvg-convert."""
    try:
        subprocess.run(
            ["rsvg-convert", "-o", png_path, svg_path],
            check=True,
            capture_output=True,
            timeout=30,
        )
        return True
    except Exception as e:
        print(f"  PNG render failed: {e}")
        return False


def validate_xml(svg_path: str) -> bool:
    """Validate SVG is well-formed XML."""
    try:
        result = subprocess.run(
            ["xmllint", "--noout", svg_path],
            capture_output=True,
            timeout=10,
        )
        return result.returncode == 0
    except Exception:
        return False


def main():
    if not MISTRAL_API_KEY:
        print("ERROR: MISTRAL_API_KEY not found")
        sys.exit(1)

    # Parse args
    section_prefix = sys.argv[1] if len(sys.argv) > 1 else "B-003"
    limit = 0
    output_dir = f"work/diagrams/v3-{section_prefix}"

    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--limit" and i + 1 < len(sys.argv):
            limit = int(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == "--output" and i + 1 < len(sys.argv):
            output_dir = sys.argv[i + 1]
            i += 2
        else:
            i += 1

    os.makedirs(output_dir, exist_ok=True)

    specs = collect_specs(section_prefix, limit, output_dir)
    if not specs:
        print(f"No specs found for {section_prefix} (or all already generated)")
        sys.exit(0)

    print(f"=== V3 Batch: {MODEL} + Tokyo Night raw SVG ===")
    print(f"Section: {section_prefix}")
    print(f"Output: {output_dir}/")
    print(f"Specs to generate: {len(specs)}")
    print()

    results = []
    for idx, (question_id, spec) in enumerate(specs, 1):
        print(f"[{idx}/{len(specs)}] {question_id}")
        print(f"  Spec: {spec[:80]}...")

        result = call_mistral(spec)

        if "error" in result:
            print(f"  ERROR: {result['error']}")
            results.append({"id": question_id, "error": result["error"]})
            continue

        elapsed = result["elapsed"]
        prompt_tok = result["prompt_tokens"]
        completion_tok = result["completion_tokens"]
        print(f"  Time: {elapsed:.1f}s | Tokens: {prompt_tok}+{completion_tok}")

        svg = extract_svg(result["content"])
        if not svg:
            print(f"  FAIL: No SVG in output")
            raw_path = os.path.join(output_dir, f"{question_id}.raw.txt")
            with open(raw_path, "w") as f:
                f.write(json.dumps(result["content"], indent=2) if isinstance(result["content"], list) else result["content"])
            results.append({"id": question_id, "error": "no SVG"})
            continue

        svg_path = os.path.join(output_dir, f"{question_id}.svg")
        with open(svg_path, "w") as f:
            f.write(svg)
        svg_bytes = len(svg.encode())

        valid = validate_xml(svg_path)
        xml_status = "valid" if valid else "INVALID"
        print(f"  SVG: {svg_bytes}b, XML {xml_status}")

        png_path = os.path.join(output_dir, f"{question_id}.png")
        png_ok = render_png(svg_path, png_path)
        if png_ok:
            print(f"  PNG: OK")
        else:
            print(f"  PNG: FAILED")

        results.append({
            "id": question_id,
            "elapsed": elapsed,
            "prompt_tokens": prompt_tok,
            "completion_tokens": completion_tok,
            "svg_bytes": svg_bytes,
            "xml_valid": valid,
            "png_ok": png_ok,
        })
        print()

        time.sleep(2)

    # Summary
    print("=== Summary ===")
    total_time = sum(r.get("elapsed", 0) for r in results)
    total_tokens = sum(r.get("prompt_tokens", 0) + r.get("completion_tokens", 0) for r in results)
    success = sum(1 for r in results if r.get("xml_valid") and r.get("png_ok"))
    errors = sum(1 for r in results if "error" in r)
    print(f"Success: {success}/{len(specs)}")
    print(f"Errors: {errors}")
    print(f"Total time: {total_time:.1f}s ({total_time/max(len(specs),1):.1f}s avg)")
    print(f"Total tokens: {total_tokens}")

    results_path = os.path.join(output_dir, "results.json")
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results: {results_path}")


if __name__ == "__main__":
    main()
