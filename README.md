# QCue LX for Windows

**QCue LX** is an ultra-lightweight, **lighting-only** edition of [QCue](https://github.com/DanteDante0/QCUE) / [QCue-Windows](https://github.com/DanteDante0/QCue-Windows) built with Python, PySide6, and Art-Net DMX (40 Hz).

It keeps the exact same `.cueshow` v1.0 project format so shows move seamlessly between **QCue LX** and full **QCue**—incompatible cue types (audio, video, image, text, fade, devamp) are simply omitted on load.

## Screenshots

### Desktop App
![QCue LX Desktop App](screenshots/qcue-lx-desktop.jpg)

### Web Remote (Draggable Cards & Cue List)
![QCue LX Web Remote](screenshots/qcue-lx-web-remote.png)

## What's Included

- **Lighting & Art-Net DMX (40 Hz)**:
  - **29 bundled fixture profiles** (`fixtures/profiles.json`) covering LED pars, bars, bi-color panels, blinders, strobes, hazers, and moving heads (wash/spot/beam), plus custom profile creation/editing.
  - Smart **auto-addressing** (`_find_next_free_dmx`), **batch patching** (`×1`–`×64`), `75px` universe/quantity spinboxes, and `Enter` in **Fixture Label** triggers **`+ Add Fixture`**.
  - HSV color wheel with **21-slot persistent favorite colors**, dimmer/RGBWAUV/extra sliders, and **2D Stage Pad** with editable 16-bit Pan/Tilt spinboxes, persistent **`Home`** button, and **`Invert H` / `Invert V`** toggles.
  - **`Update Cue`** | **`+ Chase Step`** / **`● Record Cue`** controls and clean stale-override clearing on cue triggers.
- **Chase Library & Effects**: Persistent `ChasePreset` library, step builder, crossfade, live preview, and quick `+ Chase Step`.
- **Groups, Control Cues & OSC/MIDI**: Timeline & Playlist Group cues, `Start`/`Load`/`Stop`/`Goto`/`Wait`/`Memo`/`OSC` cues, and 21 bundled console/VJ OSC profiles (`core/osc_profiles.json`).
- **Cards Inspector Tab**: Up to **8×6** responsive grid, right-click **`Add to Card` / `Add Selected to Card(s)`** with auto-numbering (`C1`, `C2`, …), **`Clear All`**, and undo/redo.
- **Local-Network Web Remote (default port `7774`)**:
  - GO/Pause/Stop controls, live cue timers, row coloring, collapsible Groups, **Cards** panel, `<meta name="color-scheme" content="dark">`, and **drag-to-reorder panels (`⋮⋮` handles) persisted via `QSettings`**.
- **Combined Exit Dialog**: Unsaved changes + optional **Zero out all lights** with **Keep Pan/Tilt positions** toggle.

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

Double-click **`Build QCue Windows.bat`** (or run `scripts\build_win_app.bat`). Place your custom icon at **`QCue LX icon.ico`** in the repo root to embed it automatically.

Output: `dist\QCue LX\QCue LX.exe` (no FFmpeg or media libraries required).
