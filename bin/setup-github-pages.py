#!/usr/bin/env python3
"""Set up Jekyll site in docs/ for GitHub Pages.

Creates:
- docs/_config.yml
- docs/_layouts/default.html (Tokyo Night dark theme)
- docs/assets/css/style.css
- docs/index.md (landing page)
- docs/B-XXX.md (section index pages)
- docs/B-XXX/*.md (question pages with front matter)
"""

import os
import re
import shutil

SECTIONS = {
    "B-001": "Regulations & Policy",
    "B-002": "Operating Procedures",
    "B-003": "Station Setup & Equipment",
    "B-004": "Components & Circuits",
    "B-005": "Basic Electronics",
    "B-006": "Feedlines & Antennas",
    "B-007": "Radio Wave Propagation",
    "B-008": "Interference & Suppression",
}

DOCS_DIR = "docs"


def write_config():
    """Write Jekyll _config.yml."""
    config = """title: Canadian Amateur Radio Study Guide
description: ISED Basic Qualification exam prep with diagrams
url: "https://kawlyn.github.io"
baseurl: "/ised-ham-guide"
theme: null
markdown: kramdown
kramdown:
  input: GFM
  syntax_highlighter: rouge
permalink: pretty
exclude:
  - ".git"
  - "node_modules"
"""
    os.makedirs(DOCS_DIR, exist_ok=True)
    with open(f"{DOCS_DIR}/_config.yml", "w") as f:
        f.write(config)
    print("✓ _config.yml")


def write_layout():
    """Write the default HTML layout with Tokyo Night theme."""
    layout_dir = f"{DOCS_DIR}/_layouts"
    os.makedirs(layout_dir, exist_ok=True)

    layout = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ page.title }} | Canadian Ham Radio Study Guide</title>
  <link rel="stylesheet" href="{{ '/assets/css/style.css' | relative_url }}">
</head>
<body>
  <nav class="topnav">
    <a href="{{ '/' | relative_url }}">📻 Ham Guide</a>
    <div class="nav-links">
      {% for section in site.data.sections %}
      <a href="{{ section.url | relative_url }}">{{ section.id }}</a>
      {% endfor %}
    </div>
  </nav>
  <main class="content">
    {{ content }}
  </main>
  <footer>
    <p>Canadian Amateur Radio Basic Qualification Study Guide • Built with 📻 by VE7WLN</p>
  </footer>
</body>
</html>
"""
    with open(f"{layout_dir}/default.html", "w") as f:
        f.write(layout)
    print("✓ _layouts/default.html")


def write_css():
    """Write Tokyo Night CSS."""
    css_dir = f"{DOCS_DIR}/assets/css"
    os.makedirs(css_dir, exist_ok=True)

    css = """/* Tokyo Night Theme for Ham Radio Study Guide */
:root {
  --bg: #1a1b26;
  --bg-surface: #16161e;
  --fg: #c0caf5;
  --fg-muted: #565f89;
  --blue: #7aa2f7;
  --cyan: #7dcfff;
  --green: #9ece6a;
  --yellow: #e0af68;
  --orange: #ff9e64;
  --red: #f7768e;
  --purple: #bb9af7;
  --border: #414868;
}

* { box-sizing: border-box; }

body {
  background: var(--bg);
  color: var(--fg);
  font-family: system-ui, -apple-system, sans-serif;
  line-height: 1.7;
  margin: 0;
  padding: 0;
}

.topnav {
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
  padding: 12px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: sticky;
  top: 0;
  z-index: 100;
}

.topnav a {
  color: var(--blue);
  text-decoration: none;
  font-weight: 600;
}

.topnav a:hover { color: var(--cyan); }

.nav-links { display: flex; gap: 12px; flex-wrap: wrap; }

.nav-links a {
  font-size: 0.85em;
  padding: 4px 8px;
  border-radius: 4px;
  background: var(--bg);
  border: 1px solid var(--border);
}

.nav-links a:hover {
  background: var(--border);
  color: var(--fg);
}

.content {
  max-width: 800px;
  margin: 0 auto;
  padding: 32px 24px;
}

h1 {
  color: var(--blue);
  border-bottom: 2px solid var(--border);
  padding-bottom: 8px;
  font-size: 1.5em;
}

