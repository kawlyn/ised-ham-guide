#!/usr/bin/env python3
"""Diagram generator: LLM translates diagram specs into compilable code.

Pipeline:
  1. Read diagramSpec from review TOML files
  2. Send to LLM with Tokyo Night style guide + code generation prompt
  3. LLM outputs Graphviz DOT or Schemdraw Python code
  4. Compile to SVG, sanitize, render to PNG

Usage:
  .venv/bin/python3 bin/generate-diagrams-v2.py B-003 --limit 5
  .venv/bin/python3 bin/generate-diagrams-v2.py B-003 --limit 25 --model mistral:mistral-small-latest
"""

import os
import re
import subprocess
import sys
import json

# Tokyo Night palette
TN = {
    "bg": "#1a1b26", "surface": "#16161e", "fg": "#c0caf5",
    "blue": "#7aa2f7", "cyan": "#7dcfff", "green": "#9ece6a",
    "yellow": "#e0af68", "orange": "#ff9e64", "red": "#f7768e",
    "purple": "#bb9af7", "gray": "#565f89", "border": "#414868",
    "muted_text": "#a9b1d6",  # lighter gray for readable secondary text
}

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "work", "diagrams", "v2")

STYLE_PROMPT = f"""You are a technical diagram code generator for a Canadian amateur radio study guide.
Generate compilable diagram code from a text specification.

STYLE GUIDE (Tokyo Night palette — MUST follow exactly):

ALLOWED COLORS (use ONLY these):
- Background: {TN['bg']} (canvas only)
- Box fill: {TN['surface']} (ALL boxes use this)
- Box border: {TN['border']}
- Primary text: {TN['fg']} (ALL text uses this on dark fills)
- Signal/primary: {TN['blue']} (wires, arrows, signal path)
- Power/current: {TN['yellow']} (power flow, DC supply)
- Ground: {TN['green']} (ground symbols only)
- Warning/attention: {TN['orange']} (caution, high power)
- Error/harmonic: {TN['red']} (harmonics, prohibited, errors)
- Highlight: {TN['purple']} (ONE special component max, use sparingly)
- Muted/secondary: {TN['muted_text']} (annotations, secondary labels — NOT #565f89 which is too dark)

CRITICAL RULES (violations cause rejection):
1. NEVER use {TN['fg']} as a box FILL color — it is for TEXT only. Boxes use {TN['surface']}.
2. NEVER use #bb9af7 or any purple except {TN['purple']} — and only for ONE highlighted component.
3. NEVER use emojis (no ⚡, no ⚠, no symbols outside ASCII).
4. Edge labels: MAX 4 words. Long explanations go in node labels, not edge labels.
5. Text color on dark boxes: always {TN['fg']}. Never match text color to fill color.
6. Maximum 6 nodes per rank (prevents extremely wide diagrams).
7. Font: sans-serif ONLY. Sizes: 14px labels, 12px annotations.
8. All text elements MUST have explicit fill color.
9. Arrows must not cross through boxes or text.
10. Keep total width under 800px equivalent (wrap to multiple ranks if needed).
11. ALL graphics must be inline — NO external image references (no image= links).
12. Edge color: always set explicitly (default to {TN['blue']} for signal flow).

RULES:
- Output ONLY the code. No explanations, no markdown fences around the code itself.
- For block diagrams / signal flow: output Graphviz DOT code.
- For circuit schematics: output Schemdraw Python code.
- Use left-to-right signal flow for block diagrams.
- Keep diagrams simple: 4-8 components maximum.
"""


def read_toml_key(filepath, key):
    """Read a top-level key from a TOML file."""
    try:
        with open(filepath, "r") as f:
            for line in f:
                line = line.strip()
                if line.startswith(key) and "=" in line:
                    value = line.split("=", 1)[1].strip()
                    value = value.strip('"').strip("'")
                    return value
    except FileNotFoundError:
        pass
    return ""


