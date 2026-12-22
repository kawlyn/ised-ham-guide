#!/usr/bin/env python3
"""Test diagram generation with Tokyo Night palette.
Generates sample diagrams using Schemdraw (circuits) and Graphviz (block diagrams).
"""

import os
import subprocess
import sys

# Tokyo Night palette
TOKYO_NIGHT = {
    "bg": "#1a1b26",
    "surface": "#16161e",
    "fg": "#c0caf5",
    "blue": "#7aa2f7",
    "cyan": "#7dcfff",
    "green": "#9ece6a",
    "yellow": "#e0af68",
    "orange": "#ff9e64",
    "red": "#f7768e",
    "purple": "#bb9af7",
    "gray": "#565f89",
    "border": "#414868",
}

OUTPUT_DIR = "work/diagrams/tokyo-test"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def test_schemdraw_resistor():
    """Simple resistor voltage divider circuit."""
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing()
    d.config(unit=3, font="sans-serif")
    d += elm.SourceV().label("12V", color=TOKYO_NIGHT["yellow"])
    d += elm.Resistor().up().label("R1\n10k", color=TOKYO_NIGHT["fg"]).color(TOKYO_NIGHT["blue"])
    d += elm.Resistor().down().label("R2\n10k", color=TOKYO_NIGHT["fg"]).color(TOKYO_NIGHT["blue"])
    d += elm.Ground().color(TOKYO_NIGHT["green"])
    d.save(os.path.join(OUTPUT_DIR, "schemdraw-voltage-divider.svg"))
    print("Schemdraw: voltage divider saved")


def test_schemdraw_amplifier():
    """Simple transistor amplifier circuit."""
    import schemdraw
    import schemdraw.elements as elm

    d = schemdraw.Drawing()
    d.config(unit=3, font="sans-serif")
    d += elm.SourceV().label("Vcc", color=TOKYO_NIGHT["yellow"])
    d += elm.Resistor().right().label("Rc", color=TOKYO_NIGHT["fg"]).color(TOKYO_NIGHT["blue"])
    d += elm.BjtNpn().label("Q1", color=TOKYO_NIGHT["fg"]).color(TOKYO_NIGHT["purple"])
    d += elm.Resistor().down().label("Re", color=TOKYO_NIGHT["fg"]).color(TOKYO_NIGHT["blue"])
    d += elm.Ground().color(TOKYO_NIGHT["green"])
    d.save(os.path.join(OUTPUT_DIR, "schemdraw-amplifier.svg"))
    print("Schemdraw: amplifier saved")


def test_graphviz_block_diagram():
    """HF station block diagram using Graphviz."""
    dot_source = f"""
digraph G {{
    bgcolor="{TOKYO_NIGHT['bg']}"
    node [shape=box, style="rounded,filled", fillcolor="{TOKYO_NIGHT['surface']}",
          color="{TOKYO_NIGHT['border']}", fontcolor="{TOKYO_NIGHT['fg']}",
          fontname="sans-serif", fontsize=14, penwidth=2]
    edge [color="{TOKYO_NIGHT['blue']}", penwidth=2, fontcolor="{TOKYO_NIGHT['gray']}",
          fontname="sans-serif", fontsize=12]

    rankdir=LR

    transceiver [label="Transceiver"]
    filter [label="Low-Pass\\nFilter", fillcolor="{TOKYO_NIGHT['surface']}", color="{TOKYO_NIGHT['yellow']}"]
    swr [label="SWR Meter"]
    tuner [label="Antenna\\nTuner"]
    antenna [label="Antenna", shape=ellipse]

    transceiver -> filter -> swr -> tuner -> antenna
}}
"""
    dot_file = os.path.join(OUTPUT_DIR, "graphviz-hf-station.dot")
    svg_file = os.path.join(OUTPUT_DIR, "graphviz-hf-station.svg")
    with open(dot_file, "w") as f:
        f.write(dot_source)
    result = subprocess.run(["dot", "-Tsvg", dot_file, "-o", svg_file],
                            capture_output=True, text=True)
    if result.returncode == 0:
        print("Graphviz: HF station saved")
    else:
        print(f"Graphviz error: {result.stderr}")


