#!/usr/bin/env fish
# Stage 1: Draft Markdown study pages for one section using hosted Gemma MoE via aichat.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

argparse 'l/limit=' -- $argv
or exit 1

if test (count $argv) -lt 1
    echo "Usage: ./bin/draft-section.fish <sectionPrefix> [--limit N]" >&2
    exit 1
end

set -l sectionPrefix $argv[1]
set -l maxItemCount 0
if set -q _flag_limit
    set maxItemCount $_flag_limit
end

set -l seedsDirPath (readConfigValue source seedsDirPath)
set -l draftsDirPath (readConfigValue paths draftsDirPath)
set -l drafterModel (readConfigValue models drafterModel)
set -l drafterDelaySec (readConfigValue pacing drafterDelaySec)
set -l rateLimitBackoffSec (readConfigValue pacing rateLimitBackoffSec)
set -l rateLimitBackoffMultiplier (readConfigValue pacing rateLimitBackoffMultiplier)
set -l maxRetryCount (readConfigValue pacing maxRetryCount)

set -l sectionSeedDirPath "$seedsDirPath/$sectionPrefix"
set -l sectionDraftDirPath "$draftsDirPath/$sectionPrefix"
mkdir -p "$sectionDraftDirPath"

set -l processedCount 0

for seedFilePath in "$sectionSeedDirPath"/*.txt
    if not test -f "$seedFilePath"
        echo "No seed files found in $sectionSeedDirPath. Run ./bin/slice-section.fish $sectionPrefix first." >&2
        exit 1
    end

    set -l questionId (basename "$seedFilePath" .txt)
    set -l draftFilePath "$sectionDraftDirPath/$questionId.md"

    # Skip existing non-empty drafts so interrupted runs resume cleanly.
    if test -s "$draftFilePath"
        continue
    end

    if test $maxItemCount -gt 0; and test $processedCount -ge $maxItemCount
        break
    end

    set -l attemptCount 0
    set -l draftSucceeded 0
    set -l currentBackoffSec $rateLimitBackoffSec

    while test $attemptCount -lt $maxRetryCount
        set attemptCount (math $attemptCount + 1)
        echo "Drafting $questionId (attempt $attemptCount/$maxRetryCount) with $drafterModel..."

        cat "$seedFilePath" | aichat -m "$drafterModel" -r ham-drafter > "$draftFilePath"
        if test $status -eq 0; and test -s "$draftFilePath"
            # Reasoning models emit chain-of-thought before the Markdown,
            # wrapped in <think> tags or as bare bullet points. The first
            # `# ` heading may appear mid-line or inside backticks.
            # Skip <think> blocks, skip backtick-enclosed `# ` references,
            # and extract from the first real heading onward.
            set -l strippedFilePath "$draftFilePath.stripped"
            awk '
                /<think>/  { inThink = 1; next }
                /<\/think>/ { inThink = 0; next }
                inThink    { next }
                !found {
                    pos = index($0, "# ")
                    if (pos > 0) {
                        if (pos > 1 && substr($0, pos-1, 1) == "`") {
                            next
                        }
                        found = 1
                        print substr($0, pos)
                    }
                    next
                }
                { print }
            ' "$draftFilePath" > "$strippedFilePath"
            if test -s "$strippedFilePath"
                mv "$strippedFilePath" "$draftFilePath"
            else
                rm -f "$strippedFilePath"
            end
            set draftSucceeded 1
            break
        end

        rm -f "$draftFilePath"
        echo "Rate limit or API error on $questionId — backing off $currentBackoffSec sec..." >&2
        sleep $currentBackoffSec
        set currentBackoffSec (math $currentBackoffSec \* $rateLimitBackoffMultiplier)
    end

    if test $draftSucceeded -eq 0
        echo "Failed to draft $questionId after $maxRetryCount attempts." >&2
        continue
    end

    set processedCount (math $processedCount + 1)
    # Pause between hosted requests to respect free-tier RPM ceilings.
    sleep $drafterDelaySec
end

echo "Stage 1 complete for $sectionPrefix ($processedCount new drafts written)."
