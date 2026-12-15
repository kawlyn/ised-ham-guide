# Shared configuration reader for ised-ham-guide scripts.
# Source this file from scripts inside bin/.

function readConfigValue --argument-names sectionName keyName
    set -l scriptDirPath (status dirname)
    set -l configFilePath "$scriptDirPath/../config.toml"

    if not test -f "$configFilePath"
        echo "Missing config file: $configFilePath" >&2
        return 1
    end

    # Parse a single key inside a specific TOML section without external Python tools.
    set -l rawValue (awk -v targetSection="[$sectionName]" -v targetKey="$keyName" '
        BEGIN { inSection = 0 }
        /^[[:space:]]*\[/ {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", $0)
            inSection = ($0 == targetSection)
            next
        }
        inSection && $0 ~ "^[[:space:]]*" targetKey "[[:space:]]*=" {
            sub(/^[^=]*=[[:space:]]*/, "", $0)
            sub(/[[:space:]]*#.*$/, "", $0)
            gsub(/^[[:space:]]*"|"[[:space:]]*$/, "", $0)
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", $0)
            print $0
            exit
        }
    ' "$configFilePath")

    echo "$rawValue"
end

function readTomlKey --argument-names tomlFilePath keyName
    if not test -f "$tomlFilePath"
        return 1
    end

    # Extract a top-level TOML scalar value from a review verdict file.
    set -l rawValue (awk -v targetKey="$keyName" '
        $0 ~ "^[[:space:]]*" targetKey "[[:space:]]*=" {
            sub(/^[^=]*=[[:space:]]*/, "", $0)
            sub(/[[:space:]]*#.*$/, "", $0)
            gsub(/^[[:space:]]*"|"[[:space:]]*$/, "", $0)
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", $0)
            print $0
            exit
        }
    ' "$tomlFilePath")

    echo "$rawValue"
end
