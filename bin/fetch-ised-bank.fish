#!/usr/bin/env fish
# Download and extract the official ISED Basic Qualification delimited TXT question bank.

set -l scriptDirPath (status dirname)
source "$scriptDirPath/lib-config.fish"

set -l downloadsPageUrl (readConfigValue source isedDownloadsUrl)
set -l rawDirPath (readConfigValue source rawDirPath)
mkdir -p "$rawDirPath"

argparse 'z/zip=' -- $argv
or exit 1

set -l archiveFilePath "$rawDirPath/ised-basic-delimited.zip"

if set -q _flag_zip
    # Copy a manually downloaded ZIP archive into data/raw when provided.
    cp "$_flag_zip" "$archiveFilePath"
    echo "Copied local archive to $archiveFilePath"
else
    echo "Inspecting ISED downloads page: $downloadsPageUrl"
    set -l htmlBody (curl -fsSL "$downloadsPageUrl")
    if test $status -ne 0
        echo "Failed to fetch ISED downloads page." >&2
        exit 1
    end

    # Locate the Basic Qualification delimited ZIP link dynamically so date updates do not break fetching.
    set -l matchedLink (printf "%s
" $htmlBody | grep -iEo 'href="[^"]*(amat_basic|basic)[^"]*\.zip"' | head -n 1 | sed -E 's/^href="|"$//g')

    if test -z "$matchedLink"
        echo "Could not auto-detect the Basic delimited ZIP URL from the ISED downloads page." >&2
        echo "Download it manually from $downloadsPageUrl and run:" >&2
        echo "  ./bin/fetch-ised-bank.fish --zip /path/to/downloaded.zip" >&2
        exit 1
    end

    set -l downloadUrl "$matchedLink"
    if string match -qr '^/' -- "$matchedLink"
        set downloadUrl "https://ised-isde.canada.ca$matchedLink"
    end

    echo "Downloading $downloadUrl ..."
    curl -fsSL "$downloadUrl" -o "$archiveFilePath"
    or begin
        echo "Download failed for $downloadUrl" >&2
        exit 1
    end
end

echo "Extracting archive into $rawDirPath ..."
unzip -o "$archiveFilePath" -d "$rawDirPath"

set -l extractedTxtFiles (find "$rawDirPath" -maxdepth 2 -type f -iname '*.txt' | sort)
if test (count $extractedTxtFiles) -eq 0
    echo "No .txt file found inside $archiveFilePath" >&2
    exit 1
end

set -l primaryTxtPath $extractedTxtFiles[1]
echo "Extracted bank file: $primaryTxtPath"
echo "Previewing first 2 lines for delimiter inspection:"
head -n 2 "$primaryTxtPath"
