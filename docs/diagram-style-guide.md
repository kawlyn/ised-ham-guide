# Tokyo Night Diagram Style Guide

## Color Palette (Tokyo Night)

| Role | Hex | Usage |
|---|---|---|
| Background | `#1a1b26` | Diagram canvas background |
| Surface | `#16161e` | Box fills, panel backgrounds |
| Foreground | `#c0caf5` | Primary text, labels |
| Blue | `#7aa2f7` | Signal path, primary components |
| Cyan | `#7dcfff` | Secondary signal, annotations |
| Green | `#9ece6a` | Ground, correct/positive indicators |
| Yellow | `#e0af68` | Warning, current flow, attention |
| Orange | `#ff9e64` | High power, caution |
| Red | `#f7768e` | Error, harmonic, prohibited |
| Purple | `#bb9af7` | Special components, highlights |
| Gray | `#565f89` | Muted text, secondary labels |
| Border | `#414868` | Box borders, dividers |

## Typography

- Font family: `system-ui, -apple-system, sans-serif`
- Title: 16px, bold, foreground color
- Box labels: 14px, foreground color
- Annotations: 12px, gray color
- Minimum font size: 11px (legibility threshold)

## Geometry Rules

- Canvas: `viewBox="0 0 600 320"` (standard), or `600 400` for complex diagrams
- Box corner radius: `rx="6"`
- Box stroke width: `2px`
- Arrow stroke width: `2px`
- Minimum spacing between elements: `20px`
- Minimum spacing between groups: `40px`
- Minimum margin from canvas edge: `20px`

## Component Conventions

### Block Diagrams
- Signal flow: left to right
- Boxes: surface fill, border stroke, rounded corners
- Arrows: blue for signal, yellow for power/current
- Ground symbol: green, standard three-line descending pattern

### Circuit Schematics
- Standard IEEE/ANSI symbols
- Wires: foreground color, 2px
- Junction dots: filled circles, foreground color
- Component labels: above or beside symbol, never overlapping
- Value labels: below or beside symbol, gray color

### Waveforms / Graphs
- Axes: gray color, 1.5px
- Grid lines: border color, 0.5px, dashed
- Signal trace: blue or cyan, 2px
- Reference trace: yellow, 1.5px, dashed
- Labels: outside plot area, never overlapping data

## Legibility Thresholds (Vision QA Checklist)

- [ ] All text is at least 11px
- [ ] No text overlaps other text or graphics
- [ ] All elements within canvas bounds (no overflow)
- [ ] Contrast ratio sufficient (foreground on background)
- [ ] Arrows don't cross through boxes or text
- [ ] Labels are adjacent to their components
- [ ] Color usage is consistent with palette roles
