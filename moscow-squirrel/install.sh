#!/usr/bin/env bash
# Install the MOSCOW SQUIRREL launcher kit for the current user:
#   ~/.local/bin/vodka-gta, ~/.local/bin/vodka-driver-watch
#   ~/.local/share/vodka-gta-launcher/launcher.py (+ icon) and a desktop entry "moscow squirrel"
#
#   bash moscow-squirrel/install.sh [--game /path/to/game_scarlett_master.exe]
#
# Files that already exist and differ are kept as <name>.bak-<time> first.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
stamp=$(date +%Y%m%d-%H%M%S)
game=
while (( $# )); do
    case $1 in
        --game) game=${2:?--game needs a path}; shift 2 ;;
        -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

put() {   # put SRC DEST MODE
    local src=$1 dest=$2 mode=$3
    mkdir -p "$(dirname "$dest")"
    if [[ -e $dest ]] && ! cmp -s "$src" "$dest"; then
        cp -a "$dest" "$dest.bak-$stamp"
        echo "kept the old $dest as $dest.bak-$stamp"
    fi
    install -m "$mode" "$src" "$dest"
    echo "installed $dest"
}

put "$here/bin/vodka-gta" "$HOME/.local/bin/vodka-gta" 755
put "$here/bin/vodka-driver-watch" "$HOME/.local/bin/vodka-driver-watch" 755
put "$here/launcher/launcher.py" "$HOME/.local/share/vodka-gta-launcher/launcher.py" 755
put "$here/launcher/icon-256.png" "$HOME/.local/share/icons/hicolor/256x256/apps/vodka-gta.png" 644

desktop="$HOME/.local/share/applications/vodka-gta-launcher.desktop"
tmp=$(mktemp)
cat > "$tmp" <<EOF
[Desktop Entry]
Type=Application
Name=moscow squirrel
Comment=The game through VODKA on Linux
Exec=python3 $HOME/.local/share/vodka-gta-launcher/launcher.py
Icon=vodka-gta
Terminal=false
Categories=Game;
StartupWMClass=vodka-gta-launcher
EOF
put "$tmp" "$desktop" 644
rm -f "$tmp"
gtk-update-icon-cache -q "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

if [[ -n $game ]]; then
    [[ -f $game ]] || { echo "no file at $game" >&2; exit 1; }
    mkdir -p "$HOME/.config/vodka-gta"
    printf 'GAME=%s\n' "$game" > "$HOME/.config/vodka-gta/game.env"
    echo "game path saved in ~/.config/vodka-gta/game.env"
elif [[ ! -f $HOME/.config/vodka-gta/game.env ]]; then
    echo "next: run again with --game /path/to/game_scarlett_master.exe (or write GAME=... to ~/.config/vodka-gta/game.env)"
fi
