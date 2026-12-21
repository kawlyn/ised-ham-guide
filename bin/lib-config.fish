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

    # Models sometimes emit variant key names (Id vs questionId, snake_case vs camelCase).
    # Build a list of acceptable key variants and match case-insensitively.
    set -l keyVariants $keyName
    switch $keyName
        case questionId
            set keyVariants $keyName Id question_id
        case needsDiagram
            set keyVariants $keyName needs_diagram
        case diagramSpec
            set keyVariants $keyName diagram_spec
    end

    # Extract a top-level TOML scalar value from a review verdict file.
    # Match any variant case-insensitively.
    set -l rawValue (awk -v variants="$(string join ' ' $keyVariants)" '
        BEGIN {
            count = split(variants, keys, " ")
            for (i = 1; i <= count; i++) keys[i] = tolower(keys[i])
        }
        {
            line = tolower($0)
            for (i = 1; i <= count; i++) {
                if (line ~ "^[[:space:]]*" keys[i] "[[:space:]]*=") {
                    sub(/^[^=]*=[[:space:]]*/, "", $0)
                    sub(/[[:space:]]*#.*$/, "", $0)
                    gsub(/^[[:space:]]*"|"[[:space:]]*$/, "", $0)
                    gsub(/^[[:space:]]+|[[:space:]]+$/, "", $0)
                    print $0
                    exit
                }
            }
        }
    ' "$tomlFilePath")

    echo "$rawValue"
end
