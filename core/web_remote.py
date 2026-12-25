"""Zero-dependency local-network Web Remote HTTP server for QCue LX."""

from __future__ import annotations

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import urlparse

from core.engine import CueEngine
from core.show_model import CueState, GroupCue, effective_cue_duration_ms


def get_local_ip() -> str:
    """Return the machine's primary LAN IPv4 address (best effort)."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            return str(sock.getsockname()[0])
        finally:
            sock.close()
    except OSError:
        return "127.0.0.1"


_INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<meta name="color-scheme" content="dark">
<title>QCue LX Web Remote</title>
<style>
  :root {
    --bg: #14171c;
    --panel: #1d222a;
    --border: #2e3642;
    --text: #e8eef8;
    --muted: #8b95a5;
    --go: #1f8a4c;
    --go-hover: #26a35a;
    --stop: #b83232;
    --stop-hover: #d13d3d;
    --pause: #c4841d;
    --pause-hover: #db9627;
    --standby: #263b5e;
    --running: #1b4d32;
    --paused: #4f3a15;
    --accent: #5b8cff;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    display: flex;
    flex-direction: column;
    height: 100dvh;
    overflow: hidden;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 14px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
  }
  header h1 {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .status-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: #3fb950; flex-shrink: 0;
  }
  .status-dot.weak { background: #e3a230; }
  .status-dot.offline { background: #f85149; }

  .transport {
    display: grid;
    grid-template-columns: 1.4fr 1fr 1fr;
    gap: 8px;
    padding: 10px 12px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
  }
  .btn {
    border: none;
    border-radius: 8px;
    color: #fff;
    font-size: 15px;
    font-weight: 700;
    padding: 14px 8px;
    cursor: pointer;
    letter-spacing: 0.3px;
  }
  .btn:active { filter: brightness(1.12); }
  .btn-go { background: var(--go); }
  .btn-go:hover { background: var(--go-hover); }
  .btn-pause { background: var(--pause); }
  .btn-pause:hover { background: var(--pause-hover); }
  .btn-stop { background: var(--stop); }
  .btn-stop:hover { background: var(--stop-hover); }

  main {
    flex: 1;
    overflow-y: auto;
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .section {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    flex-shrink: 0;
  }
  .section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 6px 14px;
    font-size: 14px;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    cursor: pointer;
    user-select: none;
    border-bottom: 1px solid var(--border);
    min-height: 36px;
  }
  .section-header.collapsed { border-bottom: none; }
  .section-header-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .panel-drag {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 30px;
    border-radius: 5px;
    color: #8b95a5;
    cursor: grab;
    touch-action: none;
    user-select: none;
    flex-shrink: 0;
    font-size: 16px;
    letter-spacing: -1px;
  }
  .panel-drag:hover { background: #262e3a; color: #e8eef8; }
  .panel-drag:active { cursor: grabbing; color: var(--accent); }
  .section.dragging {
    opacity: 0.92;
    border-color: var(--accent);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
    position: relative;
    z-index: 20;
  }
  .section-arrow {
    font-size: 26px;
    line-height: 1;
    color: #c7d4ea;
    padding: 0 4px;
    flex-shrink: 0;
  }
  .section-body.hidden { display: none; }

  .cards-grid {
    display: grid;
    gap: 8px;
    padding: 10px;
  }
  .card-btn {
    width: 100%;
    min-height: 58px;
    max-height: 110px;
    aspect-ratio: 4 / 3;
    padding: 6px 8px;
    border-radius: 6px;
    border: 1px solid #4c6ea8;
    background: #2c3545;
    color: var(--text);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    overflow: hidden;
    line-height: 1.15;
  }
  .card-label {
    display: block;
    width: 100%;
    max-height: 100%;
    white-space: pre-line;
    overflow-wrap: anywhere;
    word-break: break-word;
  }
  .card-btn.empty {
    background: #1a1e24;
    border: 1px dashed #3a414c;
    color: #5d6673;
    cursor: default;
  }
  .card-btn.running { background: var(--running); border-color: #3fb950; }
  .card-btn.paused { background: var(--paused); border-color: #e3a230; }
  .card-btn.missing { background: #3a2626; border-color: #8c4646; color: #f0b0b0; }

  .cue-list { display: flex; flex-direction: column; }
  .cue-row {
    display: grid;
    grid-template-columns: 56px 1fr auto auto 28px;
    align-items: center;
    gap: 8px;
    padding: 5px 12px;
    border-bottom: 1px solid #262c36;
    cursor: pointer;
  }
  .cue-stop-x {
    width: 24px;
    height: 24px;
    border: none;
    border-radius: 4px;
    background: transparent;
    color: #b8c2d0;
    font-size: 16px;
    font-weight: 700;
    line-height: 1;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 0;
  }
  .cue-stop-x:hover { background: #b83232; color: #fff; }
  .cue-stop-spacer { width: 24px; height: 24px; }
  .cue-row:last-child { border-bottom: none; }
  .cue-row.standby { background: var(--standby); border-left: 4px solid var(--accent); padding-left: 8px; }
  .cue-row.running { background: var(--running); }
  .cue-row.paused { background: var(--paused); }
  .cue-row.child { padding-left: 26px; border-left: 3px solid #3b5b6e; }
  .cue-row.child.standby { border-left: 4px solid var(--accent); padding-left: 25px; }
  .cue-row.group { background: #212732; }
  .group-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    margin-right: 6px;
    border: 1px solid #3c4656;
    border-radius: 6px;
    background: #181c24;
    color: #c7d4ea;
    font-size: 16px;
    cursor: pointer;
    flex-shrink: 0;
    padding: 0;
    touch-action: manipulation;
  }
  .group-toggle:hover { background: #2b3444; border-color: var(--accent); }
  .cue-name-wrap { display: flex; align-items: center; min-width: 0; }
  .cue-num { font-weight: 700; font-size: 14px; color: #c7d4ea; }
  .cue-name { font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cue-time {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .cue-row.running .cue-time { color: #9be9a8; }
  .cue-row.paused .cue-time { color: #f2cc60; }
  .cue-badge {
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 10px;
    background: #2b323d;
    color: var(--muted);
    text-transform: uppercase;
  }
  .cue-row.running .cue-badge { background: #238636; color: #fff; }
  .cue-row.paused .cue-badge { background: #b57b1b; color: #fff; }
  .cue-row.standby .cue-badge { background: #385898; color: #fff; }
  .empty-msg { padding: 14px; text-align: center; color: var(--muted); font-size: 13px; }

  .offline-overlay {
    position: fixed;
    inset: 0;
    background: rgba(14, 17, 22, 0.9);
    backdrop-filter: blur(4px);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 9999;
    padding: 20px;
  }
  .offline-overlay.hidden { display: none; }
  .offline-card {
    max-width: 380px;
    width: 100%;
    background: var(--panel);
    border: 2px solid #d13d3d;
    border-radius: 12px;
    padding: 22px 20px;
    text-align: center;
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.55);
  }
  .offline-card h2 { margin: 0 0 8px; font-size: 18px; color: #ff8080; }
  .offline-card p { margin: 0 0 12px; font-size: 13px; line-height: 1.45; color: var(--muted); }
  .offline-meta {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    color: var(--text);
    background: #14171c;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 10px;
    margin-bottom: 14px;
    word-break: break-all;
  }
  .btn-reconnect { width: 100%; background: #2f5fb8; padding: 11px 14px; font-size: 14px; }
  .btn-reconnect:hover { background: #3b71d6; }
  .btn:disabled, .card-btn:disabled { opacity: 0.45; cursor: not-allowed; }
</style>
</head>
<body>
  <div id="offlineOverlay" class="offline-overlay hidden" role="alertdialog" aria-modal="true">
    <div class="offline-card">
      <h2>Disconnected from QCue LX</h2>
      <p>QCue LX may be closed, the Web Remote port may have changed, or your device lost network connection. Triggers are blocked and will not queue while offline.</p>
      <div class="offline-meta" id="offlineMeta"></div>
      <button class="btn btn-reconnect" id="reconnectBtn">Reconnect Now</button>
    </div>
  </div>

  <header>
    <h1 id="showName">QCue LX Web Remote</h1>
    <div id="statusDot" class="status-dot" title="Connected"></div>
  </header>

  <div class="transport">
    <button class="btn btn-go" id="goBtn">GO [Space]</button>
    <button class="btn btn-pause" id="pauseBtn">Pause [P]</button>
    <button class="btn btn-stop" id="stopBtn">Stop [Esc]</button>
  </div>

  <main id="panelContainer">
    <!-- Cue List (default open) -->
    <section class="section" data-panel="cues">
      <div class="section-header" id="cueToggle">
        <span class="section-header-left">
          <span class="panel-drag" data-drag-panel="cues" title="Drag to reorder panel" aria-label="Reorder Cue List panel">⋮⋮</span>
          <span>Cue List</span>
        </span>
        <span class="section-arrow" id="cueArrow">▾</span>
      </div>
      <div class="section-body" id="cueBody">
        <div id="cueList" class="cue-list">
          <div class="empty-msg">Loading cues…</div>
        </div>
      </div>
    </section>

    <!-- Cards View (collapsible, starts collapsed) -->
    <section class="section" data-panel="cards">
      <div class="section-header collapsed" id="cardsToggle">
        <span class="section-header-left">
          <span class="panel-drag" data-drag-panel="cards" title="Drag to reorder panel" aria-label="Reorder Cards panel">⋮⋮</span>
          <span>Cards</span>
        </span>
        <span class="section-arrow" id="cardsArrow">▸</span>
      </div>
      <div class="section-body hidden" id="cardsBody">
        <div id="cardsGrid" class="cards-grid"></div>
      </div>
    </section>
  </main>

<script>
const $ = id => document.getElementById(id);

let isConnected = false;
let actionInFlight = false;
let refreshInFlight = false;
let consecutiveFailures = 0;
let lastOkAt = 0;
const DISCONNECT_FAIL_THRESHOLD = 3;
const DISCONNECT_GRACE_MS = 2000;

function setWeakSignal(reason) {
  const dot = $('statusDot');
  dot.classList.remove('offline');
  dot.classList.add('weak');
  dot.title = `Weak signal — retrying${reason ? ' (' + reason + ')' : ''}`;
}

function setConnected(connected, reason) {
  isConnected = connected;
  const dot = $('statusDot');
  dot.classList.remove('weak');
  dot.classList.toggle('offline', !connected);
  dot.title = connected ? 'Connected' : 'Disconnected';
  $('offlineOverlay').classList.toggle('hidden', connected);
  $('goBtn').disabled = !connected;
  $('pauseBtn').disabled = !connected;
  $('stopBtn').disabled = !connected;
  if (!connected) {
    $('offlineMeta').textContent = `${location.host}${reason ? ' — ' + reason : ''}`;
  }
}

function recordFailure(reason, forceImmediate = false) {
  consecutiveFailures += 1;
  const elapsed = lastOkAt ? (Date.now() - lastOkAt) : DISCONNECT_GRACE_MS;
  if (forceImmediate || (consecutiveFailures >= DISCONNECT_FAIL_THRESHOLD && elapsed >= DISCONNECT_GRACE_MS)) {
    setConnected(false, reason);
  } else {
    setWeakSignal(reason);
  }
}

const PANEL_META = {
  cues: { header: 'cueToggle', body: 'cueBody', arrow: 'cueArrow' },
  cards: { header: 'cardsToggle', body: 'cardsBody', arrow: 'cardsArrow' },
};
const DEFAULT_PANEL_ORDER = ['cues', 'cards'];
let currentLayout = {
  order: [...DEFAULT_PANEL_ORDER],
  expanded: { cues: true, cards: false },
};
let panelDrag = null;
let layoutDirtyUntil = 0;

function currentDomPanelOrder() {
  const mainEl = $('panelContainer');
  if (!mainEl) return [...DEFAULT_PANEL_ORDER];
  return Array.from(mainEl.querySelectorAll('section.section[data-panel]')).map(s => s.dataset.panel);
}

function setSectionExpanded(panelId, expanded, triggerOnExpand = true) {
  const meta = PANEL_META[panelId];
  if (!meta) return;
  const h = $(meta.header), b = $(meta.body), a = $(meta.arrow);
  if (!h || !b || !a) return;
  const hidden = !expanded;
  const wasHidden = b.classList.contains('hidden');
  b.classList.toggle('hidden', hidden);
  h.classList.toggle('collapsed', hidden);
  a.textContent = hidden ? '▸' : '▾';
  if (!hidden && wasHidden && triggerOnExpand && panelId === 'cards') {
    document.querySelectorAll('#cardsGrid .card-btn').forEach(btn => {
      const lbl = btn.querySelector('.card-label');
      if (lbl) fitCardText(btn, lbl);
    });
  }
}

function savePanelLayout(patch) {
  layoutDirtyUntil = Date.now() + 2000;
  if (patch.order) currentLayout.order = [...patch.order];
  if (patch.expanded) currentLayout.expanded = { ...currentLayout.expanded, ...patch.expanded };
  if (!isConnected) return;
  fetchWithTimeout('/api/layout', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  }, 2000).then(async (res) => {
    if (res.ok) {
      const data = await res.json();
      if (data && data.panel_layout) {
        currentLayout = {
          order: [...(data.panel_layout.order || DEFAULT_PANEL_ORDER)],
          expanded: { ...(data.panel_layout.expanded || currentLayout.expanded) },
        };
      }
    }
  }).catch(() => {});
}

function applyPanelLayout(layout) {
  if (!layout || panelDrag || Date.now() < layoutDirtyUntil) return;
  const mainEl = $('panelContainer');
  if (mainEl && Array.isArray(layout.order) && layout.order.length) {
    const domOrder = currentDomPanelOrder();
    if (domOrder.join(',') !== layout.order.join(',')) {
      for (const id of layout.order) {
        const sec = mainEl.querySelector(`section.section[data-panel="${CSS.escape(id)}"]`);
        if (sec) mainEl.appendChild(sec);
      }
    }
    currentLayout.order = [...layout.order];
  }
  if (layout.expanded && typeof layout.expanded === 'object') {
    for (const id of DEFAULT_PANEL_ORDER) {
      if (typeof layout.expanded[id] === 'boolean') {
        currentLayout.expanded[id] = layout.expanded[id];
        setSectionExpanded(id, layout.expanded[id], true);
      }
    }
  }
}

function toggleSection(panelId, headerId, bodyId, arrowId, onExpand) {
  const h = $(headerId), b = $(bodyId), a = $(arrowId);
  h.addEventListener('click', (ev) => {
    if (ev.target && ev.target.closest && ev.target.closest('.panel-drag')) return;
    const hidden = b.classList.toggle('hidden');
    h.classList.toggle('collapsed', hidden);
    a.textContent = hidden ? '▸' : '▾';
    const expanded = !hidden;
    if (expanded && onExpand) onExpand();
    savePanelLayout({ expanded: { [panelId]: expanded } });
  });
}
toggleSection('cues', 'cueToggle', 'cueBody', 'cueArrow');
toggleSection('cards', 'cardsToggle', 'cardsBody', 'cardsArrow', () => {
  document.querySelectorAll('#cardsGrid .card-btn').forEach(btn => {
    const lbl = btn.querySelector('.card-label');
    if (lbl) fitCardText(btn, lbl);
  });
});

document.querySelectorAll('.panel-drag[data-drag-panel]').forEach(handle => {
  handle.addEventListener('click', (ev) => ev.stopPropagation());
  handle.addEventListener('pointerdown', (ev) => {
    const panelId = handle.dataset.dragPanel;
    const section = handle.closest('section.section');
    if (!panelId || !section) return;
    ev.preventDefault();
    ev.stopPropagation();
    handle.setPointerCapture(ev.pointerId);
    panelDrag = { panelId, section, handle, pointerId: ev.pointerId, startOrder: currentDomPanelOrder().join(',') };
    section.classList.add('dragging');
  });
  handle.addEventListener('pointermove', (ev) => {
    if (!panelDrag || ev.pointerId !== panelDrag.pointerId) return;
    ev.preventDefault();
    const mainEl = $('panelContainer');
    if (!mainEl) return;
    const siblings = Array.from(mainEl.querySelectorAll('section.section[data-panel]')).filter(s => s !== panelDrag.section);
    let inserted = false;
    for (const sib of siblings) {
      const rect = sib.getBoundingClientRect();
      if (ev.clientY < rect.top + rect.height * 0.5) {
        if (panelDrag.section.nextElementSibling !== sib) mainEl.insertBefore(panelDrag.section, sib);
        inserted = true;
        break;
      }
    }
    if (!inserted && mainEl.lastElementChild !== panelDrag.section) mainEl.appendChild(panelDrag.section);
  });
  function endPanelDrag(ev) {
    if (!panelDrag || (ev && ev.pointerId !== panelDrag.pointerId)) return;
    panelDrag.section.classList.remove('dragging');
    const newOrder = currentDomPanelOrder();
    const changed = newOrder.join(',') !== panelDrag.startOrder;
    panelDrag = null;
    if (changed) savePanelLayout({ order: newOrder });
  }
  handle.addEventListener('pointerup', endPanelDrag);
  handle.addEventListener('pointercancel', endPanelDrag);
});

async function fetchWithTimeout(url, options, timeoutMs = 2000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function post(path, body) {
  if (!isConnected || actionInFlight) return;
  actionInFlight = true;
  try {
    const res = await fetchWithTimeout(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : '{}',
    }, 2000);
    if (!res.ok) throw new Error(res.statusText || `HTTP ${res.status}`);
    await refresh();
  } catch (e) {
    recordFailure(e && e.name === 'AbortError' ? 'Request timed out' : 'Connection lost', true);
  } finally {
    actionInFlight = false;
  }
}

$('goBtn').addEventListener('click', () => post('/api/go'));
$('stopBtn').addEventListener('click', () => post('/api/stop'));
$('pauseBtn').addEventListener('click', () => post('/api/pause_resume'));
$('reconnectBtn').addEventListener('click', () => refresh());

document.addEventListener('keydown', (e) => {
  if (!isConnected || e.repeat) return;
  const tag = (e.target && e.target.tagName || '').toLowerCase();
  if (tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable)) return;
  if (e.code === 'Space' && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); post('/api/go'); }
  else if (e.key === 'Escape') { e.preventDefault(); post('/api/stop'); }
  else if (e.key.toLowerCase() === 'p' && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); post('/api/pause_resume'); }
});

function isLightHex(hex) {
  if (!hex || !/^#[0-9a-f]{6}$/i.test(hex)) return false;
  const r = parseInt(hex.slice(1, 3), 16), g = parseInt(hex.slice(3, 5), 16), b = parseInt(hex.slice(5, 7), 16);
  return (0.299 * r + 0.587 * g + 0.114 * b) > 155;
}

function fitCardText(btn, lbl) {
  if (!btn || !lbl) return;
  const bw = btn.clientWidth - 12, bh = btn.clientHeight - 10;
  if (bw <= 0 || bh <= 0) return;
  for (let px = 14; px >= 8; px--) {
    lbl.style.fontSize = `${px}px`;
    if (lbl.scrollWidth <= bw + 1 && lbl.scrollHeight <= bh + 1) break;
  }
}

function fmtMs(ms) {
  const s = Math.max(0, Math.floor((ms || 0) / 1000));
  const m = Math.floor(s / 60), rem = s % 60;
  return `${m}:${String(rem).padStart(2, '0')}`;
}

function cueTimeText(c, extraMs = 0) {
  const dur = c.duration_ms || 0;
  if (c.state === 'running' || c.state === 'paused') {
    const el = (c.elapsed_ms || 0) + (c.state === 'running' ? extraMs : 0);
    if (dur > 0) return `${fmtMs(el)} / ${fmtMs(Math.max(0, dur - el))}`;
    return fmtMs(el);
  }
  return dur > 0 ? fmtMs(dur) : '';
}

const collapsedGroups = new Set();
let lastState = null;
let lastStateAt = 0;

function render(state) {
  lastState = state;
  lastStateAt = performance.now();
  const mainEl = document.querySelector('main');
  const savedScrollTop = mainEl ? mainEl.scrollTop : 0;
  if (state.panel_layout) applyPanelLayout(state.panel_layout);
  $('showName').textContent = state.show_name || 'QCue LX Web Remote';
  $('pauseBtn').textContent = state.paused ? 'Resume [P]' : 'Pause [P]';

  const cueList = $('cueList');
  cueList.innerHTML = '';
  const cues = state.cues || [];
  if (!cues.length) {
    cueList.innerHTML = '<div class="empty-msg">No cues in show</div>';
  } else {
    for (const c of cues) {
      if (c.parent_id && collapsedGroups.has(c.parent_id)) continue;
      const row = document.createElement('div');
      row.className = 'cue-row';
      if (c.is_group) row.classList.add('group');
      if (c.parent_id) row.classList.add('child');
      if (c.state === 'running') row.classList.add('running');
      else if (c.state === 'paused') row.classList.add('paused');
      else if (c.is_standby) row.classList.add('standby');

      if (c.row_color && /^#[0-9a-f]{6}$/i.test(c.row_color) && c.state !== 'running' && c.state !== 'paused' && !c.is_standby) {
        row.style.backgroundColor = c.row_color;
        row.style.color = isLightHex(c.row_color) ? '#111111' : '#f2f5f9';
      }

      const num = document.createElement('span');
      num.className = 'cue-num';
      num.textContent = c.number ? `Q${c.number}` : '—';

      const nameWrap = document.createElement('div');
      nameWrap.className = 'cue-name-wrap';
      if (c.is_group) {
        const gbtn = document.createElement('button');
        gbtn.className = 'group-toggle';
        const isCol = collapsedGroups.has(c.id);
        gbtn.textContent = isCol ? '▸' : '▾';
        gbtn.addEventListener('click', (ev) => {
          ev.stopPropagation();
          if (collapsedGroups.has(c.id)) collapsedGroups.delete(c.id);
          else collapsedGroups.add(c.id);
          render(lastState);
        });
        nameWrap.appendChild(gbtn);
      }
      const name = document.createElement('span');
      name.className = 'cue-name';
      name.textContent = c.name || c.type;
      nameWrap.appendChild(name);

      const timeEl = document.createElement('span');
      timeEl.className = 'cue-time';
      timeEl.dataset.cueId = c.id;
      timeEl.textContent = cueTimeText(c, 0);

      const badge = document.createElement('span');
      badge.className = 'cue-badge';
      badge.textContent = c.state === 'running' ? 'RUN' : c.state === 'paused' ? 'PAUSE' : (c.is_standby ? 'NEXT' : c.type);

      let stopEl;
      if (c.state === 'running' || c.state === 'paused' || c.state === 'pre_wait' || c.state === 'post_wait') {
        stopEl = document.createElement('button');
        stopEl.className = 'cue-stop-x';
        stopEl.textContent = '×';
        stopEl.title = 'Fade out and stop cue';
        stopEl.addEventListener('click', (ev) => {
          ev.stopPropagation();
          post('/api/stop_cue', { cue_id: c.id });
        });
      } else {
        stopEl = document.createElement('span');
        stopEl.className = 'cue-stop-spacer';
      }

      row.append(num, nameWrap, timeEl, badge, stopEl);
      row.addEventListener('click', () => post('/api/standby', { cue_id: c.id }));
      cueList.appendChild(row);
    }
  }

  const cards = state.cards || { rows: 3, cols: 4, slots: [] };
  const grid = $('cardsGrid');
  grid.style.gridTemplateColumns = `repeat(${Math.max(1, cards.cols || 4)}, minmax(0, 1fr))`;
  grid.innerHTML = '';
  const slotMap = new Map();
  for (const s of (cards.slots || [])) slotMap.set(`${s.row},${s.col}`, s);
  const rows = Math.max(1, cards.rows || 3), cols = Math.max(1, cards.cols || 4);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const s = slotMap.get(`${r},${c}`);
      const btn = document.createElement('button');
      btn.className = 'card-btn';
      const lbl = document.createElement('span');
      lbl.className = 'card-label';
      if (!s || !s.cue_number) {
        btn.classList.add('empty');
        lbl.textContent = '—';
        btn.disabled = true;
      } else {
        const title = s.label || s.cue_name || 'Missing Cue';
        lbl.textContent = `Q${s.cue_number}\n${title}`;
        if (!s.cue_id) {
          btn.classList.add('missing');
          btn.disabled = true;
        } else {
          if (s.color && /^#[0-9a-f]{6}$/i.test(s.color)) {
            btn.style.backgroundColor = s.color;
            btn.style.color = isLightHex(s.color) ? '#111111' : '#f2f5f9';
            btn.style.borderColor = s.color;
          }
          if (s.state === 'running') { btn.classList.add('running'); btn.style.borderColor = '#3fb950'; btn.style.borderWidth = '2px'; }
          else if (s.state === 'paused') { btn.classList.add('paused'); btn.style.borderColor = '#e3a230'; btn.style.borderWidth = '2px'; }
          btn.addEventListener('click', () => post('/api/trigger', { cue_id: s.cue_id }));
        }
      }
      btn.appendChild(lbl);
      grid.appendChild(btn);
      fitCardText(btn, lbl);
    }
  }
  if (mainEl) mainEl.scrollTop = savedScrollTop;
}

async function refresh() {
  if (refreshInFlight) return;
  refreshInFlight = true;
  try {
    const res = await fetchWithTimeout('/api/state', { cache: 'no-store' }, 2000);
    if (!res.ok) throw new Error(res.statusText || `HTTP ${res.status}`);
    const data = await res.json();
    consecutiveFailures = 0;
    lastOkAt = Date.now();
    setConnected(true);
    render(data);
  } catch (e) {
    recordFailure(e && e.name === 'AbortError' ? 'Timed out' : 'Unreachable');
  } finally {
    refreshInFlight = false;
  }
}

setWeakSignal('Connecting…');
refresh();
setInterval(refresh, 1000);
setInterval(() => {
  if (!isConnected || !lastState || !lastState.cues) return;
  const extra = performance.now() - lastStateAt;
  for (const c of lastState.cues) {
    if (c.state !== 'running') continue;
    const el = document.querySelector(`.cue-time[data-cue-id="${CSS.escape(c.id)}"]`);
    if (el) el.textContent = cueTimeText(c, extra);
  }
}, 250);
</script>
</body>
</html>
"""

