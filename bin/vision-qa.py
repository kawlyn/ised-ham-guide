#!/usr/bin/env python3
"""Vision QA pass: Gemma 4 12B reviews rendered diagrams against the style guide.

Sends PNG images + style guide to the local Lemonade vision model.
Batches images to stay within context limits.

Usage:
  .venv/bin/python3 bin/vision-qa.py work/diagrams/v2 --batch-size 4
"""

import os
import sys
import base64
import json
import urllib.request
import urllib.error

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEMONADE_URL = "http://localhost:13305/v1/chat/completions"
VISION_MODEL = "Gemma-4-12B-it-GGUF"

STYLE_GUIDE = """You are a diagram quality reviewer for a Canadian amateur radio study guide.
Review the provided diagram image(s) against this style guide:

TOKYO NIGHT PALETTE:
- Background: #1a1b26 (dark navy)
- Box fill: #16161e
- Primary text: #c0caf5 (light blue-white)
- Signal/primary: #7aa2f7 (blue)
- Power/current: #e0af68 (yellow)
- Ground: #9ece6a (green)
- Warning: #ff9e64 (orange)
- Error: #f7768e (red)
- Muted text: #565f89 (gray)

LEGIBILITY CHECKLIST:
1. All text is readable (minimum 11px equivalent)
2. No text overlaps other text or graphics
3. All elements are within canvas bounds (no clipping/overflow)
4. Text color contrasts with background (no black-on-dark)
5. Font is sans-serif (no serif fonts)
6. Arrows don't cross through boxes or text
7. Labels are adjacent to their components
8. Colors are consistent with the Tokyo Night palette

For EACH diagram, respond with:
- PASS if all checks pass
- FAIL with specific issues listed (e.g., "text overlap at top", "serif font detected", "element clipped at right edge")

Be specific about what's wrong and where."""


def encode_image(path):
    """Encode image file as base64 data URI."""
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    ext = path.rsplit(".", 1)[-1].lower()
    mime = "image/png" if ext == "png" else "image/jpeg"
    return f"data:{mime};base64,{data}"


def call_vision_api(messages, max_tokens=1024, timeout=300):
    """Call Lemonade vision API."""
    payload = {
        "model": VISION_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        LEMONADE_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            d = json.loads(resp.read())
            return d["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        return f"API ERROR {e.code}: {e.read().decode()[:300]}"
    except Exception as e:
        return f"ERROR: {e}"


def review_batch(image_paths, batch_num):
    """Review a batch of images."""
    content = [{"type": "text", "text": STYLE_GUIDE + f"\n\nReview these {len(image_paths)} diagram(s). Identify each by filename."}]
    for path in image_paths:
        fname = os.path.basename(path)
        content.append({"type": "text", "text": f"\n--- Diagram: {fname} ---"})
        content.append({
            "type": "image_url",
            "image_url": {"url": encode_image(path)},
        })

    messages = [{"role": "user", "content": content}]
    return call_vision_api(messages, max_tokens=2048)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", default="", help="Directory containing PNG images")
    parser.add_argument("--batch-size", type=int, default=1, help="Images per vision call")
    parser.add_argument("--output", default=None, help="Output file for results")
    parser.add_argument("--single", default=None, help="Test single image file")
    args = parser.parse_args()

    # Single image test mode
    if args.single:
        print(f"=== Single Image Vision Test ===")
        print(f"Image: {args.single}")
        content = [
            {"type": "text", "text": STYLE_GUIDE + "\n\nReview this diagram. Respond with PASS or FAIL with specific issues."},
            {"type": "image_url", "image_url": {"url": encode_image(args.single)}},
        ]
        messages = [{"role": "user", "content": content}]
        print("Calling vision API (300s timeout)...")
        result = call_vision_api(messages, max_tokens=1024, timeout=300)
        print(f"Result:\n{result}")
        return

    # Find all PNGs
    pngs = sorted(
        os.path.join(args.directory, f)
        for f in os.listdir(args.directory)
        if f.endswith(".png")
    )
    if not pngs:
        print(f"No PNGs found in {args.directory}")
        sys.exit(1)

    print(f"=== Vision QA Pass ===")
    print(f"Model: {VISION_MODEL}")
    print(f"Images: {len(pngs)}")
    print(f"Batch size: {args.batch_size}")
    print()

    all_results = []
    for i in range(0, len(pngs), args.batch_size):
        batch = pngs[i:i + args.batch_size]
        batch_num = i // args.batch_size + 1
        total_batches = (len(pngs) + args.batch_size - 1) // args.batch_size
        print(f"Batch {batch_num}/{total_batches}: {len(batch)} images...")
        for p in batch:
            print(f"  - {os.path.basename(p)}")

        result = review_batch(batch, batch_num)
        all_results.append(f"## Batch {batch_num}\n{result}")
        print(f"  Result: {result[:200]}...")
        print()

    # Write results
    output = args.output or os.path.join(args.directory, "vision-qa-results.md")
    with open(output, "w") as f:
        f.write("# Vision QA Results\n\n")
        f.write(f"Model: {VISION_MODEL}\n")
        f.write(f"Images reviewed: {len(pngs)}\n\n")
        f.write("\n\n".join(all_results))
    print(f"Results written to: {output}")


if __name__ == "__main__":
    main()
