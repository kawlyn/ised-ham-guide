#!/usr/bin/env fish
# Assemble vetted drafts and validated inline SVGs into publish-ready Markdown pages.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

if test (count $argv) -lt 1
    echo "Usage: ./bin/assemble-section.fish <sectionPrefix>" >&2
    exit 1
end

set -l sectionPrefix $argv[1]
set -l draftsDirPath (readConfigValue paths draftsDirPath)
set -l diagramsDirPath (readConfigValue paths diagramsDirPath)
set -l outputDirPath (readConfigValue paths outputDirPath)

set -l sectionDraftDirPath "$draftsDirPath/$sectionPrefix"
set -l sectionDiagramDirPath "$diagramsDirPath/$sectionPrefix"
set -l sectionOutputDirPath "$outputDirPath/$sectionPrefix"
mkdir -p "$sectionOutputDirPath"

set -l assembledCount 0

for draftFilePath in "$sectionDraftDirPath"/*.md
    if not test -f "$draftFilePath"
        continue
    end

    set -l questionId (basename "$draftFilePath" .md)
    set -l svgFilePath "$sectionDiagramDirPath/$questionId.svg"
    set -l finalPagePath "$sectionOutputDirPath/$questionId.md"

    cp "$draftFilePath" "$finalPagePath"

    # Append a dedicated Visual Diagram section when a validated SVG exists for this question.
    if test -s "$svgFilePath"
        printf "
## Visual Diagram

" >> "$finalPagePath"
        cat "$svgFilePath" >> "$finalPagePath"
        printf "
" >> "$finalPagePath"
    end

    set assembledCount (math $assembledCount + 1)
end

echo "Assembled $assembledCount final Markdown pages in $sectionOutputDirPath"
