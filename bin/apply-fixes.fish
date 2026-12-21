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
set -l fixModel (readConfigValue models fixModel)
set -l fixDelaySec (readConfigValue pacing editorDelaySec)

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
    end | aichat -m "$fixModel" -r ham-drafter > "$tempPatchedPath"

    if test $status -eq 0; and test -s "$tempPatchedPath"
        # Strip reasoning leakage same as draft-section.fish.
        awk '
            /<think>/  { inThink = 1; next }
            /<\/think>/ { inThink = 0; next }
            inThink    { next }
            !found {
                pos = index($0, "# ")
                if (pos > 0) {
                    if (pos > 1 && substr($0, pos-1, 1) == "`") next
                    found = 1
                    print substr($0, pos)
                }
                next
            }
            { print }
        ' "$tempPatchedPath" > "$tempPatchedPath.stripped"
        if test -s "$tempPatchedPath.stripped"
            mv "$tempPatchedPath.stripped" "$tempPatchedPath"
        else
            rm -f "$tempPatchedPath.stripped"
        end
        # Normalize heading: ensure first line starts with "# <questionId>:".
        # Some models drop the question ID prefix when rewriting.
        set -l firstLine (head -1 "$tempPatchedPath")
        if not string match -q "# $questionId:*" -- "$firstLine"
            # Extract title text after "# " and prepend question ID.
            set -l titleText (string replace -r '^#\s*' '' -- "$firstLine")
            set -l normalizedHeading "# $questionId: $titleText"
            sed -i "1s|.*|$normalizedHeading|" "$tempPatchedPath"
        end
        mv "$tempPatchedPath" "$draftFilePath"
        # Mark the review verdict as patched so subsequent runs skip it.
        sed -i 's/^status = "fix"/status = "patched"/' "$reviewFilePath"
        set fixedCount (math $fixedCount + 1)
    else
        rm -f "$tempPatchedPath"
        echo "Patch failed for $questionId." >&2
    end

    sleep $fixDelaySec
end

echo "Stage 2b complete for $sectionPrefix ($fixedCount drafts patched)."