DEFAULT_PANEL_ORDER = ("cues", "cards")
DEFAULT_PANEL_EXPANDED = {"cues": True, "cards": False}


def normalize_panel_layout(raw: Any) -> dict[str, Any]:
    """Validate and normalize Web Remote panel order and expanded flags."""
    order: list[str] = []
    if isinstance(raw, dict) and isinstance(raw.get("order"), list):
        for item in raw["order"]:
            key = str(item).strip().lower()
            if key in DEFAULT_PANEL_ORDER and key not in order:
                order.append(key)
    for key in DEFAULT_PANEL_ORDER:
        if key not in order:
            order.append(key)

    expanded = dict(DEFAULT_PANEL_EXPANDED)
    if isinstance(raw, dict) and isinstance(raw.get("expanded"), dict):
        for key in DEFAULT_PANEL_ORDER:
            if key in raw["expanded"]:
                expanded[key] = bool(raw["expanded"][key])
    return {"order": order, "expanded": expanded}


class WebRemoteServer:
    """Background HTTP server exposing QCue LX transport, cue list, and cards to the LAN."""

    def __init__(
        self,
        engine: CueEngine,
        host: str = "0.0.0.0",
        port: int = 7774,
        panel_layout: dict[str, Any] | None = None,
        on_layout_changed: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self._engine = engine
        self.host = host
        self.port = port
        self._on_layout_changed = on_layout_changed
        self._layout_lock = threading.Lock()
        self._panel_layout = normalize_panel_layout(panel_layout)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def get_panel_layout(self) -> dict[str, Any]:
        with self._layout_lock:
            return {"order": list(self._panel_layout["order"]), "expanded": dict(self._panel_layout["expanded"])}

    def update_panel_layout(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._layout_lock:
            merged: dict[str, Any] = {"order": list(self._panel_layout["order"]), "expanded": dict(self._panel_layout["expanded"])}
            if isinstance(patch.get("order"), list):
                merged["order"] = patch["order"]
            if isinstance(patch.get("expanded"), dict):
                merged["expanded"].update(patch["expanded"])
            self._panel_layout = normalize_panel_layout(merged)
            snapshot = {"order": list(self._panel_layout["order"]), "expanded": dict(self._panel_layout["expanded"])}
        if self._on_layout_changed is not None:
            self._on_layout_changed(snapshot)
        return snapshot

    @property
    def is_running(self) -> bool:
        return self._httpd is not None

    @property
    def url(self) -> str:
        return f"http://{get_local_ip()}:{self.port}"

    def _build_state(self) -> dict[str, Any]:
        show = self._engine.show
        standby_id = self._engine.standby_cue_id
        now = self._engine._clock_ns()
        by_number: dict[str, Any] = {}
        cues_out: list[dict[str, Any]] = []
        any_paused = False
        any_running = False

        grouped_child_ids: set[str] = set()
        for cue in show.cues:
            if isinstance(cue, GroupCue):
                grouped_child_ids.update(cue.children)

        ordered: list[tuple[Any, str | None]] = []
        seen_ids: set[str] = set()
        for cue in show.cues:
            if cue.id in seen_ids or cue.id in grouped_child_ids:
                continue
            seen_ids.add(cue.id)
            ordered.append((cue, None))
            if isinstance(cue, GroupCue):
                for child_id in cue.children:
                    child = show.get_cue(child_id)
                    if child is not None and child.id not in seen_ids:
                        seen_ids.add(child.id)
                        ordered.append((child, cue.id))

        for cue, parent_id in ordered:
            rt = self._engine.get_runtime(cue.id)
            state = rt.state
            if state == CueState.PAUSED:
                any_paused = True
            elif state == CueState.RUNNING:
                any_running = True
            num = str(cue.number or "").strip()
            if num and num not in by_number:
                by_number[num] = (cue, state)
            is_active = state in (CueState.PRE_WAIT, CueState.RUNNING, CueState.PAUSED, CueState.POST_WAIT)
            cues_out.append(
                {
                    "id": cue.id,
                    "number": num,
                    "name": cue.name or "",
                    "type": str(getattr(cue, "type", "cue")),
                    "state": state.value.lower(),
                    "is_standby": cue.id == standby_id,
                    "row_color": str(getattr(cue, "row_color", None) or ""),
                    "elapsed_ms": int(rt.elapsed_ms(now)) if is_active else 0,
                    "duration_ms": int(effective_cue_duration_ms(cue)),
                    "is_group": isinstance(cue, GroupCue),
                    "parent_id": parent_id,
                    "child_count": len(cue.children) if isinstance(cue, GroupCue) else 0,
                }
            )

        cfg = show.cards_grid if isinstance(show.cards_grid, dict) else {}
        slots_out: list[dict[str, Any]] = []
        for slot in cfg.get("slots", []):
            try:
                num = str(slot.get("cue_number", "")).strip()
                match = by_number.get(num)
                slots_out.append(
                    {
                        "row": int(slot["row"]),
                        "col": int(slot["col"]),
                        "cue_number": num,
                        "label": str(slot.get("label", "")).strip(),
                        "color": str(slot.get("color", "")).strip(),
                        "cue_id": match[0].id if match else None,
                        "cue_name": match[0].name if match else "",
                        "state": match[1].value.lower() if match else "missing",
                    }
                )
            except (KeyError, TypeError, ValueError):
                continue

        return {
            "show_name": show.show_name,
            "standby_cue_id": standby_id,
            "paused": any_paused and not any_running,
            "cues": cues_out,
            "cards": {
                "rows": max(1, min(8, int(cfg.get("rows", 3)))),
                "cols": max(1, min(6, int(cfg.get("cols", 4)))),
                "slots": slots_out,
            },
            "panel_layout": self.get_panel_layout(),
        }

    def _toggle_pause_resume(self) -> None:
        active = list(self._engine.active_cue_ids())
        if not active:
            return
        states = {cid: self._engine.get_state(cid) for cid in active}
        has_running = any(st == CueState.RUNNING for st in states.values())
        if has_running:
            for cid, st in states.items():
                if st == CueState.RUNNING:
                    self._engine.pause_resume_cue(cid)
        else:
            for cid, st in states.items():
                if st == CueState.PAUSED:
                    self._engine.pause_resume_cue(cid)

    def start(self) -> str:
        if self._httpd is not None:
            return self.url

        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def _send_json(self, payload: dict[str, Any], code: int = 200) -> None:
                data = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _read_json(self) -> dict[str, Any]:
                length = int(self.headers.get("Content-Length", "0") or 0)
                if length <= 0:
                    return {}
                raw = self.rfile.read(length)
                try:
                    return json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    return {}

            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path in ("/", "/index.html"):
                    data = _INDEX_HTML.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                elif path == "/api/state":
                    self._send_json(server._build_state())
                else:
                    self._send_json({"error": "not_found"}, 404)

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                body = self._read_json()
                if path == "/api/go":
                    server._engine.go()
                    self._send_json({"ok": True})
                elif path == "/api/stop":
                    server._engine.panic()
                    self._send_json({"ok": True})
                elif path == "/api/stop_cue":
                    cue_id = str(body.get("cue_id", "")).strip()
                    if cue_id:
                        server._engine.fade_stop_cue(cue_id)
                    self._send_json({"ok": True})
                elif path == "/api/pause_resume":
                    server._toggle_pause_resume()
                    self._send_json({"ok": True})
                elif path == "/api/trigger":
                    cue_id = str(body.get("cue_id", "")).strip()
                    if cue_id:
                        server._engine.trigger_out_of_band(cue_id, source="web")
                    self._send_json({"ok": True})
                elif path == "/api/standby":
                    cue_id = str(body.get("cue_id", "")).strip()
                    if cue_id:
                        server._engine.set_standby(cue_id)
                    self._send_json({"ok": True})
                elif path == "/api/layout":
                    layout = server.update_panel_layout(body if isinstance(body, dict) else {})
                    self._send_json({"ok": True, "panel_layout": layout})
                else:
                    self._send_json({"error": "not_found"}, 404)

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.url

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        self._thread = None