h2 {
  color: var(--cyan);
  margin-top: 32px;
  font-size: 1.2em;
}

h3 { color: var(--purple); font-size: 1.05em; }

a { color: var(--blue); }
a:hover { color: var(--cyan); }

ul { padding-left: 24px; }
li { margin: 4px 0; }

strong { color: var(--green); }

code {
  background: var(--bg-surface);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.9em;
  color: var(--yellow);
}

pre {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 16px;
  overflow-x: auto;
}

pre code { background: none; padding: 0; color: var(--fg); }

svg {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 16px auto;
  border-radius: 8px;
}

footer {
  text-align: center;
  padding: 24px;
  color: var(--fg-muted);
  font-size: 0.85em;
  border-top: 1px solid var(--border);
  margin-top: 48px;
}

/* Section index grid */
.section-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmas(280px, 1fr));
  gap: 16px;
  margin: 24px 0;
}

.section-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 20px;
  text-decoration: none;
  transition: border-color 0.2s;
}

.section-card:hover { border-color: var(--blue); }

.section-card h2 {
  margin: 0 0 8px 0;
  font-size: 1.1em;
}

.section-card p {
  color: var(--fg-muted);
  font-size: 0.9em;
  margin: 0;
}

/* Question list */
.question-list {
  list-style: none;
  padding: 0;
}

.question-list li {
  padding: 8px 0;
  border-bottom: 1px solid var(--border);
}

.question-list li:last-child { border-bottom: none; }

.question-list a {
  display: flex;
  justify-content: space-between;
  align-items: center;
  text-decoration: none;
  padding: 4px 0;
}

.question-list a:hover { color: var(--cyan); }

.question-list .qid {
  font-family: monospace;
  color: var(--fg-muted);
  font-size: 0.85em;
}

.question-list .has-diagram::after {
  content: "📐";
  margin-left: 8px;
}

/* Correct answer highlight */
li:has(strong:contains("Correct")) {
  background: rgba(158, 206, 106, 0.1);
  border-radius: 4px;
  padding: 4px 8px;
}

@media (max-width: 600px) {
  .topnav { flex-direction: column; gap: 8px; }
  .nav-links { justify-content: center; }
  .content { padding: 16px; }
}
"""
    with open(f"{css_dir}/style.css", "w") as f:
        f.write(css)
    print("✓ assets/css/style.css")


def write_sections_data():
    """Write _data/sections.yml for nav."""
    data_dir = f"{DOCS_DIR}/_data"
    os.makedirs(data_dir, exist_ok=True)

    lines = []
    for sid, name in SECTIONS.items():
        lines.append(f'- id: "{sid}"')
        lines.append(f'  name: "{name}"')
        lines.append(f'  url: "/{sid}.html"')
    
    with open(f"{data_dir}/sections.yml", "w") as f:
        f.write("\n".join(lines) + "\n")
    print("✓ _data/sections.yml")


def extract_title(content: str) -> str:
    """Extract the title from the first # heading."""
    match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return "Question"


def convert_question_pages():
    """Convert all question markdown files with Jekyll front matter."""
    total = 0
    for section in SECTIONS:
        src_dir = f"output/markdown/{section}"
        dst_dir = f"{DOCS_DIR}/{section}"
        os.makedirs(dst_dir, exist_ok=True)

        if not os.path.isdir(src_dir):
            continue

        for filename in sorted(os.listdir(src_dir)):
            if not filename.endswith(".md"):
                continue

            question_id = filename[:-3]
            src_path = os.path.join(src_dir, filename)
            dst_path = os.path.join(dst_dir, filename)

            with open(src_path) as f:
                content = f.read()

            title = extract_title(content)
            # Clean title for YAML (escape quotes)
            title_escaped = title.replace('"', '\\"')

            # Check if page has a diagram
            has_diagram = "<svg" in content
            diagram_marker = " 📐" if has_diagram else ""

            front_matter = f"""---
layout: default
title: "{title_escaped}"
section: {section}
question_id: {question_id}
has_diagram: {str(has_diagram).lower()}
---

"""
            
            with open(dst_path, "w") as f:
                f.write(front_matter + content)

            total += 1

        print(f"✓ {section}: {len([f for f in os.listdir(dst_dir) if f.endswith('.md')])} pages")

    print(f"  Total: {total} question pages")


