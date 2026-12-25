#!/usr/bin/env python3
"""V3 batch runner: processes diagrams in batches of 25 across all sections.

Tracks progress in work/diagrams/v3-progress.json.
Usage: python v3-batch-runner.py [--batch-size N] [--dry-run]
"""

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
MAX_TOKENS = 16000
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

SECTIONS = ["B-001", "B-002", "B-003", "B-004", "B-005", "B-006", "B-007", "B-008"]


def load_progress():
    """Load progress state from disk."""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {"completed": [], "failed": [], "total_tokens": 0, "total_time": 0.0}


def save_progress(progress):
    """Save progress state to disk."""
    os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2)


def read_diagram_spec(review_path: str) -> str:
    """Read diagramSpec from a review TOML file."""
    try:
        with open(review_path) as f:
            for line in f:
                if line.startswith("diagramSpec"):
                    match = re.search(r'diagramSpec\s*=\s*"(.*)"', line)
                    if match:
                        return match.group(1)
    except FileNotFoundError:
        pass
    return ""


def get_next_batch(batch_size: int, progress: dict) -> list:
    """Get the next batch of specs to process, skipping completed/failed."""
    done_ids = set(progress["completed"]) | set(progress["failed"])
    batch = []

    for section in SECTIONS:
        reviews_dir = f"work/reviews/{section}"
        output_dir = f"work/diagrams/v3-{section}"
        if not os.path.isdir(reviews_dir):
            continue

        for filename in sorted(os.listdir(reviews_dir)):
            if not filename.endswith(".toml"):
                continue
            question_id = filename[:-5]
            if question_id in done_ids:
                continue

            review_path = os.path.join(reviews_dir, filename)
            spec = read_diagram_spec(review_path)
            if not spec:
                continue

            batch.append((section, question_id, spec))
            if len(batch) >= batch_size:
                return batch

    return batch


def call_mistral(spec: str) -> dict:
    """Send a diagram spec to Mistral Large."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": STYLE_GUIDE},
            {"role": "user", "content": f"Generate an SVG diagram for this specification:\n\n{spec}"},
        ],
        "max_tokens": MAX_TOKENS,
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


def process_one(section: str, question_id: str, spec: str) -> dict:
    """Process a single diagram. Returns result dict."""
    output_dir = f"work/diagrams/v3-{section}"
    os.makedirs(output_dir, exist_ok=True)

    result = call_mistral(spec)
    if "error" in result:
        return {"id": question_id, "section": section, "error": result["error"], "status": "failed"}

    svg = extract_svg(result["content"])
    if not svg:
        return {
            "id": question_id,
            "section": section,
            "error": "no SVG in output (token limit?)",
            "status": "failed",
            "completion_tokens": result.get("completion_tokens", 0),
        }

    svg_path = os.path.join(output_dir, f"{question_id}.svg")
    with open(svg_path, "w") as f:
        f.write(svg)

    # Validate XML
    xml_result = subprocess.run(["xmllint", "--noout", svg_path], capture_output=True)
    xml_valid = xml_result.returncode == 0

    # Render PNG
    png_path = os.path.join(output_dir, f"{question_id}.png")
    png_result = subprocess.run(["rsvg-convert", "-o", png_path, svg_path], capture_output=True)
    png_ok = png_result.returncode == 0

    status = "completed" if (xml_valid and png_ok) else "failed"
    return {
        "id": question_id,
        "section": section,
        "status": status,
        "elapsed": result["elapsed"],
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "svg_bytes": len(svg.encode()),
        "xml_valid": xml_valid,
        "png_ok": png_ok,
    }


def print_summary(progress: dict):
    """Print a progress summary."""
    total_specs = 0
    for section in SECTIONS:
        reviews_dir = f"work/reviews/{section}"
        if os.path.isdir(reviews_dir):
            count = sum(1 for f in os.listdir(reviews_dir) if f.endswith(".toml"))
            # Count only those with diagramSpec
            spec_count = 0
            for f in os.listdir(reviews_dir):
                if f.endswith(".toml"):
                    if read_diagram_spec(os.path.join(reviews_dir, f)):
                        spec_count += 1
            total_specs += spec_count

    completed = len(progress["completed"])
    failed = len(progress["failed"])
    remaining = total_specs - completed - failed
    pct = (completed / total_specs * 100) if total_specs > 0 else 0

    print()
    print("=" * 50)
    print("V3 PROGRESS SUMMARY")
    print("=" * 50)
    print(f"Total specs:    {total_specs}")
    print(f"Completed:      {completed} ({pct:.1f}%)")
    print(f"Failed:         {failed}")
    print(f"Remaining:      {remaining}")
    print(f"Total tokens:   {progress.get('total_tokens', 0):,}")
    print(f"Total time:     {progress.get('total_time', 0):.0f}s")
    print()

    # Per-section breakdown
    print("Per-section:")
    for section in SECTIONS:
        section_done = sum(1 for cid in progress["completed"] if cid.startswith(section))
        section_failed = sum(1 for fid in progress["failed"] if fid.startswith(section))
        reviews_dir = f"work/reviews/{section}"
        section_total = 0
        if os.path.isdir(reviews_dir):
            for f in os.listdir(reviews_dir):
                if f.endswith(".toml"):
                    if read_diagram_spec(os.path.join(reviews_dir, f)):
                        section_total += 1
        if section_total > 0:
            print(f"  {section}: {section_done}/{section_total} done, {section_failed} failed")
    print("=" * 50)


def main():
    batch_size = 25
    dry_run = False

    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--batch-size" and i + 1 < len(sys.argv):
            batch_size = int(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == "--dry-run":
            dry_run = True
            i += 1
        elif sys.argv[i] == "--summary":
            progress = load_progress()
            print_summary(progress)
            return
        else:
            i += 1

    if not MISTRAL_API_KEY:
        print("ERROR: MISTRAL_API_KEY not found")
        sys.exit(1)

    progress = load_progress()
    batch = get_next_batch(batch_size, progress)

    if not batch:
        print("All diagrams processed!")
        print_summary(progress)
        return

    print(f"=== V3 Batch Runner ===")
    print(f"Batch size: {len(batch)}")
    print(f"Already completed: {len(progress['completed'])}")
    print(f"Already failed: {len(progress['failed'])}")
    print()

    if dry_run:
        print("DRY RUN — would process:")
        for section, qid, spec in batch:
            print(f"  {section}/{qid}: {spec[:60]}...")
        return

    for idx, (section, question_id, spec) in enumerate(batch, 1):
        print(f"[{idx}/{len(batch)}] {section}/{question_id}")
        result = process_one(section, question_id, spec)

        if result["status"] == "completed":
            progress["completed"].append(question_id)
            progress["total_tokens"] = progress.get("total_tokens", 0) + result.get("prompt_tokens", 0) + result.get("completion_tokens", 0)
            progress["total_time"] = progress.get("total_time", 0.0) + result.get("elapsed", 0)
            print(f"  OK: {result['svg_bytes']}b, {result['elapsed']:.1f}s, {result['completion_tokens']} tok")
        else:
            progress["failed"].append(question_id)
            print(f"  FAIL: {result.get('error', 'unknown')}")

        save_progress(progress)
        time.sleep(2)

    print()
    print_summary(progress)


if __name__ == "__main__":
    main()