def test_graphviz_signal_flow():
    """Signal flow with feedback loop."""
    dot_source = f"""
digraph G {{
    bgcolor="{TOKYO_NIGHT['bg']}"
    node [shape=box, style="rounded,filled", fillcolor="{TOKYO_NIGHT['surface']}",
          color="{TOKYO_NIGHT['border']}", fontcolor="{TOKYO_NIGHT['fg']}",
          fontname="sans-serif", fontsize=14, penwidth=2]
    edge [color="{TOKYO_NIGHT['blue']}", penwidth=2, fontcolor="{TOKYO_NIGHT['gray']}",
          fontname="sans-serif", fontsize=12]

    rankdir=LR

    input [label="Audio In", shape=ellipse, fillcolor="{TOKYO_NIGHT['surface']}"]
    mic_amp [label="Mic\\nAmplifier"]
    modulator [label="Modulator", color="{TOKYO_NIGHT['purple']}"]
    rf_amp [label="RF\\nAmplifier", color="{TOKYO_NIGHT['orange']}"]
    antenna [label="Antenna", shape=ellipse]
    alc [label="ALC\\nDetector", fillcolor="{TOKYO_NIGHT['surface']}", color="{TOKYO_NIGHT['yellow']}"]

    input -> mic_amp -> modulator -> rf_amp -> antenna
    rf_amp -> alc [color="{TOKYO_NIGHT['yellow']}", style=dashed, fontcolor="{TOKYO_NIGHT['yellow']}", fontname="sans-serif"]
    alc -> mic_amp [color="{TOKYO_NIGHT['yellow']}", style=dashed, label="feedback",
                    fontcolor="{TOKYO_NIGHT['yellow']}", fontname="sans-serif"]
}}
"""
    dot_file = os.path.join(OUTPUT_DIR, "graphviz-signal-flow.dot")
    svg_file = os.path.join(OUTPUT_DIR, "graphviz-signal-flow.svg")
    with open(dot_file, "w") as f:
        f.write(dot_source)
    result = subprocess.run(["dot", "-Tsvg", dot_file, "-o", svg_file],
                            capture_output=True, text=True)
    if result.returncode == 0:
        print("Graphviz: signal flow saved")
    else:
        print(f"Graphviz error: {result.stderr}")


def sanitize_svg(svg_path):
    """Post-process SVG to enforce style guide: no serif fonts, no black text."""
    import re
    with open(svg_path, "r") as f:
        content = f.read()

    # Replace any serif font references with sans-serif
    content = re.sub(r'font-family="[^"]*[Ss]erif[^"]*"', 'font-family="sans-serif"', content)
    content = re.sub(r"font-family='[^']*[Ss]erif[^']*'", "font-family='sans-serif'", content)
    # Replace Times New Roman, Georgia, etc.
    content = re.sub(r'font-family="[^"]*Times[^"]*"', 'font-family="sans-serif"', content)
    content = re.sub(r'font-family="[^"]*Georgia[^"]*"', 'font-family="sans-serif"', content)

    # Add fill to text elements that don't have one (prevents black-on-dark)
    # Match <text ...> without fill= attribute
    def add_fill_to_text(match):
        tag = match.group(0)
        if 'fill=' not in tag:
            return tag.replace('<text ', f'<text fill="{TOKYO_NIGHT["fg"]}" ', 1)
        return tag
    content = re.sub(r'<text[^>]*>', add_fill_to_text, content)

    with open(svg_path, "w") as f:
        f.write(content)


def render_all_to_png():
    """Render all SVGs to PNG using rsvg-convert."""
    for fname in os.listdir(OUTPUT_DIR):
        if fname.endswith(".svg"):
            svg_path = os.path.join(OUTPUT_DIR, fname)
            png_path = svg_path.replace(".svg", ".png")
            result = subprocess.run(["rsvg-convert", "-w", "1200", svg_path, "-o", png_path],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                print(f"Rendered: {fname} -> PNG")
            else:
                print(f"Render error {fname}: {result.stderr}")


if __name__ == "__main__":
    print("=== Tokyo Night Diagram Test ===")
    print(f"Output: {OUTPUT_DIR}")
    print()
    try:
        test_schemdraw_resistor()
        test_schemdraw_amplifier()
    except Exception as e:
        print(f"Schemdraw error: {e}")
    test_graphviz_block_diagram()
    test_graphviz_signal_flow()
    print()
    # Sanitize all SVGs before rendering
    for fname in os.listdir(OUTPUT_DIR):
        if fname.endswith(".svg"):
            sanitize_svg(os.path.join(OUTPUT_DIR, fname))
    print("Sanitized all SVGs (serif fonts removed, text fill enforced)")
    print()
    render_all_to_png()
    print()
    print("=== Done ===")
    print(f"Files in {OUTPUT_DIR}:")
    for f in sorted(os.listdir(OUTPUT_DIR)):
        print(f"  {f}")