def create_section_indexes():
    """Create index page for each section."""
    for section, name in SECTIONS.items():
        src_dir = f"output/markdown/{section}"
        if not os.path.isdir(src_dir):
            continue

        questions = []
        for filename in sorted(os.listdir(src_dir)):
            if not filename.endswith(".md"):
                continue
            question_id = filename[:-3]
            src_path = os.path.join(src_dir, filename)
            with open(src_path) as f:
                content = f.read()
            title = extract_title(content)
            # Truncate long titles
            short_title = title[:80] + "..." if len(title) > 80 else title
            has_diagram = "<svg" in content
            questions.append((question_id, short_title, has_diagram))

        # Build the index page
        lines = [
            "---",
            "layout: default",
            f'title: "{section} — {name}"',
            "---",
            "",
            f"# {section}: {name}",
            "",
            f"{len(questions)} questions in this section.",
            "",
            '<ul class="question-list">',
        ]

        for qid, title, has_diagram in questions:
            diagram_class = ' class="has-diagram"' if has_diagram else ""
            url = f"/{section}/{qid}.html"
            lines.append(f'  <li{diagram_class}><a href="{url}"><span>{title}</span><span class="qid">{qid}</span></a></li>')

        lines.extend(["</ul>", ""])

        index_path = f"{DOCS_DIR}/{section}.md"
        with open(index_path, "w") as f:
            f.write("\n".join(lines))

        print(f"✓ {section}.md ({len(questions)} questions)")


def create_landing_page():
    """Create the main index.md landing page."""
    total_questions = 0
    total_diagrams = 0
    section_cards = []

    for section, name in SECTIONS.items():
        src_dir = f"output/markdown/{section}"
        if not os.path.isdir(src_dir):
            continue
        count = len([f for f in os.listdir(src_dir) if f.endswith(".md")])
        total_questions += count
        
        diagram_count = 0
        for filename in os.listdir(src_dir):
            if filename.endswith(".md"):
                with open(os.path.join(src_dir, filename)) as f:
                    if "<svg" in f.read():
                        diagram_count += 1
        total_diagrams += diagram_count

        section_cards.append((section, name, count, diagram_count))

    lines = [
        "---",
        "layout: default",
        'title: "Canadian Amateur Radio Study Guide"',
        "---",
        "",
        "# 📻 Canadian Amateur Radio Study Guide",
        "",
        "Preparation for the **ISED Basic Qualification** exam.",
        "",
        f"**{total_questions} questions** across **8 sections** with **{total_diagrams} diagrams**.",
        "",
        "## Sections",
        "",
        '<div class="section-grid">',
    ]

    for section, name, count, diagrams in section_cards:
        lines.append(f'  <a href="/{section}.html" class="section-card">')
        lines.append(f"    <h2>{section}</h2>")
        lines.append(f"    <p>{name}</p>")
        lines.append(f'    <p>{count} questions • {diagrams} diagrams</p>')
        lines.append("  </a>")

    lines.extend([
        "</div>",
        "",
        "## About",
        "",
        "This study guide covers the ISED Canadian Basic Qualification amateur radio exam. "
        "Each question includes the correct answer, explanations for why wrong options fail, "
        "and memory hooks. Diagrams use the Tokyo Night dark theme.",
        "",
        "Built with Fish shell, aichat, and Mistral AI. Diagrams generated by Mistral Large.",
        "",
    ])

    with open(f"{DOCS_DIR}/index.md", "w") as f:
        f.write("\n".join(lines))

    print(f"✓ index.md ({total_questions} questions, {total_diagrams} diagrams)")


def main():
    print("=== Setting up Jekyll site in docs/ ===")
    print()
    write_config()
    write_layout()
    write_css()
    write_sections_data()
    print()
    print("Converting question pages...")
    convert_question_pages()
    print()
    print("Creating section indexes...")
    create_section_indexes()
    print()
    create_landing_page()
    print()
    print("=== Done ===")


if __name__ == "__main__":
    main()
