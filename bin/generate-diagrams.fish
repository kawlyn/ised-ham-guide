#!/usr/bin/env fish
# Stage 3: Generate validated inline SVG diagrams locally via AMD Lemonade Server for flagged questions.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

argparse 'l/limit=' -- $argv
or exit 1

if test (count $argv) -lt 1
    echo "Usage: ./bin/generate-diagrams.fish <sectionPrefix> [--limit N]" >&2
    exit 1
end

set -l sectionPrefix $argv[1]
set -l maxItemCount 0
if set -q _flag_limit
    set maxItemCount $_flag_limit
end

set -l reviewsDirPath (readConfigValue paths reviewsDirPath)
set -l diagramsDirPath (readConfigValue paths diagramsDirPath)
set -l svgModel (readConfigValue models svgModel)
set -l svgDelaySec (readConfigValue pacing svgDelaySec)

set -l sectionReviewDirPath "$reviewsDirPath/$sectionPrefix"
set -l sectionDiagramDirPath "$diagramsDirPath/$sectionPrefix"
mkdir -p "$sectionDiagramDirPath"

set -l generatedCount 0

for reviewFilePath in "$sectionReviewDirPath"/*.toml
    if not test -f "$reviewFilePath"
        continue
    end

    set -l needsDiagramFlag (readTomlKey "$reviewFilePath" needsDiagram)
    if test "$needsDiagramFlag" != "true"
        continue
    end

    set -l questionId (basename "$reviewFilePath" .toml)
    set -l svgFilePath "$sectionDiagramDirPath/$questionId.svg"

    if test -s "$svgFilePath"
        continue
    end

    if test $maxItemCount -gt 0; and test $generatedCount -ge $maxItemCount
        break
    end

    set -l diagramSpec (readTomlKey "$reviewFilePath" diagramSpec)
    echo "Generating local SVG for $questionId using $svgModel..."

    printf "Question ID: %s
Diagram brief: %s
" "$questionId" "$diagramSpec"         | aichat -m "$svgModel" -r ham-svg > "$svgFilePath"

    # Strip accidental markdown fences before XML validation.
    sed -i -E '/^```/d' "$svgFilePath"

    # aichat sometimes strips the opening < from <svg> tags.
    # Repair: if the first non-empty line starts with "svg" (no <), prepend it.
    set -l firstLine (head -1 "$svgFilePath" | string trim)
    if string match -q 'svg*' -- "$firstLine"; and not string match -q '<svg*' -- "$firstLine"
        sed -i '1s|^svg|<svg|' "$svgFilePath"
    end

    # Also repair case where <svg appears mid-line without proper opening.
    if not grep -q '<svg' "$svgFilePath"; and grep -q 'svg' "$svgFilePath"
        sed -i 's|^\([[:space:]]*\)svg|\1<svg|' "$svgFilePath"
    end

    if not grep -q '<svg' "$svgFilePath"; or not grep -q '</svg>' "$svgFilePath"
        echo "Invalid SVG boundaries for $questionId — removing broken output." >&2
        rm -f "$svgFilePath"
        continue
    end

    # Validate XML syntax when xmllint is available so malformed SVGs never enter output.
    if command -q xmllint
        xmllint --noout "$svgFilePath"
        if test $status -ne 0
            echo "xmllint rejected $svgFilePath — removing broken SVG." >&2
            rm -f "$svgFilePath"
            continue
        end
    end

    set generatedCount (math $generatedCount + 1)
    sleep $svgDelaySec
end

echo "Stage 3 complete for $sectionPrefix ($generatedCount validated SVGs written)."
