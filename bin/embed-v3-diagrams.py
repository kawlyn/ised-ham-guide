#!/usr/bin/env python3
"""Embed V3 SVG diagrams into assembled Markdown pages.

For each page:
- If it has an old SVG under '## Visual Diagram', replace it with the V3 SVG
- If it has a V3 diagram but no Visual Diagram section, append one
- If no V3 diagram exists, leave the page unchanged

Usage: python embed-v3-diagrams.py [--dry-run]
"""

import os
import re
import sys

SECTIONS = ["B-001", "B-002", "B-003", "B-004", "B-005", "B-006", "B-007", "B-008"]


def extract_svg_content(svg_path: str) -> str:
    """Read and return the raw SVG content."""
    with open(svg_path) as f:
        return f.read().strip()


def replace_or_insert_svg(md_path: str, svg_content: str, dry_run: bool = False) -> str:
    """Replace existing SVG or insert new Visual Diagram section. Returns action taken."""
    with open(md_path) as f:
        content = f.read()

    # Check if there's an existing Visual Diagram section with an SVG
    svg_pattern = re.compile(r'(## Visual Diagram\s*\n).*?(<svg.*?</svg>)', re.DOTALL)
    match = svg_pattern.search(content)

    if match:
        # Replace existing SVG
        old_svg = match.group(2)
        new_content = content.replace(old_svg, svg_content)
        action = "replaced"
    elif "## Visual Diagram" in content:
        # Section exists but no SVG — insert after the heading
        pattern = re.compile(r'(## Visual Diagram\s*\n)')
        new_content = pattern.sub(r'\1\n' + svg_content + '\n', content, count=1)
        action = "inserted into existing section"
    else:
        # No Visual Diagram section — append one at the end
        new_content = content.rstrip() + "\n\n## Visual Diagram\n\n" + svg_content + "\n"
        action = "appended new section"

    if not dry_run:
        with open(md_path, "w") as f:
            f.write(new_content)

    return action


def main():
    dry_run = "--dry-run" in sys.argv

    total_replaced = 0
    total_inserted = 0
    total_skipped = 0
    total_no_diagram = 0

    print("=== V3 Diagram Embedding ===")
    if dry_run:
        print("DRY RUN — no files will be modified")
    print()

    for section in SECTIONS:
        md_dir = f"output/markdown/{section}"
        svg_dir = f"work/diagrams/v3-{section}"

        if not os.path.isdir(md_dir):
            continue

        section_replaced = 0
        section_inserted = 0
        section_skipped = 0

        for filename in sorted(os.listdir(md_dir)):
            if not filename.endswith(".md"):
                continue

            question_id = filename[:-3]  # strip .md
            md_path = os.path.join(md_dir, filename)
            svg_path = os.path.join(svg_dir, f"{question_id}.svg")

            if not os.path.exists(svg_path):
                total_no_diagram += 1
                continue

            svg_content = extract_svg_content(svg_path)
            action = replace_or_insert_svg(md_path, svg_content, dry_run)

            if action == "replaced":
                section_replaced += 1
                total_replaced += 1
            else:
                section_inserted += 1
                total_inserted += 1

            if dry_run:
                print(f"  {question_id}: {action}")

        if section_replaced + section_inserted > 0:
            print(f"{section}: {section_replaced} replaced, {section_inserted} inserted")

    print()
    print("=== Summary ===")
    print(f"Replaced:  {total_replaced}")
    print(f"Inserted:  {total_inserted}")
    print(f"No V3 diagram: {total_no_diagram}")
    print(f"Total embedded: {total_replaced + total_inserted}")


if __name__ == "__main__":
    main()
