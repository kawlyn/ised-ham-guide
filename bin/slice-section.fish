#!/usr/bin/env fish
# Slice one ISED section (for example B-001) from the delimited TXT bank into per-question seed files.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

if test (count $argv) -lt 1
    echo "Usage: ./bin/slice-section.fish <sectionPrefix> [bankFilePath]" >&2
    echo "Example: ./bin/slice-section.fish B-001" >&2
    exit 1
end

set -l sectionPrefix $argv[1]
set -l rawDirPath (readConfigValue source rawDirPath)
set -l seedsDirPath (readConfigValue source seedsDirPath)
set -l sectionTitle (readConfigValue sections "$sectionPrefix")

set -l bankFilePath ""
if test (count $argv) -ge 2
    set bankFilePath $argv[2]
else
    set -l detectedFiles (find "$rawDirPath" -maxdepth 2 -type f -iname '*.txt' | sort)
    if test (count $detectedFiles) -eq 0
        echo "No extracted .txt question bank found in $rawDirPath. Run ./bin/fetch-ised-bank.fish first." >&2
        exit 1
    end
    set bankFilePath $detectedFiles[1]
end

set -l sectionSeedDirPath "$seedsDirPath/$sectionPrefix"
mkdir -p "$sectionSeedDirPath"

# Detect semicolon vs pipe delimiter from the first matching question line.
set -l sampleLine (grep -m 1 "^$sectionPrefix" "$bankFilePath")
if test -z "$sampleLine"
    echo "No questions matching prefix '$sectionPrefix' found in $bankFilePath" >&2
    exit 1
end

set -l fieldDelimiter ";"
if not string match -q '*;*' -- "$sampleLine"
    if string match -q '*|*' -- "$sampleLine"
        set fieldDelimiter "|"
    end
end

set -l writtenCount 0
for rawLine in (grep "^$sectionPrefix" "$bankFilePath")
    set -l cleanLine (string replace -ra '\r$' '' -- "$rawLine")
    set -l fields (string split "$fieldDelimiter" -- "$cleanLine")

    if test (count $fields) -lt 6
        echo "Skipping malformed line with fewer than 6 columns: $cleanLine" >&2
        continue
    end

    # Unpack ISED delimited columns into named camelCase variables before formatting.
    set -l questionId (string trim -- $fields[1])
    set -l questionTextEn (string trim -- $fields[2])
    set -l correctAnswerEn (string trim -- $fields[3])
    set -l wrongAnswerOneEn (string trim -- $fields[4])
    set -l wrongAnswerTwoEn (string trim -- $fields[5])
    set -l wrongAnswerThreeEn (string trim -- $fields[6])

    set -l seedFilePath "$sectionSeedDirPath/$questionId.txt"
    printf "QUESTION_ID: %s
SECTION: %s (%s)
QUESTION: %s
CORRECT_ANSWER: %s
WRONG_OPTION_1: %s
WRONG_OPTION_2: %s
WRONG_OPTION_3: %s
"         "$questionId" "$sectionPrefix" "$sectionTitle" "$questionTextEn"         "$correctAnswerEn" "$wrongAnswerOneEn" "$wrongAnswerTwoEn" "$wrongAnswerThreeEn"         > "$seedFilePath"

    set writtenCount (math $writtenCount + 1)
end

echo "Wrote $writtenCount question seeds into $sectionSeedDirPath (delimiter: '$fieldDelimiter')"
