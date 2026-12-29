# QCue LX for Windows

**QCue LX** is an ultra-lightweight, **lighting-only** edition of [QCue](https://github.com/DanteDante0/QCUE) / [QCue-Windows](https://github.com/DanteDante0/QCue-Windows) built with Python, PySide6, and Art-Net DMX (40 Hz).

It keeps the exact same `.cueshow` v1.0 project format so shows move seamlessly between **QCue LX** and full **QCue**—incompatible cue types (audio, video, image, text, fade, devamp) are simply omitted on load.

## Screenshots

### Desktop App
![QCue LX Desktop App](screenshots/qcue-lx-desktop.jpg)

### Web Remote (Transport, Cue List, Cards & Joystick)
![QCue LX Web Remote](screenshots/qcue-lx-web-remote.png)

## What's Included

- **Lighting & Art-Net DMX (40 Hz)**:
  - **29 bundled fixture profiles** (`fixtures/profiles.json`) covering LED pars, bars, bi-color panels, blinders, strobes, hazers, and moving heads (wash/spot/beam), plus custom profile creation/editing.
  - Smart **auto-addressing** (`_find_next_free_dmx`), **batch patching** (`×1`–`×64`), `75px` universe/quantity spinboxes, and `Enter` in **Fixture Label** triggers **`+ Add Fixture`**.
  - HSV color wheel with **21-slot persistent favorite colors**, dimmer/RGBWAUV/extra sliders, and **2D Stage Pad** with `56px` 16-bit `Pan`/`Tilt` spinboxes (step `50`), fixed-width **`Home`** button, **`Reset`** button (recall saved Home), **`Invert H` / `Invert V`** toggles, and **Per-Fixture Position Palettes** (4-column scrollable blue grid with green `#50C878` saved / amber `#f59e0b` unsaved borders, first-click auto-save on amber, batch group recall, and `Ctrl+Z` undo/redo).
  - **`Update Cue`** | **`+ Chase Step`** / **`● Record Cue`** controls with clean stale-override clearing on cue triggers, plus the wrapped **`Match Color`** toggle next to **`● Record Cue`** (ON by default — mirrors the color wheel onto recorded Light Cues' cuelist row color, and Cards inherit their linked cue's `row_color`).
  - Searchable fixture profile picker with **`── Recently Used ──`** sorting and **`Save as New Profile`** inside the Profile Editor.
  - **Patching Safety & Dynamic Profile Labels**: Fixture labels dynamically suffix `<name> (<count>ch)` from actual channel count (stripping duplicates), batch patching (`×1`–`×99`) prompts for a DMX address offset (default `10`), and inline Universe/DMX edits block overlaps per universe and `512`-channel overflow.
- **Special LX Overlay Cues (`ui/specials_inspector.py`)**:
  - Dedicated centered **Specials** inspector tab (one-third app width card) with **`Name`**, **`Duration (ms)`**, **`Hotkey`** (inline edit), and **`State`** (`● ON` / `OFF`) columns.
  - Right-click selected fixtures or groups in **Lighting** to **Create Special LX…** or **Add to Special LX ▸** (updates live if active).
  - Independent latching overlays that persist across normal Light Cues, ignore **GO (`Space`)**, **Stop (`Esc`)**, **Panic**, **Blackout (`Ctrl+B`)**, and **Grand Master**, and resolve overlaps with **LTP (last-triggered wins)** and smooth fade-in/fade-out.
  - Appears in **Active / Running Cues** (`★ <name> [SPL]`) with a `×` button to toggle OFF as a manual override; triggerable via **Cards** (desktop + Web Remote with lit `★ ON` state), **hotkeys**, **MIDI**, and **OSC** (`/special/<name_or_index>[/toggle|on|off]`).
- **Followspot / Joystick Control (`core/joystick_engine.py`, `ui/joystick_panel.py`)**:
  - Multi-controller USB/Bluetooth gamepad support via `pygame-ce` (SDL2) with 40 Hz eased kinematics, relative/absolute XY control, deadzone/curve/smoothing, Fine (`0.25x`) & Boost (`2x`) speed modifiers, Park, Home, and momentary/toggle **Hot Strobe** with automatic restore.
  - Per-cue **`Joystick`** arm toggle (plus delayed disarm on off-cue fades) vs. sticky **Manual Override** lock, with live status pill in the status bar (`● Spot Armed (Cue)` / `● OVERRIDE: ...`).
  - Built-in profiles (`fixtures/joystick_profiles.json` — Xbox, DualSense, Minimal Spot, and **`Web Remote (Touch + 8 Buttons)`**) **apply immediately on selection** (no separate Apply button). Hardware profiles only premap Override; all other buttons and newly added/learned rows default to **`— None —`**.
  - Selecting **`Web Remote (Touch + 8 Buttons)`** auto-selects **Web Remote** as the controller and shows numbered inputs (`1`, `2`, `3`…) with a per-row **Color** picker swatch (left-click to pick, right-click to clear) and compact fixed column widths so **Parameter** has generous space.
  - Click any DMX slider label to extract its parameter/value into Joystick Mapping (selecting **Dimmer** or an additive color channel from the dropdown defaults to **`255`**), with **Value / Slider** mode and 3-way **`Toggle` (default) / `Hold` / `Trigger`** press modes plus timed fade durations (`0.00`–`30.00 s`) locked to the **40 Hz Art-Net clock** for smooth fades.
- **Chase Library & Effects**: Persistent `ChasePreset` library, step builder, crossfade, live preview, and quick `+ Chase Step`.
- **Groups, Control Cues & OSC/MIDI**: Timeline & Playlist Group cues, `Start`/`Load`/`Stop`/`Goto`/`Wait`/`Memo`/`OSC` cues, and 21 bundled console/VJ OSC profiles (`core/osc_profiles.json`).
- **Cards Inspector Tab**: Up to **8×6** responsive grid, right-click **`Add to Card` / `Add Selected to Card(s)`** with auto-numbering (`C1`, `C2`, …), **`Clear All`**, and undo/redo.
- **Local-Network Web Remote (default port `7774`)**:
  - Collapsible/draggable **Transport** (GO/Pause/Stop), **Selected Cue** (large performer view of the standby/selected cue with `Q#` & name on the same row, smaller type badge, notes, row-color accent, and **⛶ Full Screen** takeover), **Cue List** (live cue timers, row coloring, collapsible Groups), **Cards**, and **Followspot / Joystick** (touch XY pad, two-way synced **`Inv H` / `Inv V`** buttons, **2×4 custom button card** right next to the joystick that auto-resizes when more buttons are added, shows custom colors, and highlights with a `#50C878` green border when active, HTML5 Gamepad API, Override, Hot Strobe, Fine/Fast/Park, fast-polled Dimmer during fades, Zoom, Color & Gobo chips) panels with `<meta name="color-scheme" content="dark">` and **drag-to-reorder panels (`⋮⋮` handles) persisted via `QSettings`**.
  - **Remote Security & Access Log (`Remote` Inspector Tab)**: Optional PIN-protected login (`HttpOnly; SameSite=Strict` cookies, constant-time `hmac.compare_digest` check, same-origin CSRF guard), per-user PIN Manager, and a live 500-entry Access Log.
- **Show Safety & Defaults**: Fixed-width Art-Net packet & Spacebar status indicators (`TEXT INPUT` with Esc tooltip), `Save | Cancel` Show Settings dialog with wired Light fade/duration, `chase` follow defaults, and optional **GO / STOP / Previous Cue / Next Cue clicker & navigation hotkeys**, configurable **Double-Esc Lights** behavior (**Ignore Lights** default / **Blackout Lights**), **`_LX.cueshow` Save-As safeguard** when saving a full QCue show opened in LX, and combined **Exit QCue** dialog (unsaved changes + optional **Zero out all lights** with **Keep Pan/Tilt positions** toggle).

## What Was Removed (Ultra-Lightweight)

- Audio & Video/Surface tabs, Fade & Devamp cues, Web Remote Mapping panel
- `media/` engine, `numpy`, `PyOpenGL`, `sounddevice`, `PySide6.QtMultimedia`, `PySide6.QtOpenGL*`, and bundled `ffmpeg.exe`/`ffprobe.exe`

## Quick Start

```powershell
git clone https://github.com/DanteDante0/QCue-LX-Windows.git
cd QCue-LX-Windows
```

Double-click **`Start QCue Windows.bat`** (runs `scripts\setup_win.bat` on first launch using `py -3`, creates `.venv`, installs `requirements.txt`, and launches QCue LX).

## Building Standalone `QCue LX.exe`

Double-click **`Build QCue Windows.bat`** (or run `scripts\build_win_app.bat`). Embeds **`QCue LX icon.ico`**, `fixtures/` (including `joystick_profiles.json`), `core/osc_profiles.json`, and `pygame-ce` (SDL2) into a single-file `--onefile` executable:

Output: `dist\QCue LX.exe` (no FFmpeg or audio/video libraries required).

## License

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0-or-later)**. See [LICENSE](LICENSE) or <https://www.gnu.org/licenses/gpl-3.0.html> for the full license text.
