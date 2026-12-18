# moscow squirrel

a [vodka](https://github.com/skuza-oss/vodka) build for playing the game on linux with proton and an nvidia card, with way fewer gpu hangs.

## what you get

- fixes for the hangs nvidia hits under wine (xid 109 and xid 13), from open vodka prs stacked on v0.7.7. most of them only switch on under wine
- v0.1 ran 3 h 17 min and v0.2 ran 2 h 02 min without a crash on an rtx 5070 (ge-proton11-17, driver 580)
- new in v0.2:
  - less texture thinning late in a session on 12 gb cards
  - harder trimming after big area changes
  - a ray tracing fix for nvidia under wine
  - a fix for brief color flicker on nvidia
  - play logs about 40x shorter, since the RSYNC error that fired every frame now logs once
- new in v0.2.4:
  - a fix for texture slots leaking over a long session
  - gpu crash reports now list what the card was running when it hung
  - three passes that ask the gpu for more work groups than it allows now run in parts
- the 2 gb shader heap vodka asks nvapi for on windows, set through dxvk-nvapi here
- a gtk launcher where you pick your proton and vodka build and tweak graphics before you hit play
- a save backup before every launch, and your last 5 play logs
- a driver watcher that pings your desktop when nvidia memory errors start, so you have time to save. it logs vram per app too

## get it

1. grab the newest `moscow-squirrel-*-linux.tar.gz` from [releases](https://github.com/kasetex/moscow-squirrel/releases) and unpack it into `~/Downloads`
2. install the launcher and point it at your game:
   ```bash
   bash ~/Downloads/vodka-moscow-squirrel/kit/install.sh --game "/path/to/game_scarlett_master.exe"
   ```
3. open "moscow squirrel" from your app menu, then pick ge-proton11-17 and the moscow squirrel build

if run.sh asks for the shader compiler, run `bash ~/Downloads/vodka-moscow-squirrel/linux/setup.sh --install-compiler` once.

nvidia driver 580 with ge-proton11-17 works best for us. 620 and ge-proton11-19 both hung much sooner. you also need `umu-launcher` and `python3-gi`.

## credit

everything here is [vodka](https://github.com/skuza-oss/vodka), by skuza and its contributors. we stacked these open prs on top and added the linux tooling:
[#2424](https://github.com/skuza-oss/vodka/pull/2424) by XmYx (porting larp fixes by ddm-j and vanya890),
[#3517](https://github.com/skuza-oss/vodka/pull/3517) by OpusOfRivia,
[#3277](https://github.com/skuza-oss/vodka/pull/3277) + [#3278](https://github.com/skuza-oss/vodka/pull/3278) by Marukooh,
[#3474](https://github.com/skuza-oss/vodka/pull/3474) by awages2017,
[#3792](https://github.com/skuza-oss/vodka/pull/3792) by JD-Espinoza,
[#3894](https://github.com/skuza-oss/vodka/pull/3894) by subbon (adapting shiroaki193's [#3213](https://github.com/skuza-oss/vodka/pull/3213)),
[#3120](https://github.com/skuza-oss/vodka/pull/3120) by omegalul9,
[#3688](https://github.com/skuza-oss/vodka/pull/3688) by hodenbaer,
[#2777](https://github.com/skuza-oss/vodka/pull/2777) by eth0ws,
[#3999](https://github.com/skuza-oss/vodka/pull/3999) by HombaGay420,
[#3961](https://github.com/skuza-oss/vodka/pull/3961) by Vivi190,
the split from [#2652](https://github.com/skuza-oss/vodka/issues/2652) by CoverRat (group counts by mirjomi),
and the shader heap from [#2769](https://github.com/skuza-oss/vodka/pull/2769) by eth0ws.

unofficial and not affiliated with vodka. gpl-3.0, same as vodka.

what's merged, how, the tests and how to build it are in [moscow-squirrel/README.md](moscow-squirrel/README.md). vodka's own readme and docs are [upstream](https://github.com/skuza-oss/vodka#readme).
