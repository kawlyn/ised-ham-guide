#!/usr/bin/env fish
# Stage 2: Fact-check drafts and triage SVG diagram need using a larger model via aichat.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

argparse 'l/limit=' -- $argv
or exit 1

if test (count $argv) -lt 1
    echo "Usage: ./bin/review-section.fish <sectionPrefix> [--limit N]" >&2
    exit 1
end

set -l sectionPrefix $argv[1]
set -l maxItemCount 0
if set -q _flag_limit
    set maxItemCount $_flag_limit
end

set -l seedsDirPath (readConfigValue source seedsDirPath)
set -l draftsDirPath (readConfigValue paths draftsDirPath)
set -l reviewsDirPath (readConfigValue paths reviewsDirPath)
set -l editorModel (readConfigValue models editorModel)
set -l editorDelaySec (readConfigValue pacing editorDelaySec)
set -l rateLimitBackoffSec (readConfigValue pacing rateLimitBackoffSec)
set -l rateLimitBackoffMultiplier (readConfigValue pacing rateLimitBackoffMultiplier)
set -l maxRetryCount (readConfigValue pacing maxRetryCount)

set -l sectionSeedDirPath "$seedsDirPath/$sectionPrefix"
set -l sectionDraftDirPath "$draftsDirPath/$sectionPrefix"
set -l sectionReviewDirPath "$reviewsDirPath/$sectionPrefix"
mkdir -p "$sectionReviewDirPath"

set -l reviewedCount 0

for draftFilePath in "$sectionDraftDirPath"/*.md
    if not test -f "$draftFilePath"
        echo "No drafts found in $sectionDraftDirPath. Run ./bin/draft-section.fish $sectionPrefix first." >&2
        exit 1
    end

    set -l questionId (basename "$draftFilePath" .md)
    set -l seedFilePath "$sectionSeedDirPath/$questionId.txt"
    set -l reviewFilePath "$sectionReviewDirPath/$questionId.toml"

    # Skip questions that already have a saved TOML verdict.
    if test -s "$reviewFilePath"
        continue
    end

    if test $maxItemCount -gt 0; and test $reviewedCount -ge $maxItemCount
        break
    end

    set -l attemptCount 0
    set -l reviewSucceeded 0
    set -l currentBackoffSec $rateLimitBackoffSec

    while test $attemptCount -lt $maxRetryCount
        set attemptCount (math $attemptCount + 1)
        echo "Reviewing $questionId (attempt $attemptCount/$maxRetryCount) with $editorModel..."

        begin
            echo "=== ORIGINAL ISED SEED ==="
            cat "$seedFilePath"
            echo ""
            echo "=== DRAFT STUDY PAGE ==="
            cat "$draftFilePath"
        end | aichat -m "$editorModel" -r ham-editor > "$reviewFilePath"

        if test $status -eq 0; and test -s "$reviewFilePath"
            set reviewSucceeded 1
            break
        end

        rm -f "$reviewFilePath"
        echo "Review call failed on $questionId — backing off $currentBackoffSec sec..." >&2
        sleep $currentBackoffSec
        set currentBackoffSec (math $currentBackoffSec \* $rateLimitBackoffMultiplier)
    end

    if test $reviewSucceeded -eq 0
        echo "Failed to review $questionId after $maxRetryCount attempts." >&2
        continue
    end

    # Strip accidental markdown code fences if the model wrapped the TOML block.
    sed -i -E '/^```/d' "$reviewFilePath"

    set reviewedCount (math $reviewedCount + 1)
    sleep $editorDelaySec
end

echo "Stage 2 complete for $sectionPrefix ($reviewedCount new TOML reviews written)."
