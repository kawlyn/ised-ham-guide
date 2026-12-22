#!/usr/bin/env fish
# Gemma 4 Regular vs MTP comparison test.
# Run this manually: fish bin/gemma-compare.fish
# Make sure no other models are loaded in Lemonade before running.

set -l scriptDirPath (status dirname)
set -l projectRoot (realpath "$scriptDirPath/..")
cd "$projectRoot"

set -l testDir "work/gemma-compare"
mkdir -p "$testDir"

set -l questions B-006-001-001 B-006-001-002 B-006-001-003 B-006-001-004 B-006-001-005
set -l models "lemonade:Gemma-4-12B-it-GGUF" "lemonade:Gemma-4-12B-it-MTP-GGUF"
set -l modelLabels "regular" "mtp"

echo "=== Gemma 4 Regular vs MTP Comparison ==="
echo "Questions: $questions"
echo ""

for i in (seq (count $models))
    set -l model $models[$i]
    set -l label $modelLabels[$i]
    echo "--- Testing: $label ($model) ---"
    echo "Make sure ONLY this model is loaded in Lemonade."
    echo "Press Enter when ready, or Ctrl+C to abort."
    read

    for qid in $questions
        echo -n "  $qid: "
        set -l start (date +%s)
        cat "data/seeds/B-006/$qid.txt" | aichat -m "$model" -r ham-drafter > "$testDir/$label-$qid.md" 2>&1
        set -l end (date +%s)
        set -l elapsed (math $end - $start)
        set -l size (wc -c < "$testDir/$label-$qid.md")
        set -l lines (wc -l < "$testDir/$label-$qid.md")
        set -l hasThink (grep -c '<think>' "$testDir/$label-$qid.md" 2>/dev/null; or echo 0)
        set -l hasHeading (head -1 "$testDir/$label-$qid.md" | grep -c '^# ' 2>/dev/null; or echo 0)
        echo "$elapsed"s", "$size"b, "$lines"L, think:"$hasThink", head:"$hasHeading""
    end
    echo ""
    echo "Unload $label model before continuing."
    echo ""
end

echo "=== Comparison complete ==="
echo "Results in: $testDir/"
echo ""
echo "Summary:"
for i in (seq (count $models))
    set -l label $modelLabels[$i]
    set -l totalTime 0
    set -l totalSize 0
    for qid in $questions
        set -l f "$testDir/$label-$qid.md"
        if test -f "$f"
            set totalSize (math $totalSize + (wc -c < "$f"))
        end
    end
    echo "  $label: total $totalSize bytes across 5 questions"
end
