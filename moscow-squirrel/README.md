<p align="center"><img src="logo.png" width="320" alt="MOSCOW SQUIRREL: a sugar glider holding a Moscow mule"></p>

# MOSCOW SQUIRREL

A personal build of [VODKA](https://github.com/skuza-oss/vodka) v0.7.7 for **Linux, Proton and NVIDIA**,
with four open VODKA pull requests merged in that go after the NVIDIA-under-Wine GPU hangs
(`Xid 109 CTX SWITCH TIMEOUT`, `Xid 13`), plus a small GTK launcher kit for running it.

It's unofficial and not affiliated with the VODKA project. Everything clever in here is
other people's work, credited below; this fork just stacks it together and writes down how.
Same license as VODKA: GPL-3.0 ([LICENSE](../LICENSE)).

## What's in the build

Branch [`moscow-squirrel`](https://github.com/kasetex/moscow-squirrel/tree/moscow-squirrel) is tag `v0.7.7` plus:

| PR | By | What it does | Off switch |
| --- | --- | --- | --- |
| [#2424](https://github.com/skuza-oss/vodka/pull/2424) | XmYx (porting larp work by ddm-j and vanya890) | **Views before readers**: a texture's shader view is made ahead, and a title slot whose view is younger than a running GPU submission waits for it. Plus barriers that name the acceleration-structure copy stage around RT structure copies (NVIDIA MMU faults while compacting). Both Wine only. | `LARP_VIEW_AGE=0` |
| [#3517](https://github.com/skuza-oss/vodka/pull/3517) | OpusOfRivia | A full barrier every 64 compute dispatches in a list on NVIDIA under Wine (`Xid 13 SKEDCHECK36`). | `LARP_COMPUTE_RUN=0` |
| [#3278](https://github.com/skuza-oss/vodka/pull/3278) + [#3277](https://github.com/skuza-oss/vodka/pull/3277) | Marukooh | Caps the card budget at the device's real free memory (NVML, through Proton's `nvml.dll`), and frees empty D3D12MA heap blocks when the card is near its budget (vkd3d never reports going over, so D3D12MA never freed them). | n/a |
| [#3474](https://github.com/skuza-oss/vodka/pull/3474) | awages2017 (port of larp #5573) | Keeps reset command allocators affine to their thread, and retires ones reset too many times. | `LARP_ALLOCATOR_RESETS=0` |

The shader-heap half of [#2769](https://github.com/skuza-oss/vodka/pull/2769) (eth0ws) isn't
compiled in. The bundled `vodka-gta` sets it as an environment variable instead:
`DXVK_NVAPI_DRS_SETTINGS=0x1ABC0F=0x80000000` (a 2 GB driver shader heap, which VODKA sets itself
through NVAPI on Windows). Set `DXVK_NVAPI_DRS_SETTINGS=` (empty) to turn it off.

### Merge notes

All four were written against v0.7.6 or earlier. #3517 and #3474 merged cleanly. The other two needed hands:

- **#2424 vs v0.7.7's batched texture-view remakes** (`descriptor/host.rs`, `texevents.rs`).
  `make_event_found` takes both v0.7.7's batch SRV cache and #2424's `judged` flag. The view-age
  note is taken after the view is in the slot, whether it was made directly or copied from the
  batch's scratch heap. `hold()` keeps #2424's make-the-view-ahead step before v0.7.7's
  skip-aware registry lookup.
- **#3278 vs v0.7.7's copy placement rewrite** (`cardmem.rs`). v0.7.7 replaced
  `placement_room_since` with `Look::room` / `copy_placement_cap`. #3278's one change there
  (size placement from the system budget, not the NVML-capped one) is carried into `Look::room`,
  and the test line naming the removed function is dropped.
- **v0.7.7's vendor-policy test** wants every Wine/NVIDIA check to go through `crate::vendor`.
  #3517 and #2424 predate that rule, so their checks are allow-listed in the test rather than
  rewired, to keep the runtime behavior the PRs were tested with.

### Tests

`larp-gpu` unit tests, cross-compiled and run under GE-Proton11-19's Wine:

- With `LARP_VIEW_AGE=0`: **1500 passed, 2 failed**. The 2 failures
  (`dlss::nr::tests::the_passes_compile`, `watch::...veh_unaliased_writes_do_not_race`) fail the
  same way on plain v0.7.7 under Wine.
- With #2424's hold on (the Wine default), one more test fails:
  `showed_same_with_matching_key_returns_unchanged_without_rotating_or_remaking` expects a
  forced refresh to remake the slot, and #2424 holds it because its view is still young. That's
  the behavior #2424 exists for, so it's expected.

## How it's been doing

Tested setup: RTX 5070 12 GB (Blackwell), `nvidia-driver-580-open` 580.196.07, Linux Mint
(Cinnamon, X11), kernel 7.0, GE-Proton11-17 / 11-19, GTA VI Xbox build 1.0.2.1, Series S profile,
DLSS balanced with DLSS frame generation 2x.

- The same four PRs on **v0.7.6** ran a **2 h 07 min session with no crash** (average 47 fps),
  surviving a moment at 11.76 GB of VRAM with `NV_ERR_NO_MEMORY` lines in the kernel log. An
  earlier session on that build still hit an `Xid 109` after 42 min, so this is better, not fixed.
- The **v0.7.7** build in this branch is built and unit-tested but hasn't had a long play
  session yet. This section gets updated when it does.

On driver 620.x the hangs came much sooner, matching
[#1050](https://github.com/skuza-oss/vodka/issues/1050): stay on 580 if you can.

## Building it (from Linux)

You need the toolchain `linux/build.sh` checks for: `rustup`, `cargo`, `cargo-xwin`, `clang-cl`,
`llvm-lib`, `lld-link` and a Linux `dxc` (the DirectX shader compiler). Then, from the repo root:

```bash
DXC=/path/to/dxc XWIN_ACCEPT_LICENSE=1 bash linux/build.sh
```

(`XWIN_ACCEPT_LICENSE=1` accepts Microsoft's CRT/SDK license that `cargo-xwin` downloads. Read it first.)
That takes a few minutes and leaves `target/x86_64-pc-windows-msvc/release/vodka.exe` and
`target/shader-replace/`. Then lay it out like a release folder:

```bash
bash moscow-squirrel/package.sh
```

It writes `~/Downloads/vodka-moscow-squirrel`. Point `FROM` at an official VODKA folder to bring
over its `mods/`, `bindings.ini` and `d3dcompiler_47.dll`:

```bash
FROM=~/Downloads/vodka-0.7.6 bash moscow-squirrel/package.sh
```

The first launch on a v0.7.7 build rebuilds shaders once, so the first start is slower.

## The launcher kit

`moscow-squirrel/` also has the launcher this build was played with:

- **`bin/vodka-gta`**: starts the game through the build's `linux/run.sh` with umu/Proton. Before
  each launch it backs up saves (keeps 10) and rotates `play.log` (keeps 5). It also sets the
  NVIDIA/Linux tuning: the #2769 shader heap, async compute off (`LARP_ASYNC_COMPUTE=1` brings it
  back), Streamline/DLSS paths, and vkd3d device-fault plus DRED crash diagnostics (`VODKA_DIAG=0`
  turns those off).
- **`bin/vodka-driver-watch`**: runs next to the game. It warns on the desktop when NVIDIA driver
  memory errors start ([#1203](https://github.com/skuza-oss/vodka/issues/1203)) so there's time
  to save, and logs VRAM per app every 10 s. Afterwards, `vodka-driver-watch --vram` summarizes
  a session's VRAM and `--report` counts driver errors per boot.
- **`launcher/launcher.py`**: a GTK 3 window with these controls:
  - Play / Stop buttons
  - pickers for the Proton version (GE-Proton 11-17+, skipping the broken 11-18, or Proton Experimental) and the vodka build (any `~/Downloads/vodka-*` folder)
  - console profile, frame cap and vsync
  - an optional trainer hook (`~/.local/bin/vodka-trainer`, bring your own)
  - the common `settings.ini` graphics options, edited in place like the in-game F10 menu does

Install it for your user (the old files get backed up if they're different):

```bash
bash moscow-squirrel/install.sh --game "/path/to/GTA VI/game_scarlett_master.exe"
```

That adds `vodka-gta` and `vodka-driver-watch` to `~/.local/bin` and a "GTA VI" app entry with
the squirrel icon. Needs `python3-gi` (GTK 3), `umu-launcher` / Proton as VODKA's
[Linux guide](../linux/README.md) describes, and `nvidia-smi` for the VRAM log.
