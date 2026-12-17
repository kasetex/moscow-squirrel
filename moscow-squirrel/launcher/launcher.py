#!/usr/bin/env python3
"""moscow squirrel launcher (VODKA on Linux): start the game and an optional trainer,
and edit common settings.

Launch options are kept in ~/.config/vodka-gta/launcher.json and passed to
~/.local/bin/vodka-gta as environment variables. Graphics options are edited in
place in VODKA's settings.ini (comments kept), the same file the F10 menu writes.
"""
import json
import os
import re
import shlex
import signal
import subprocess
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

APP_ID = "local.vodka.GtaLauncher"
HOME = Path.home()
BIN = HOME / ".local/bin"
GAME_CMD = BIN / "vodka-gta"
TRAINER_CMD = BIN / "vodka-trainer"
VODKA_DATA = HOME / ".local/share/vodka"
SETTINGS_INI = VODKA_DATA / "data/7952987A/settings.ini"
PLAY_LOG = VODKA_DATA / "play.log"
BACKUPS = VODKA_DATA / "save-backups"
CONFIG = HOME / ".config/vodka-gta/launcher.json"

DEFAULTS = {
    "console": "series-s",
    "frame_rate": "60",
    "no_tearing": True,
    "extra_args": "",
    "auto_trainer": False,
    "diagnostics": True,
    "vodka_build": "vodka-moscow-squirrel",
}

# settings.ini keys shown in the app, by section. Keys missing from the file are skipped.
INI_GROUPS = [
    ("Picture", [
        "resolution", "upscaler", "upscaler_mode", "upscaler_sharpening",
        "frame_generation", "frame_generator", "reflex", "exposure",
        "motion_blur", "first_person",
    ]),
    ("Quality", [
        "texture_detail", "reflection_quality", "directional_shadow_quality",
        "global_illumination_quality", "lighting_quality", "volumetrics_quality",
        "water_quality", "particle_quality",
    ]),
]


# ---------------------------------------------------------------- settings.ini

KEY_RE = re.compile(r"^(\s*)([A-Za-z0-9_]+)(\s*=\s*)(.*?)(\s*)$")
VALUES_RE = re.compile(r"^;\s*Values:\s*(.*?)\.(?:\s|$)")


def parse_values(text):
    out = []
    for tok in (t.strip() for t in text.split(",")):
        tok = re.sub(r"\s*\(.*\)$", "", tok)  # "default (off)" -> "default"
        m = re.fullmatch(r"(-?\d+) to (-?\d+)", tok)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if hi - lo <= 64:
                out.extend(str(i) for i in range(lo, hi + 1))
                continue
        if tok and tok not in out:
            out.append(tok)
    return out


def read_ini(path):
    """Return {key: {value, choices, label, help}} for keys with a Values: comment."""
    info = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return info
    desc, values = None, None
    for line in lines:
        s = line.strip()
        if s.startswith(";"):
            m = VALUES_RE.match(s)
            if m:
                values = parse_values(m.group(1))
            elif values is None:
                desc = s.lstrip("; ").strip()
            continue
        m = KEY_RE.match(line)
        if m and values:
            label, _, rest = (desc or m.group(2)).partition(". ")
            info[m.group(2)] = {
                "value": m.group(4),
                "choices": values,
                "label": label.rstrip("."),
                "help": (desc or "") + "\nValid: " + ", ".join(values),
            }
        if not s.startswith(";"):
            desc, values = None, None
    return info


def write_ini_value(path, key, value):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = KEY_RE.match(line.rstrip("\r\n"))
        if m and m.group(2) == key:
            eol = line[len(line.rstrip("\r\n")):]
            lines[i] = f"{m.group(1)}{key}{m.group(3)}{value}{eol}"
            break
    else:
        return False
    tmp = path.with_suffix(".ini.tmp")
    tmp.write_text("".join(lines), encoding="utf-8")
    os.replace(tmp, path)
    return True


# ---------------------------------------------------------------- helpers

def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG.read_text()))
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2) + "\n")
    os.replace(tmp, CONFIG)


