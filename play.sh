#!/usr/bin/env bash
# Builds and runs Sigilwoven from source. Downloads Godot .NET and the .NET 9 SDK
# into ~/.cache/sigilwoven on first launch; nothing is installed system-wide.
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/sigilwoven"
version="4.7.2-stable"
name="Godot_v${version}_mono_linux_x86_64"
godot="$cache/$name/Godot_v${version}_mono_linux.x86_64"
mkdir -p "$cache"

for tool in curl unzip; do
    command -v "$tool" >/dev/null || { echo "Missing: $tool (Arch: sudo pacman -S $tool)"; exit 1; }
done

if ! { command -v dotnet >/dev/null && dotnet --list-sdks | grep -q '^9\.'; }; then
    if [ ! -x "$cache/dotnet/dotnet" ]; then
        echo "Downloading .NET 9 SDK..."
        curl -fsSL https://builds.dotnet.microsoft.com/dotnet/scripts/v1/dotnet-install.sh -o "$cache/dotnet-install.sh"
        bash "$cache/dotnet-install.sh" --channel 9.0 --install-dir "$cache/dotnet"
    fi
    export DOTNET_ROOT="$cache/dotnet"
    export PATH="$DOTNET_ROOT:$PATH"
fi

if [ ! -x "$godot" ]; then
    echo "Downloading Godot ${version} .NET..."
    curl -fL "https://github.com/godotengine/godot/releases/download/${version}/${name}.zip" -o "$cache/godot.zip"
    unzip -q -o "$cache/godot.zip" -d "$cache"
    rm "$cache/godot.zip"
fi

cd "$root"
dotnet build
"$godot" --headless --path "$root" --import
exec "$godot" --path "$root" "$@"
