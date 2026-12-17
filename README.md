<p align="center"><img src="moscow-squirrel/logo.png" width="260" alt="moscow squirrel: a sugar glider holding a moscow mule"></p>

# moscow squirrel

the game on linux with way fewer gpu hangs. a [vodka](https://github.com/skuza-oss/vodka) build for proton + nvidia.

## what you get on linux

- fixes for the nvidia-under-wine hangs (xid 109 / xid 13), from open vodka prs on top of v0.7.7. most only switch on under wine
- new in v0.2: less texture thinning late in a session on 12 gb cards, extra trimming after big area changes, a ray tracing fix for nvidia under wine, a fix for brief color flicker on nvidia, and play logs with about 40x fewer lines (no more per-frame RSYNC errors)
- 3 h 17 min without a crash on an rtx 5070 (ge-proton11-17, driver 580)
- the 2 gb nvidia shader heap vodka sets through nvapi on windows, handed to dxvk-nvapi here instead
- a gtk launcher: pick your proton and vodka build, change graphics settings, hit play
- save backups before every launch and the last 5 play logs kept
- a driver watcher that pings your desktop when nvidia memory errors start, so you can save before it crashes. it logs vram per app too

## get it

1. grab the newest `moscow-squirrel-*-linux.tar.gz` from [releases](https://github.com/kasetex/moscow-squirrel/releases) and unpack it into `~/Downloads`
2. install the launcher and point it at your game:
   ```bash
   bash ~/Downloads/vodka-moscow-squirrel/kit/install.sh --game "/path/to/game_scarlett_master.exe"
   ```
3. open "moscow squirrel" from your app menu, pick ge-proton11-17 and the moscow squirrel build

if run.sh asks for the shader compiler, run `bash ~/Downloads/vodka-moscow-squirrel/linux/setup.sh --install-compiler` once.

works best on nvidia driver 580 and ge-proton11-17. 620 and ge-proton11-19 both hung much sooner for us. you also need `umu-launcher` and `python3-gi`.

## credit

this is all [vodka](https://github.com/skuza-oss/vodka) by skuza and its contributors. we just stacked some open prs and added linux tooling:
[#2424](https://github.com/skuza-oss/vodka/pull/2424) by XmYx (porting larp fixes by ddm-j and vanya890),
[#3517](https://github.com/skuza-oss/vodka/pull/3517) by OpusOfRivia,
[#3277](https://github.com/skuza-oss/vodka/pull/3277) + [#3278](https://github.com/skuza-oss/vodka/pull/3278) by Marukooh,
[#3474](https://github.com/skuza-oss/vodka/pull/3474) by awages2017,
[#3792](https://github.com/skuza-oss/vodka/pull/3792) by JD-Espinoza,
[#3894](https://github.com/skuza-oss/vodka/pull/3894) by subbon (adapting shiroaki193's [#3213](https://github.com/skuza-oss/vodka/pull/3213)),
[#3120](https://github.com/skuza-oss/vodka/pull/3120) by omegalul9,
[#3688](https://github.com/skuza-oss/vodka/pull/3688) by hodenbaer,
[#2777](https://github.com/skuza-oss/vodka/pull/2777) by eth0ws,
and the shader heap from [#2769](https://github.com/skuza-oss/vodka/pull/2769) by eth0ws.

unofficial, not affiliated with vodka. gpl-3.0, same as vodka.

the nerdy details (what's merged, how, tests, building): [moscow-squirrel/README.md](moscow-squirrel/README.md). vodka's own readme and docs live [upstream](https://github.com/skuza-oss/vodka#readme).