# ---------------------------------------------------------------- Proton choice
# Saved in proton.env, read by both vodka-gta and vodka-trainer so they always match.
PROTON_ENV = HOME / ".config/vodka-gta/proton.env"
EXPERIMENTAL = next((p for p in (HOME / ".steam/debian-installation/steamapps/common/Proton - Experimental",
                                 HOME / ".local/share/Steam/steamapps/common/Proton - Experimental")
                     if p.is_dir()), HOME / ".steam/debian-installation/steamapps/common/Proton - Experimental")
COMPAT_DIRS = [HOME / ".steam/debian-installation/compatibilitytools.d",
               HOME / ".local/share/Steam/compatibilitytools.d"]
# GE-Proton11-7 crashed at startup with VODKA; vodka's guide reports 11-17 working.
MIN_GE = (11, 17)
# GE-Proton11-18 shipped without some of its patches (its own notes say "bugged, do not use").
SKIP_GE = {"GE-Proton11-18"}


def proton_choices():
    """[(label, proton_path, prefix)], newest GE first, Experimental last."""
    found = {}
    for d in COMPAT_DIRS:
        for p in d.glob("GE-Proton*"):
            ver = p / "version"
            if not (p / "proton").is_file() or not ver.is_file():
                continue
            name = ver.read_text().split()[-1]
            m = re.fullmatch(r"GE-Proton(\d+)-(\d+)", name)
            if (m and (int(m.group(1)), int(m.group(2))) >= MIN_GE and name not in found
                    and name not in SKIP_GE):
                found[name] = p
    key = lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)]
    out = [(n, str(found[n]), str(VODKA_DATA / "proton-ge"))
           for n in sorted(found, key=key, reverse=True)]
    if (EXPERIMENTAL / "proton").is_file():
        out.append(("Proton Experimental", str(EXPERIMENTAL), str(VODKA_DATA / "proton")))
    return out


def current_proton():
    try:
        for line in PROTON_ENV.read_text().splitlines():
            k, _, v = line.partition("=")
            if k == "PROTONPATH":
                return v
    except OSError:
        pass
    return str(EXPERIMENTAL)


def save_proton(path, prefix):
    PROTON_ENV.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROTON_ENV.with_suffix(".tmp")
    tmp.write_text(f"PROTONPATH={path}\nWINEPREFIX={prefix}\n")
    os.replace(tmp, PROTON_ENV)


# ---------------------------------------------------------------- vodka build choice
# Folders in ~/Downloads, passed to vodka-gta as VODKA_DIR. Labels for the known ones;
# any other vodka-* folder with a vodka.exe is listed by its folder name.
DOWNLOADS = HOME / "Downloads"
BUILD_LABELS = {
    "vodka-moscow-squirrel": "moscow squirrel v0.2 (0.7.7 + #2424 #3517 #3278 #3474 #3792 #3894)",
    "vodka-0.7.6": "0.7.6 (official)",
}


def build_choices():
    """[(label, folder name)], the known builds first in BUILD_LABELS order."""
    found = [p.name for p in DOWNLOADS.glob("vodka-*")
             if (p / "vodka.exe").is_file() and (p / "linux/run.sh").is_file()]
    known = [n for n in BUILD_LABELS if n in found]
    others = sorted((n for n in found if n not in BUILD_LABELS), reverse=True)
    return [(BUILD_LABELS.get(n, n), n) for n in known + others]


def running(pattern):
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return [int(p) for p in r.stdout.split() if int(p) != os.getpid()]


GAME_PATTERN = r"vodka\.exe run"
TRAINER_PATTERN = r"gta6master(-cli)?\.exe"


def open_path(path):
    Gio.AppInfo.launch_default_for_uri(Path(path).as_uri(), None)


# ---------------------------------------------------------------- UI

class LauncherWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="moscow squirrel")
        self.set_icon_name("vodka-gta")
        self.set_default_size(560, 720)
        self.cfg = load_config()
        self.game_proc = None
        self.pending_trainer = None

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
        self.add(outer)

        # Header: icon, status, buttons
        head = Gtk.Box(spacing=12)
        icon = Gtk.Image.new_from_icon_name("vodka-gta", Gtk.IconSize.DIALOG)
        icon.set_pixel_size(64)
        head.pack_start(icon, False, False, 0)
        titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        t = Gtk.Label(xalign=0)
        t.set_markup("<span size='x-large' weight='bold'>moscow squirrel</span>  <span alpha='60%'>VODKA on Linux</span>")
        self.status = Gtk.Label(xalign=0)
        titles.pack_start(t, False, False, 0)
        titles.pack_start(self.status, False, False, 0)
        head.pack_start(titles, True, True, 0)
        outer.pack_start(head, False, False, 0)

        buttons = Gtk.Box(spacing=8, homogeneous=True)
        self.play_btn = Gtk.Button(label="Play")
        self.play_btn.get_style_context().add_class("suggested-action")
        self.play_btn.connect("clicked", self.on_play)
        self.trainer_btn = Gtk.Button(label="Start trainer")
        self.trainer_btn.connect("clicked", self.on_trainer)
        self.stop_btn = Gtk.Button(label="Stop game")
        self.stop_btn.get_style_context().add_class("destructive-action")
        self.stop_btn.connect("clicked", self.on_stop)
        for b in (self.play_btn, self.trainer_btn, self.stop_btn):
            buttons.pack_start(b, True, True, 0)
        outer.pack_start(buttons, False, False, 0)

        # Scrollable settings
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        scroll.add(body)
        outer.pack_start(scroll, True, True, 0)

        body.pack_start(self.launch_section(), False, False, 0)
        self.ini_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.pack_start(self.ini_box, False, False, 0)
        self.build_ini_sections()

        # Footer links
        foot = Gtk.Box(spacing=6)
        for label, target in (("Open settings.ini", SETTINGS_INI), ("Play log", PLAY_LOG),
                              ("Save backups", BACKUPS)):
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda _b, p=target: self.open_or_warn(p))
            foot.pack_start(b, False, False, 0)
        reload_btn = Gtk.Button(label="Reload")
        reload_btn.set_tooltip_text("Re-read settings.ini (after F10 changes in game)")
        reload_btn.connect("clicked", lambda _b: self.build_ini_sections())
        foot.pack_end(reload_btn, False, False, 0)
        outer.pack_start(foot, False, False, 0)

        self.refresh()
        GLib.timeout_add_seconds(2, self.refresh)
        self.show_all()
        if not TRAINER_CMD.exists():
            self.trainer_btn.hide()  # no trainer installed

    # ---- sections

    def section(self, title):
        frame = Gtk.Frame()
        lbl = Gtk.Label()
        lbl.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
        frame.set_label_widget(lbl)
        grid = Gtk.Grid(column_spacing=12, row_spacing=8, margin=10)
        frame.add(grid)
        return frame, grid

    def add_row(self, grid, row, label, widget, tip=None):
        lbl = Gtk.Label(label=label, xalign=0, hexpand=True)
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        if tip:
            lbl.set_tooltip_text(tip)
            widget.set_tooltip_text(tip)
        grid.attach(lbl, 0, row, 1, 1)
        widget.set_halign(Gtk.Align.END)
        grid.attach(widget, 1, row, 1, 1)

    def combo(self, choices, current, on_change):
        c = Gtk.ComboBoxText()
        for v in choices:
            c.append(v, v)
        if current not in choices:
            c.append(current, current)
        c.set_active_id(current)
        c.connect("changed", lambda w: on_change(w.get_active_id()))
        return c

    def launch_section(self):
        frame, g = self.section("Launch options")
        r = 0
        protons = proton_choices()
        if protons:
            proton_by_label = {lbl: (path, prefix) for lbl, path, prefix in protons}
            cur = current_proton()
            cur_label = next((lbl for lbl, path, _ in protons if path == cur), protons[-1][0])
            self.add_row(g, r, "Proton",
                         self.combo([lbl for lbl, _, _ in protons], cur_label,
                                    lambda v: v in proton_by_label and save_proton(*proton_by_label[v])),
                         "Which Proton runs the game and trainer. GE-Proton and Experimental keep "
                         "separate prefixes; saves are shared. Takes effect at the next Play."); r += 1
        builds = build_choices()
        if builds:
            build_by_label = {lbl: name for lbl, name in builds}
            cur = self.cfg["vodka_build"]
            cur_label = next((lbl for lbl, name in builds if name == cur), builds[0][0])
            if cur not in build_by_label.values():
                self.cfg["vodka_build"] = builds[0][1]
            self.add_row(g, r, "vodka build",
                         self.combo([lbl for lbl, _ in builds], cur_label,
                                    lambda v: v in build_by_label and self.set_cfg("vodka_build", build_by_label[v])),
                         "Which vodka.exe runs, from ~/Downloads. Settings and saves are shared. "
                         "Takes effect at the next Play."); r += 1
        self.add_row(g, r, "Console profile",
                     self.combo(["series-s", "series-x"], self.cfg["console"],
                                lambda v: self.set_cfg("console", v)),
                     "Series S is the tested default. Series X has more detail and allows DLAA, "
                     "but uses more VRAM."); r += 1
        self.add_row(g, r, "Frame-rate cap",
                     self.combo(["30", "40", "60", "120", "240"], str(self.cfg["frame_rate"]),
                                lambda v: self.set_cfg("frame_rate", v)),
                     "Passed as LARP_FRAME_RATE (wins over settings.ini)."); r += 1
        sw = Gtk.Switch(active=bool(self.cfg["no_tearing"]))
        sw.connect("notify::active", lambda w, _p: self.set_cfg("no_tearing", w.get_active()))
        self.add_row(g, r, "No tearing (vsync)", sw, "LARP_NO_TEARING"); r += 1
        sw2 = Gtk.Switch(active=bool(self.cfg["auto_trainer"]))
        sw2.connect("notify::active", lambda w, _p: self.set_cfg("auto_trainer", w.get_active()))
        self.add_row(g, r, "Start the trainer with the game", sw2,
                     "Runs ~/.local/bin/vodka-trainer once vodka.exe is up (bring your own trainer script)."); r += 1
        sw3 = Gtk.Switch(active=bool(self.cfg["diagnostics"]))
        sw3.connect("notify::active", lambda w, _p: self.set_cfg("diagnostics", w.get_active()))
        self.add_row(g, r, "GPU crash diagnostics", sw3,
                     "Records which GPU work hung when the game crashes (vkd3d device fault + DRED). "
                     "Costs a little performance. Logs: Play log button (older runs: play.log.1-5)."); r += 1
        e = Gtk.Entry(text=self.cfg["extra_args"], placeholder_text="extra vodka run options")
        e.set_width_chars(24)
        e.connect("changed", lambda w: self.set_cfg("extra_args", w.get_text()))
        self.add_row(g, r, "Extra arguments", e, "Added after --console, e.g. --stream-budget 3500"); r += 1
        return frame

    def build_ini_sections(self):
        for child in self.ini_box.get_children():
            self.ini_box.remove(child)
        info = read_ini(SETTINGS_INI)
        if not info:
            self.ini_box.pack_start(Gtk.Label(
                label=f"Can't read {SETTINGS_INI}.\nStart the game once to create it.", xalign=0),
                False, False, 0)
        for title, keys in INI_GROUPS:
            present = [k for k in keys if k in info]
            if not present:
                continue
            frame, g = self.section(f"{title}  (settings.ini, same as F10)")
            for r, key in enumerate(present):
                it = info[key]
                self.add_row(g, r, it["label"],
                             self.combo(it["choices"], it["value"],
                                        lambda v, k=key: self.set_ini(k, v)),
                             it["help"])
            self.ini_box.pack_start(frame, False, False, 0)
        self.ini_box.show_all()

    # ---- state

    def set_cfg(self, key, value):
        self.cfg[key] = value
        save_config(self.cfg)

    def set_ini(self, key, value):
        if not value:
            return
        try:
            write_ini_value(SETTINGS_INI, key, value)
        except OSError as e:
            self.error(f"Couldn't save {key}: {e}")

    def refresh(self):
        game = bool(running(GAME_PATTERN)) or (self.game_proc and self.game_proc.poll() is None)
        trainer = bool(running(TRAINER_PATTERN))
        bits = ["Game: " + ("running" if game else "not running"),
                "trainer: " + ("running" if trainer else "off")]
        if self.pending_trainer:
            bits[1] = "trainer: waiting for the game"
        self.status.set_text("   ·   ".join(bits))
        self.play_btn.set_sensitive(not game)
        self.stop_btn.set_sensitive(bool(game))
        self.trainer_btn.set_sensitive(not trainer and not self.pending_trainer)
        return True

    # ---- actions

    def on_play(self, _b):
        if not GAME_CMD.exists():
            return self.error(f"Missing {GAME_CMD}")
        env = dict(os.environ,
                   CONSOLE=self.cfg["console"],
                   LARP_FRAME_RATE=str(self.cfg["frame_rate"]),
                   LARP_NO_TEARING="1" if self.cfg["no_tearing"] else "0",
                   VODKA_DIAG="1" if self.cfg["diagnostics"] else "0")
        build = DOWNLOADS / self.cfg["vodka_build"]
        if (build / "vodka.exe").is_file():
            env["VODKA_DIR"] = str(build)
        try:
            args = shlex.split(self.cfg["extra_args"])
        except ValueError as e:
            return self.error(f"Extra arguments: {e}")
        self.game_proc = subprocess.Popen(
            [str(GAME_CMD), *args], env=env, start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if self.cfg["auto_trainer"]:
            self.wait_then_trainer()
        self.refresh()

    def wait_then_trainer(self):
        start = GLib.get_monotonic_time()

        def tick():
            up = bool(running(GAME_PATTERN))
            waited = (GLib.get_monotonic_time() - start) / 1e6
            if self.game_proc and self.game_proc.poll() is not None and not up:
                self.pending_trainer = None  # game exited before it came up
            elif up or waited > 60:
                self.pending_trainer = None
                self.start_trainer()
            else:
                return True
            self.refresh()
            return False

        self.pending_trainer = GLib.timeout_add_seconds(2, tick)

    def on_trainer(self, _b):
        if not running(GAME_PATTERN):
            d = Gtk.MessageDialog(transient_for=self, modal=True,
                                  message_type=Gtk.MessageType.QUESTION,
                                  buttons=Gtk.ButtonsType.YES_NO,
                                  text="The game isn't running yet.")
            d.format_secondary_text("Start the trainer anyway? It waits for vodka.exe and injects "
                                    "once you're in Story Mode.")
            ok = d.run() == Gtk.ResponseType.YES
            d.destroy()
            if not ok:
                return
        self.start_trainer()

    def start_trainer(self):
        if not TRAINER_CMD.exists():
            return self.error(f"Missing {TRAINER_CMD}")
        subprocess.Popen([str(TRAINER_CMD)], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        self.refresh()

    def on_stop(self, _b):
        d = Gtk.MessageDialog(transient_for=self, modal=True,
                              message_type=Gtk.MessageType.WARNING,
                              buttons=Gtk.ButtonsType.OK_CANCEL,
                              text="Stop the game?")
        d.format_secondary_text("Unsaved progress since your last save or checkpoint is lost.")
        ok = d.run() == Gtk.ResponseType.OK
        d.destroy()
        if not ok:
            return
        for pid in running(GAME_PATTERN) + running(TRAINER_PATTERN):
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if self.game_proc and self.game_proc.poll() is None:
            try:
                os.killpg(self.game_proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        GLib.timeout_add_seconds(1, lambda: (self.refresh(), False)[1])

    def open_or_warn(self, path):
        if not Path(path).exists():
            return self.error(f"{path} doesn't exist yet.")
        open_path(path)

    def error(self, msg):
        d = Gtk.MessageDialog(transient_for=self, modal=True,
                              message_type=Gtk.MessageType.ERROR,
                              buttons=Gtk.ButtonsType.CLOSE, text=msg)
        d.run()
        d.destroy()


class LauncherApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        win = self.get_active_window() or LauncherWindow(self)
        win.present()


if __name__ == "__main__":
    GLib.set_prgname("vodka-gta-launcher")
    Gdk.set_program_class("vodka-gta-launcher")
    GLib.set_application_name("moscow squirrel")
    sys.exit(LauncherApp().run(sys.argv))