def call_llm(prompt, model="mistral:mistral-small-latest"):
    """Call LLM via aichat CLI."""
    result = subprocess.run(
        ["aichat", "-m", model],
        input=prompt,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return result.stdout.strip()


def extract_code(response, code_type="dot"):
    """Extract code from LLM response, stripping markdown fences."""
    # Remove markdown code fences
    response = re.sub(r"^```[a-z]*\n?", "", response, flags=re.MULTILINE)
    response = re.sub(r"\n?```$", "", response, flags=re.MULTILINE)
    response = re.sub(r"\n```\n?", "\n", response)

    if code_type == "dot":
        # Find digraph block
        match = re.search(r"digraph[^{]*\{.*\}", response, re.DOTALL)
        if match:
            return match.group(0)
    elif code_type == "python":
        # Find Python code (look for import schemdraw or d = schemdraw)
        match = re.search(r"(import schemdraw.*?)(?:\Z|```)", response, re.DOTALL)
        if match:
            return match.group(1)

    return response.strip()


def sanitize_svg(svg_path):
    """Enforce style guide: no serif fonts, no missing text fills."""
    with open(svg_path, "r") as f:
        content = f.read()

    # Strip serif fonts
    content = re.sub(r'font-family="[^"]*[Ss]erif[^"]*"', 'font-family="sans-serif"', content)
    content = re.sub(r"font-family='[^']*[Ss]erif[^']*'", "font-family='sans-serif'", content)
    content = re.sub(r'font-family="[^"]*Times[^"]*"', 'font-family="sans-serif"', content)
    content = re.sub(r'font-family="[^"]*Georgia[^"]*"', 'font-family="sans-serif"', content)

    # Add fill to text elements missing it
    def add_fill(match):
        tag = match.group(0)
        if "fill=" not in tag:
            return tag.replace("<text ", f'<text fill="{TN["fg"]}" ', 1)
        return tag
    content = re.sub(r"<text[^>]*>", add_fill, content)

    with open(svg_path, "w") as f:
        f.write(content)


def compile_dot(dot_code, output_svg):
    """Compile Graphviz DOT to SVG."""
    dot_file = output_svg.replace(".svg", ".dot")
    with open(dot_file, "w") as f:
        f.write(dot_code)
    result = subprocess.run(["dot", "-Tsvg", dot_file, "-o", output_svg],
                            capture_output=True, text=True, timeout=30)
    return result.returncode == 0, result.stderr


def compile_schemdraw(py_code, output_svg):
    """Execute Schemdraw Python code to produce SVG."""
    py_file = output_svg.replace(".svg", ".py")
    # Ensure the code saves to the right path
    py_code = py_code.replace("d.save(", f"d.save('{output_svg}') # ")
    with open(py_file, "w") as f:
        f.write(py_code)
    venv_python = os.path.join(PROJECT_ROOT, ".venv", "bin", "python3")
    result = subprocess.run([venv_python, py_file],
                            capture_output=True, text=True, timeout=30,
                            cwd=PROJECT_ROOT)
    return result.returncode == 0 and os.path.exists(output_svg), result.stderr


def render_png(svg_path):
    """Render SVG to PNG using rsvg-convert."""
    png_path = svg_path.replace(".svg", ".png")
    result = subprocess.run(["rsvg-convert", "-w", "1200", svg_path, "-o", png_path],
                            capture_output=True, text=True, timeout=30)
    return result.returncode == 0


def generate_diagram(question_id, spec, model, output_dir):
    """Generate a single diagram from a spec."""
    prompt = f"""{STYLE_PROMPT}

Diagram specification:
Question ID: {question_id}
{spec}

Generate the diagram code now. Output ONLY the code."""

    print(f"  Calling LLM ({model})...")
    response = call_llm(prompt, model)
    if not response:
        print(f"  ERROR: Empty response from LLM")
        return False

    # Determine code type from response
    if "digraph" in response:
        code_type = "dot"
        code = extract_code(response, "dot")
        svg_path = os.path.join(output_dir, f"{question_id}.svg")
        print(f"  Compiling DOT...")
        success, err = compile_dot(code, svg_path)
    elif "schemdraw" in response.lower() or "import" in response:
        code_type = "python"
        code = extract_code(response, "python")
        svg_path = os.path.join(output_dir, f"{question_id}.svg")
        print(f"  Executing Schemdraw...")
        success, err = compile_schemdraw(code, svg_path)
    else:
        print(f"  ERROR: Could not determine code type from response")
        print(f"  Response preview: {response[:200]}")
        return False

    if not success:
        print(f"  ERROR: Compilation failed: {err[:200]}")
        return False

    # Sanitize and render
    sanitize_svg(svg_path)
    render_png(svg_path)
    size = os.path.getsize(svg_path)
    print(f"  OK: {size} bytes SVG + PNG")
    return True


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("section", help="Section prefix (e.g., B-003)")
    parser.add_argument("--limit", type=int, default=0, help="Max diagrams to generate")
    parser.add_argument("--model", default="mistral:mistral-small-latest", help="LLM model")
    parser.add_argument("--output", default=None, help="Output directory")
    args = parser.parse_args()

    output_dir = args.output or OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    reviews_dir = os.path.join(PROJECT_ROOT, "work", "reviews", args.section)
    if not os.path.isdir(reviews_dir):
        print(f"ERROR: No reviews found in {reviews_dir}")
        sys.exit(1)

    # Find all reviews needing diagrams
    targets = []
    for fname in sorted(os.listdir(reviews_dir)):
        if not fname.endswith(".toml"):
            continue
        filepath = os.path.join(reviews_dir, fname)
        needs = read_toml_key(filepath, "needsDiagram")
        if needs.lower() == "true":
            qid = fname.replace(".toml", "")
            spec = read_toml_key(filepath, "diagramSpec")
            if spec:
                targets.append((qid, spec))

    if args.limit > 0:
        targets = targets[:args.limit]

    print(f"=== Diagram Generator v2 ===")
    print(f"Section: {args.section}")
    print(f"Model: {args.model}")
    print(f"Targets: {len(targets)} diagrams")
    print(f"Output: {output_dir}")
    print()

    success_count = 0
    fail_count = 0
    for qid, spec in targets:
        print(f"[{qid}]")
        # Skip if already exists
        svg_path = os.path.join(output_dir, f"{qid}.svg")
        if os.path.exists(svg_path) and os.path.getsize(svg_path) > 500:
            print(f"  Skipping (already exists)")
            success_count += 1
            continue
        if generate_diagram(qid, spec, args.model, output_dir):
            success_count += 1
        else:
            fail_count += 1
        print()

    print(f"=== Complete: {success_count} succeeded, {fail_count} failed ===")


if __name__ == "__main__":
    main()
