#!/usr/bin/env python3
"""Retry a single failed V3 diagram by ID."""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request

def load_api_key():
    key = os.environ.get("MISTRAL_API_KEY", "")
    if key:
        return key
    with open(os.path.expanduser("~/.config/fish/conf.d/secrets.fish")) as f:
        for line in f:
            if "MISTRAL_API_KEY" in line:
                m = re.search(r'"([^"]+)"', line)
                if m:
                    return m.group(1)
    return ""

def main():
    section = sys.argv[1]  # e.g. B-006
    question_id = sys.argv[2]  # e.g. B-006-005-002
    max_tokens = int(sys.argv[3]) if len(sys.argv) > 3 else 32000

    key = load_api_key()
    if not key:
        print("ERROR: No API key")
        sys.exit(1)

    # Read spec
    spec = ""
    with open(f"work/reviews/{section}/{question_id}.toml") as f:
        for line in f:
            if line.startswith("diagramSpec"):
                m = re.search(r'diagramSpec\s*=\s*"(.*)"', line)
                if m:
                    spec = m.group(1)

    if not spec:
        print("ERROR: No spec found")
        sys.exit(1)

    # Load style guide from the V3 script
    with open("bin/test-v3-raw-svg.py") as f:
        src = f.read()
    m = re.search(r'STYLE_GUIDE = """(.*?)"""', src, re.DOTALL)
    style = m.group(1)

    payload = {
        "model": "mistral-large-latest",
        "messages": [
            {"role": "system", "content": style},
            {"role": "user", "content": f"Generate an SVG diagram for this specification:\n\n{spec}"},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.3,
    }

    req = urllib.request.Request(
        "https://api.mistral.ai/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )

    print(f"Retrying {question_id} (max_tokens={max_tokens})...")
    start = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        elapsed = time.time() - start
        data = json.loads(resp.read().decode())
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        print(f"Time: {elapsed:.1f}s | Tokens: {usage.get('prompt_tokens', 0)}+{usage.get('completion_tokens', 0)}")

    # Extract SVG
    if isinstance(content, list):
        text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    else:
        text = content

    m = re.search(r"<svg[^>]*>.*?</svg>", text, re.DOTALL)
    if not m:
        print("FAIL: No SVG in output")
        sys.exit(1)

    svg = m.group(0)
    out_dir = f"work/diagrams/v3-{section}"
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{question_id}.svg")
    with open(svg_path, "w") as f:
        f.write(svg)
    print(f"SVG: {len(svg.encode())} bytes")

    r = subprocess.run(["xmllint", "--noout", svg_path], capture_output=True)
    xml_ok = r.returncode == 0
    print(f"XML valid: {xml_ok}")

    png_path = os.path.join(out_dir, f"{question_id}.png")
    r = subprocess.run(["rsvg-convert", "-o", png_path, svg_path], capture_output=True)
    png_ok = r.returncode == 0
    print(f"PNG: {png_ok}")

    if xml_ok and png_ok:
        # Update progress
        with open("work/diagrams/v3-progress.json") as f:
            prog = json.load(f)
        if question_id in prog["failed"]:
            prog["failed"].remove(question_id)
        if question_id not in prog["completed"]:
            prog["completed"].append(question_id)
        with open("work/diagrams/v3-progress.json", "w") as f:
            json.dump(prog, f, indent=2)
        print("Progress updated — diagram recovered!")
    else:
        print("FAIL: validation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
