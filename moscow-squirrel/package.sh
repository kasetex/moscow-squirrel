#!/usr/bin/env bash
# Assemble a runnable MOSCOW SQUIRREL folder from this checkout, laid out like an official
# VODKA release (vodka.exe, linux/, scripts/, licenses/, shader-replace/), for linux/run.sh,
# plus the launcher kit in kit/.
#
#   bash moscow-squirrel/package.sh [DEST]     (default ~/Downloads/vodka-moscow-squirrel)
#
# Build first (see moscow-squirrel/README.md): target/x86_64-pc-windows-msvc/release/vodka.exe
# and target/shader-replace/ must exist. Shaders are picked the way scripts/build-release.ps1
# picks them: every replacement source not listed in RETIRED, plus the Blackwell variant.
# mods/, bindings.ini and d3dcompiler_47.dll are copied from an official VODKA folder if you
# point FROM at one (FROM=~/Downloads/vodka-0.7.6 bash moscow-squirrel/package.sh).
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:-$HOME/Downloads/vodka-moscow-squirrel}
exe=$repo/target/x86_64-pc-windows-msvc/release/vodka.exe
[[ -f $exe ]] || { echo "build vodka.exe first (no $exe)" >&2; exit 1; }
[[ ! -e $dest ]] || { echo "$dest exists: move it away or pick another DEST" >&2; exit 1; }

mkdir -p "$dest"/{linux,scripts,licenses,shader-replace/nvidia-od}
cp "$exe" "$repo"/{LICENSE,README.md,VODKA-README.md,CHANGELOG.md} "$dest/"
cp "$repo"/linux/{run,setup,common}.sh "$repo/linux/README.md" "$dest/linux/"
chmod +x "$dest"/linux/*.sh
cp "$repo/scripts/get-runtimes.ps1" "$dest/scripts/"
cp "$repo/crates/larp-gpu/d3d12ma/LICENSE.txt" "$dest/licenses/D3D12MA-LICENSE.txt"
cp "$repo/crates/larp-gpu/d3d12ma/NOTICES.txt" "$dest/licenses/D3D12MA-NOTICES.txt"
cp "$repo/crates/larp-ultrawide/CREDITS.txt" "$dest/licenses/VI-Ultrawide-CREDITS.txt"

python3 -I - "$repo" "$dest" <<'PY'
import pathlib, re, shutil, sys
repo, dest = map(pathlib.Path, sys.argv[1:])
rs = re.sub(r"(?m)//.*$", "", (repo / "crates/larp-gpu/src/retired_shaders.rs").read_text())
blocks = re.findall(r"(?ms)^[ \t]*const RETIRED:\s*&\[&str\]\s*=\s*&\[(.*?)\];", rs)
assert len(blocks) == 1, "expected one RETIRED list"
retired = set(re.findall(r'"([0-9a-f]{16}\.(?:compute|pixel|vertex|mesh))"', blocks[0]))
out, n = repo / "target/shader-replace", 0
for src in sorted((repo / "shaders/replace").iterdir()):
    if src.suffix not in (".hlsl", ".views", ".interface", ".cbvs", ".srvs", ".tsrvs", ".tuavs"):
        continue
    if src.stem.lower() in retired:
        continue
    name = src.with_suffix(".dxil").name if src.suffix == ".hlsl" else src.name
    built = out / name
    assert built.is_file() and built.stat().st_size >= 32, f"missing shader output {name}: rebuild"
    if src.suffix == ".hlsl":
        assert built.stat().st_mtime >= src.stat().st_mtime, f"stale shader output {name}: rebuild"
    else:
        assert built.read_bytes() == src.read_bytes(), f"shader metadata {name} differs: rebuild"
    shutil.copy2(built, dest / "shader-replace" / name); n += 1
    if name == "191ecaed66eea3b1.compute.dxil":
        od = out / "nvidia-od" / name
        assert od.read_bytes() != built.read_bytes(), "Blackwell variant equals the optimized shader: rebuild"
        shutil.copy2(od, dest / "shader-replace/nvidia-od" / name); n += 1
print(f"{n} shaders ({len(retired)} retired left out)")
PY

if [[ -n ${FROM:-} ]]; then
    for f in mods bindings.ini d3dcompiler_47.dll; do
        [[ -e $FROM/$f ]] && cp -a "$FROM/$f" "$dest/"
    done
fi
mkdir -p "$dest/kit"
cp -r "$repo/moscow-squirrel"/{install.sh,bin,launcher} "$dest/kit/"
git -C "$repo" log -1 --format='Built from %H (%s)' > "$dest/BUILD-NOTE.txt"
echo "ready: $dest"
