# moscow squirrel: the nerdy details

v0.2.4 is vodka v0.7.7 plus twelve open vodka prs and one fix from a vodka issue, built on linux. vodka's docs, ci and windows launcher aren't in this repo, they're [upstream](https://github.com/skuza-oss/vodka). back to the [main readme](../README.md).

## what's merged

| pr | by | what it does | turn it off |
| --- | --- | --- | --- |
| [#2424](https://github.com/skuza-oss/vodka/pull/2424) | XmYx, porting ddm-j and vanya890 | makes a texture's view ahead of time and holds a slot until its view is older than the work already on the gpu. also adds barriers around rt structure copies. wine only | `LARP_VIEW_AGE=0` |
| [#3517](https://github.com/skuza-oss/vodka/pull/3517) | OpusOfRivia | a full barrier every 64 compute dispatches, nvidia + wine only | `LARP_COMPUTE_RUN=0` |
| [#3277](https://github.com/skuza-oss/vodka/pull/3277) + [#3278](https://github.com/skuza-oss/vodka/pull/3278) | Marukooh | frees empty heap blocks near the vram budget, and caps the budget at the card's real free memory through nvml | none |
| [#3474](https://github.com/skuza-oss/vodka/pull/3474) | awages2017, porting larp #5573 | keeps command allocators on their own thread and retires worn-out ones | `LARP_ALLOCATOR_RESETS=0` |
| [#3792](https://github.com/skuza-oss/vodka/pull/3792) (new in v0.2) | JD-Espinoza | treats cards with a budget under 12 gb as tight (it was 10), thins only the farthest textures when the card is just past its target, and waits ~1 s before each pressure step instead of 8 frames | none |
| [#3894](https://github.com/skuza-oss/vodka/pull/3894) (new in v0.2) | subbon, adapting shiroaki193's #3213 | keeps promoted constant buffer rows dynamic so the nvidia driver can't read stale values mid-draw (brief color flicker) | none |
| [#3120](https://github.com/skuza-oss/vodka/pull/3120) (new in v0.2) | omegalul9 | on nvidia under wine, rebuilds a ray tracing structure instead of refitting it when its triangle indices may have changed, which vulkan doesn't allow. refits still happen when the uploads provably match | none |
| [#3688](https://github.com/skuza-oss/vodka/pull/3688) (new in v0.2) | hodenbaer | after 128 mb of textures unload within 16 frames near the vram target, trims unused mip textures harder for up to 30 frames | none |
| [#2777](https://github.com/skuza-oss/vodka/pull/2777) (new in v0.2) | eth0ws | logs streamline's `setDynamicMFGParams failed` once under wine instead of every frame. it was 98% of a 3 h play log | none |
| [#3999](https://github.com/skuza-oss/vodka/pull/3999) (new in v0.2.4) | HombaGay420 | stops the raw srv cache from leaking dynamic descriptor slots ([#3971](https://github.com/skuza-oss/vodka/issues/3971)) | none |
| [#3961](https://github.com/skuza-oss/vodka/pull/3961) (new in v0.2.4) | Vivi190 | when the device is found removed outside a submission, still reports dred data and the work in flight | none |
| [#2652](https://github.com/skuza-oss/vodka/issues/2652) split (new in v0.2.4) | CoverRat, group counts by mirjomi | runs three indirect passes through the existing split. one asks for 65,536 groups at any size, one over d3d12's limit, and two go over it at big render sizes | none |

the nvml cap from #3278 needs `nvml.dll`. ge-proton ships one (wine-nvml), but the kit starts vodka with proton's `runinprefix`, which skips the setup that puts it on `WINEDLLPATH`, so it failed with error 126. `bin/vodka-gta` can add that path itself, but only if you set `PROTON_NVIDIA_NVML=1`. we tried it and it made things worse. under vkd3d, vodka only counts its own allocations as used, so the driver's ~900 MB on top shrinks the ceiling, and the 800 mb reserve comes off after that. the game sat at "card full" pressure with 1.2 gb still free and hung (xid 109) 15 min in. so it's off by default, and only the heap-block part of #3277 does anything.

the 2 gb shader heap from [#2769](https://github.com/skuza-oss/vodka/pull/2769) (eth0ws) lives in the launcher kit as `DXVK_NVAPI_DRS_SETTINGS=0x1ABC0F=0x80000000`. set it to empty to turn it off.

## merge notes

most prs target v0.7.6 or an older main, and three of them needed hand merging:

- #2424: v0.7.7 batches texture view remakes, so the merged `make_event_found` takes both the batch cache and #2424's `judged` flag. it notes the view's age once the view lands, whether it was made directly or copied from the batch scratch
- #3278: v0.7.7 moved copy placement into `Look::room`, so #3278's change (size placement from the system budget, not the capped one) moved there too
- #3792: #3278 added a near-budget tier (level 4) and a card-full tier (level 5) to the pressure code. both stay, with #3792's new values below them. #3277's near-budget test hard-coded the old level 2, so it now uses `CARD_OVER_MOST`

v0.7.7's vendor policy test wants wine and nvidia checks to go through `crate::vendor`. #3517, #2424 and #2777 predate that rule, so their checks are allow-listed instead of rewired.

#2777, #3120 and #3688 went in as their net pr diffs, one commit each under the pr author's name.

## tests

unit tests under ge-proton11-17's wine, with `LARP_VIEW_AGE=0`: `larp-gpu` 1511 pass and 2 fail, `larp-shader` 291 pass. those 2 fail on plain v0.7.7 under wine too. with #2424's hold on, one more test fails because it expects no hold.

## how it's played

rtx 5070 12 gb, driver 580.196.07 (open), linux mint x11, series s profile, dlss balanced + frame gen 2x:

| build | proton | result |
| --- | --- | --- |
| same prs on v0.7.6 | ge-proton11-17 | 42 min then a hang, then 2 h 07 min clean |
| v0.1 | ge-proton11-19 | hung at 24 min, then at 3 min |
| v0.1 | ge-proton11-17 | 3 h 17 min clean, no driver warnings |
| v0.2 | ge-proton11-17 | 2 h 02 min clean, no driver warnings, 6,715 log lines |
| v0.2 + nvml | ge-proton11-17 | hung at 15 min (xid 109) after minutes at max pressure |
| v0.2.1 | ge-proton11-17 | two xid 109 hangs and a game crash in one afternoon, then two 40 min runs |
| v0.2.3 (v0.2.1 + #3999 + #3961) | ge-proton11-17 | hung at 2 min (xid 109) on its first launch |
| v0.2.4 | ge-proton11-17 | 1 h 11 min, the smoothest run yet, then a hang (xid 109) |

every hang was the same xid 109 (`CTX SWITCH TIMEOUT`) with plenty of vram free, so we blame ge-proton11-19 for those. driver 620 hung much sooner too, like [vodka #1050](https://github.com/skuza-oss/vodka/issues/1050).

## building it yourself

you need what `linux/build.sh` checks for: `rustup`, `cargo`, `cargo-xwin`, `clang-cl`, `llvm-lib`, `lld-link` and a linux `dxc`. then from the repo root:

```bash
DXC=/path/to/dxc XWIN_ACCEPT_LICENSE=1 bash linux/build.sh
bash moscow-squirrel/package.sh
```

`XWIN_ACCEPT_LICENSE=1` accepts microsoft's crt/sdk license for the files `cargo-xwin` downloads, so read that license first. `package.sh` lays the build out like a release in `~/Downloads/vodka-moscow-squirrel`, with the launcher kit in `kit/`. the first launch of a v0.7.7 build rebuilds shaders once.

## the launcher kit

- `bin/vodka-gta` runs the game through `linux/run.sh`. it backs up saves first, keeps 5 play logs, sets the shader heap, turns async compute off (`LARP_ASYNC_COMPUTE=1` brings it back), turns on crash diagnostics (`VODKA_DIAG=0` turns them off), and can put ge-proton's wine-nvml on the dll path (`PROTON_NVIDIA_NVML=1`, off by default)
- `bin/vodka-driver-watch` warns on the desktop when nvidia memory errors start ([vodka #1203](https://github.com/skuza-oss/vodka/issues/1203)) and logs vram every 10 s. `--vram` sums up a session, `--report` counts driver errors per boot
- `launcher/launcher.py` is a gtk 3 window for proton and build picks, console profile, frame cap, vsync, an optional trainer hook (`~/.local/bin/vodka-trainer`) and the common `settings.ini` options
- `install.sh --game /path/to/game_scarlett_master.exe` puts all of that in `~/.local` with a "moscow squirrel" app entry. old files that differ get a `.bak` copy first
