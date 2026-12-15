#!/usr/bin/env fish
# Install project aichat roles into the active aichat roles directory.

set -l scriptDirPath (status dirname)
set -l projectRootPath (realpath "$scriptDirPath/..")
set -l sourceRolesDirPath "$projectRootPath/roles"

set -l aichatConfigDirPath "$HOME/.config/aichat"
if set -q AICHAT_CONFIG_DIR
    set aichatConfigDirPath "$AICHAT_CONFIG_DIR"
end

set -l targetRolesDirPath "$aichatConfigDirPath/roles"
mkdir -p "$targetRolesDirPath"

for roleFilePath in "$sourceRolesDirPath"/*.md
    set -l roleFileName (basename "$roleFilePath")
    set -l targetRolePath "$targetRolesDirPath/$roleFileName"
    # Symlink each role so edits inside the repository take effect immediately.
    ln -sf "$roleFilePath" "$targetRolePath"
    echo "Linked $roleFileName -> $targetRolePath"
end
