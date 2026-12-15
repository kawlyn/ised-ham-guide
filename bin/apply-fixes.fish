#!/usr/bin/env fish
# Stage 2b: Patch only drafts flagged with status = "fix" in Stage 2 TOML verdicts.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

argparse 'l/limit=' -- $argv
or exit 1

if test (count $argv) -lt 1
    echo "Usage: ./bin/apply-fixes.fish <sectionPrefix> [--limit N]" >&2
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
set -l drafterModel (readConfigValue models drafterModel)
set -l drafterDelaySec (readConfigValue pacing drafterDelaySec)

set -l sectionSeedDirPath "$seedsDirPath/$sectionPrefix"
set -l sectionDraftDirPath "$draftsDirPath/$sectionPrefix"
set -l sectionReviewDirPath "$reviewsDirPath/$sectionPrefix"

set -l fixedCount 0

for reviewFilePath in "$sectionReviewDirPath"/*.toml
    if not test -f "$reviewFilePath"
        continue
    end

    set -l reviewStatus (readTomlKey "$reviewFilePath" status)
    if test "$reviewStatus" != "fix"
        continue
    end

    if test $maxItemCount -gt 0; and test $fixedCount -ge $maxItemCount
        break
    end

    set -l questionId (basename "$reviewFilePath" .toml)
    set -l seedFilePath "$sectionSeedDirPath/$questionId.txt"
    set -l draftFilePath "$sectionDraftDirPath/$questionId.md"
    set -l correctionsNote (readTomlKey "$reviewFilePath" corrections)
    set -l tempPatchedPath "$draftFilePath.patched"

    echo "Applying editor corrections to $questionId..."

    begin
        echo "=== ORIGINAL ISED SEED ==="
        cat "$seedFilePath"
        echo ""
        echo "=== PREVIOUS DRAFT ==="
        cat "$draftFilePath"
        echo ""
        echo "=== REQUIRED CORRECTIONS ==="
        echo "$correctionsNote"
        echo "Rewrite the study page fixing every item listed above."
    end | aichat -m "$drafterModel" -r ham-drafter > "$tempPatchedPath"

    if test $status -eq 0; and test -s "$tempPatchedPath"
        mv "$tempPatchedPath" "$draftFilePath"
        # Mark the review verdict as patched so subsequent runs skip it.
        sed -i 's/^status = "fix"/status = "patched"/' "$reviewFilePath"
        set fixedCount (math $fixedCount + 1)
    else
        rm -f "$tempPatchedPath"
        echo "Patch failed for $questionId." >&2
    end

    sleep $drafterDelaySec
end

echo "Stage 2b complete for $sectionPrefix ($fixedCount drafts patched)."
