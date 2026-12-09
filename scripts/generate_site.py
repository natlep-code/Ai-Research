#!/usr/bin/env python3
"""Generate a static file browser for GitHub Pages."""

import json
import shutil
from pathlib import Path

ROOT = Path('.')
OUT = Path('site')

IGNORE_NAMES = {'.git', '.github', 'site', 'node_modules', '__pycache__', 'venv', '.venv'}
IGNORE_FILES = {'.gitignore', '.gitattributes', '.DS_Store'}


def should_ignore(path: Path) -> bool:
    if path.name in IGNORE_NAMES or path.name in IGNORE_FILES:
        return True
    parts = path.relative_to(ROOT).parts
    return any(p in IGNORE_NAMES for p in parts)


def build_tree(path: Path):
    items = []
    try:
        entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return items

    for entry in entries:
        if should_ignore(entry):
            continue
        rel = entry.relative_to(ROOT).as_posix()
        if entry.is_dir():
            items.append({
                'name': entry.name,
                'type': 'dir',
                'path': rel,
                'children': build_tree(entry),
            })
        else:
            try:
                size = entry.stat().st_size
            except OSError:
                size = 0
            items.append({
                'name': entry.name,
                'type': 'file',
                'path': rel,
                'size': size,
            })
    return items


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / '.nojekyll').write_text('')

    for src in ROOT.rglob('*'):
        if not src.is_file() or should_ignore(src):
            continue
        rel = src.relative_to(ROOT)
        dest = OUT / 'files' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(src, dest)
        except OSError as e:
            print(f"Skip {src}: {e}")

    tree = build_tree(ROOT)
    (OUT / 'tree.json').write_text(json.dumps(tree, ensure_ascii=False), encoding='utf-8')
    (OUT / 'index.html').write_text(INDEX_HTML, encoding='utf-8')
    print("Site generated in ./site")


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>File Browser</title>
<script>
  (function () {
    try {
      var stored = localStorage.getItem('theme');
      var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
      var theme = stored || (prefersDark ? 'dark' : 'light');
      document.documentElement.setAttribute('data-theme', theme);
    } catch (e) {}
  })();
</script>
<style>
  :root,
  [data-theme="light"] {
    --bg: #ffffff;
    --bg-sidebar: #f6f8fa;
    --bg-code: #f6f8fa;
    --bg-elevated: #ffffff;
    --border: #d8dee4;
    --border-subtle: #eaeef2;
    --text: #1f2328;
    --text-muted: #656d76;
    --text-subtle: #8c959f;
    --accent: #0969da;
    --accent-hover: #0550ae;
    --accent-bg: #ddf4ff;
    --row-hover: #f6f8fa;
    --folder: #54aeff;
    --hover-bg: rgba(175, 184, 193, 0.2);
    --scrollbar-thumb: rgba(175, 184, 193, 0.5);
    --scrollbar-thumb-hover: rgba(140, 149, 159, 0.7);
    --shadow: 0 1px 3px rgba(31, 35, 40, 0.06);
  }

  [data-theme="dark"] {
    --bg: #0d1117;
    --bg-sidebar: #010409;
    --bg-code: #161b22;
    --bg-elevated: #161b22;
    --border: #30363d;
    --border-subtle: #21262d;
    --text: #e6edf3;
    --text-muted: #8b949e;
    --text-subtle: #6e7681;
    --accent: #58a6ff;
    --accent-hover: #79c0ff;
    --accent-bg: rgba(56, 139, 253, 0.15);
    --row-hover: #161b22;
    --folder: #58a6ff;
    --hover-bg: rgba(177, 186, 196, 0.12);
    --scrollbar-thumb: rgba(110, 118, 129, 0.5);
    --scrollbar-thumb-hover: rgba(110, 118, 129, 0.8);
    --shadow: 0 1px 3px rgba(1, 4, 9, 0.5);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    font-size: 14px;
    color: var(--text);
    background: var(--bg);
    display: flex;
    height: 100vh;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    transition: background-color 0.15s ease, color 0.15s ease;
  }

  /* ---------- Sidebar ---------- */
  aside {
    width: 280px;
    flex-shrink: 0;
    background: var(--bg-sidebar);
    border-right: 1px solid var(--border-subtle);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    transition: background-color 0.15s ease, border-color 0.15s ease;
  }
  .sidebar-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 16px;
    border-bottom: 1px solid var(--border-subtle);
    font-size: 12px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    gap: 8px;
  }
  .sidebar-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  .theme-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--bg-elevated);
    color: var(--text-muted);
    cursor: pointer;
    flex-shrink: 0;
    transition: background 0.1s, color 0.1s, border-color 0.1s;
  }
  .theme-toggle:hover { background: var(--row-hover); color: var(--text); }
  .theme-toggle svg { width: 15px; height: 15px; }
  .theme-toggle .icon-sun { display: none; }
  .theme-toggle .icon-moon { display: block; }
  [data-theme="dark"] .theme-toggle .icon-sun { display: block; }
  [data-theme="dark"] .theme-toggle .icon-moon { display: none; }

  .tree-scroll {
    flex: 1;
    overflow-y: auto;
    padding: 8px 8px 16px;
  }
  .folder > .children { margin-left: 12px; display: none; }
  .folder.open > .children { display: block; }
  .node {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 8px;
    border-radius: 6px;
    cursor: pointer;
    user-select: none;
    color: var(--text);
    font-size: 13.5px;
    white-space: nowrap;
    overflow: hidden;
  }
  .node:hover { background: var(--hover-bg); }
  .node.active { background: var(--accent-bg); color: var(--accent); }
  .node .chevron {
    width: 12px;
    height: 12px;
    flex-shrink: 0;
    transition: transform 0.15s;
    color: var(--text-subtle);
    display: flex;
    align-items: center;
  }
  .folder.open > .node > .chevron { transform: rotate(90deg); }
  .node .icon {
    width: 16px;
    height: 16px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    color: var(--text-subtle);
  }
  .node.active .icon { color: var(--accent); }
  .node .label {
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1;
  }

  /* ---------- Main ---------- */
  main {
    flex: 1;
    overflow-y: auto;
    padding: 24px 32px 48px;
  }
  .breadcrumb {
    font-size: 13px;
    color: var(--text-muted);
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 4px;
    flex-wrap: wrap;
  }
  .breadcrumb a {
    color: var(--accent);
    text-decoration: none;
    padding: 2px 6px;
    border-radius: 4px;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .breadcrumb a:hover { background: var(--accent-bg); }
  .breadcrumb .sep { color: var(--text-subtle); padding: 0 2px; }

  .page-title {
    font-size: 22px;
    font-weight: 600;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    gap: 10px;
    word-break: break-word;
  }
  .page-title .icon { color: var(--folder); flex-shrink: 0; }
  .page-subtitle {
    color: var(--text-muted);
    font-size: 13px;
    margin-bottom: 24px;
  }

  .file-list {
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    background: var(--bg-elevated);
    box-shadow: var(--shadow);
  }
  .file-row {
    display: flex;
    align-items: center;
    padding: 10px 16px;
    gap: 12px;
    border-bottom: 1px solid var(--border-subtle);
    cursor: pointer;
    text-decoration: none;
    color: var(--text);
  }
  .file-row:last-child { border-bottom: none; }
  .file-row:hover { background: var(--row-hover); }
  .file-row:hover .name { color: var(--accent); }
  .file-row .icon {
    width: 16px;
    height: 16px;
    color: var(--text-subtle);
    flex-shrink: 0;
    display: flex;
    align-items: center;
  }
  .file-row.dir .icon { color: var(--folder); }
  .file-row .name {
    flex: 1;
    font-size: 14px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .file-row .size {
    font-size: 12px;
    color: var(--text-subtle);
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
    flex-shrink: 0;
  }
  .file-row.dir .size { display: none; }

  .row-actions {
    display: flex;
    gap: 4px;
    opacity: 0;
    transition: opacity 0.1s;
    flex-shrink: 0;
  }
  .file-row:hover .row-actions { opacity: 1; }
  .file-row.dir .row-actions { display: none; }
  .row-action-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    border-radius: 5px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-subtle);
    cursor: pointer;
    transition: background 0.1s, color 0.1s, border-color 0.1s;
  }
  .row-action-btn:hover {
    background: var(--bg);
    border-color: var(--border);
    color: var(--text);
  }
  .row-action-btn.copied { color: var(--accent); border-color: var(--accent); }

  .empty {
    text-align: center;
    padding: 48px 24px;
    color: var(--text-muted);
    font-size: 14px;
    border: 1px dashed var(--border);
    border-radius: 8px;
  }

  /* ---------- File viewer ---------- */
  .viewer-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;
    gap: 16px;
    flex-wrap: wrap;
  }
  .viewer-title {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 20px;
    font-weight: 600;
    overflow: hidden;
    min-width: 0;
  }
  .viewer-title .icon { color: var(--text-subtle); flex-shrink: 0; }
  .viewer-title span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .viewer-actions { display: flex; gap: 8px; flex-shrink: 0; flex-wrap: wrap; }

  .btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--bg-elevated);
    color: var(--text);
    font-family: inherit;
    font-size: 13px;
    font-weight: 500;
    text-decoration: none;
    cursor: pointer;
    transition: background 0.1s, border-color 0.1s, color 0.1s;
  }
  .btn:hover { background: var(--row-hover); }
  .btn.copied { color: var(--accent); border-color: var(--accent); }
  .btn-primary {
    background: var(--accent);
    border-color: var(--accent);
    color: #ffffff;
  }
  .btn-primary:hover { background: var(--accent-hover); border-color: var(--accent-hover); }

  .content-wrap {
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    background: var(--bg-elevated);
    box-shadow: var(--shadow);
  }
  pre {
    padding: 16px 20px;
    background: var(--bg-code);
    color: var(--text);
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
    font-size: 13px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-wrap: break-word;
    overflow-x: auto;
    margin: 0;
  }
  .image-view { padding: 24px; text-align: center; background: var(--bg-code); }
  .image-view img { max-width: 100%; height: auto; border-radius: 4px; }

  .pdf-view {
    width: 100%;
    height: calc(100vh - 220px);
    min-height: 500px;
    background: var(--bg-code);
  }
  .pdf-view iframe {
    width: 100%;
    height: 100%;
    border: 0;
    display: block;
  }

  .binary-view {
    padding: 48px 24px;
    text-align: center;
    color: var(--text-muted);
    background: var(--bg-code);
    line-height: 2;
  }

  ::-webkit-scrollbar { width: 12px; height: 12px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb {
    background: var(--scrollbar-thumb);
    border-radius: 6px;
    border: 3px solid transparent;
    background-clip: content-box;
  }
  ::-webkit-scrollbar-thumb:hover {
    background: var(--scrollbar-thumb-hover);
    background-clip: content-box;
    border: 3px solid transparent;
  }
</style>
</head>
<body>

<aside>
  <div class="sidebar-header">
    <span class="sidebar-title">File Browser</span>
    <button class="theme-toggle" id="theme-toggle" aria-label="Toggle theme" title="Toggle theme">
      <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
      </svg>
      <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="4"/>
        <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/>
      </svg>
    </button>
  </div>
  <div class="tree-scroll"><div id="tree-content"></div></div>
</aside>

<main id="main"></main>

<script>
const ICONS = {
  folder: '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M1.75 3.5h4.1L7.35 5h6.9v7.25a1 1 0 0 1-1 1H2.75a1 1 0 0 1-1-1V3.5z"/></svg>',
  file: '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"><path d="M9.5 1.75H4.25a1 1 0 0 0-1 1v10.5a1 1 0 0 0 1 1h7.5a1 1 0 0 0 1-1V5z"/><path d="M9.5 1.75V5h3.5"/></svg>',
  chevron: '<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 3 7.5 6l-3 3"/></svg>',
  download: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2v8M4.5 7 8 10.5 11.5 7M3 13.5h10"/></svg>',
  back: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3 5 8l5 5"/></svg>',
  home: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round"><path d="M2 7 8 2l6 5M3.5 6v6.5a1 1 0 0 0 1 1h7a1 1 0 0 0 1-1V6"/></svg>',
  external: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2h4v4M14 2 8 8M13 10v3.5a.5.5 0 0 1-.5.5h-10a.5.5 0 0 1-.5-.5v-10a.5.5 0 0 1 .5-.5H6"/></svg>',
  link: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M7 9a3 3 0 0 0 4 0l2-2a3 3 0 0 0-4-4l-1 1"/><path d="M9 7a3 3 0 0 0-4 0L3 9a3 3 0 0 0 4 4l1-1"/></svg>',
  check: '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8.5 6.5 12 13 4.5"/></svg>',
};

const BINARY_EXT = ['zip','tar','gz','7z','rar','mp4','webm','mp3','wav','ogg','flac',
                    'woff','woff2','ttf','eot','otf','exe','dll','bin','iso','dmg','deb','rpm'];
const IMAGE_EXT  = ['png','jpg','jpeg','gif','svg','webp','bmp','ico','avif'];
const PDF_EXT    = ['pdf'];

let tree = [];
let currentPath = '';

const esc = s => String(s).replace(/[&<>"']/g, c =>
  ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]));

/* ---------- Theme toggle ---------- */

(function () {
  const btn = document.getElementById('theme-toggle');
  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('theme', next); } catch (e) {}
  });
})();

/* ---------- Raw URL helper ---------- */

function fileUrl(path) {
  return 'files/' + path.split('/').map(encodeURIComponent).join('/');
}

function absoluteFileUrl(path) {
  return new URL(fileUrl(path), window.location.href).href;
}

function copyToClipboard(text) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    return navigator.clipboard.writeText(text);
  }
  // Fallback
  return new Promise((resolve, reject) => {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      resolve();
    } catch (e) { reject(e); }
  });
}

function flashCopied(el) {
  if (!el) return;
  const original = el.innerHTML;
  el.classList.add('copied');
  el.innerHTML = ICONS.check;
  setTimeout(() => {
    el.classList.remove('copied');
    el.innerHTML = original;
  }, 1200);
}

/* ---------- Load manifest ---------- */

fetch('tree.json')
  .then(r => r.json())
  .then(data => {
    tree = data;
    renderTree();
    renderFolder('');
  })
  .catch(() => {
    document.getElementById('main').innerHTML =
      '<div class="empty">Failed to load repository manifest.</div>';
  });

/* ---------- Sidebar tree ---------- */

function renderTree() {
  const c = document.getElementById('tree-content');
  c.innerHTML = '';
  c.appendChild(buildNodes(tree));
}

function buildNodes(items) {
  const frag = document.createDocumentFragment();
  items.forEach(item => {
    if (item.type === 'dir') {
      const wrap = document.createElement('div');
      wrap.className = 'folder';
      const head = document.createElement('div');
      head.className = 'node';
      head.dataset.path = item.path;
      head.innerHTML =
        '<span class="chevron">' + ICONS.chevron + '</span>' +
        '<span class="icon">' + ICONS.folder + '</span>' +
        '<span class="label">' + esc(item.name) + '</span>';
      head.onclick = e => {
        e.stopPropagation();
        wrap.classList.toggle('open');
        setActiveByPath(item.path);
        renderFolder(item.path, { expandSelf: false });
      };
      const kids = document.createElement('div');
      kids.className = 'children';
      kids.appendChild(buildNodes(item.children || []));
      wrap.appendChild(head);
      wrap.appendChild(kids);
      frag.appendChild(wrap);
    } else {
      const node = document.createElement('div');
      node.className = 'node';
      node.dataset.path = item.path;
      node.innerHTML =
        '<span class="chevron"></span>' +
        '<span class="icon">' + ICONS.file + '</span>' +
        '<span class="label">' + esc(item.name) + '</span>';
      node.onclick = e => {
        e.stopPropagation();
        setActiveByPath(item.path);
        viewFile(item.path);
      };
      frag.appendChild(node);
    }
  });
  return frag;
}

function setActiveByPath(path) {
  document.querySelectorAll('.node.active').forEach(n => n.classList.remove('active'));
  if (!path) return;
  document.querySelectorAll('.node[data-path]').forEach(n => {
    if (n.dataset.path === path) n.classList.add('active');
  });
}

function expandToPath(path, includeSelf) {
  if (!path) return;
  const parts = path.split('/');
  let acc = '';
  parts.forEach((p, i) => {
    acc = acc ? acc + '/' + p : p;
    const isSelf = (i === parts.length - 1);
    if (!includeSelf && isSelf) return;
    document.querySelectorAll('.folder').forEach(f => {
      const head = f.querySelector(':scope > .node');
      if (head && head.dataset.path === acc) f.classList.add('open');
    });
  });
}

/* ---------- Main content ---------- */

function findDir(items, path) {
  if (!path) return { children: items };
  for (const it of items) {
    if (it.type !== 'dir') continue;
    if (it.path === path) return it;
    const r = findDir(it.children || [], path);
    if (r) return r;
  }
  return null;
}

function buildBreadcrumb(path) {
  const parts = path ? path.split('/') : [];
  let html = '<a href="#" data-nav="">' + ICONS.home + 'Root</a>';
  let acc = '';
  parts.forEach(p => {
    acc = acc ? acc + '/' + p : p;
    html += '<span class="sep">/</span><a href="#" data-nav="' + esc(acc) + '">' + esc(p) + '</a>';
  });
  return html;
}

function formatSize(b) {
  if (b < 1024) return b + ' B';
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + ' KB';
  if (b < 1024 * 1024 * 1024) return (b / 1024 / 1024).toFixed(1) + ' MB';
  return (b / 1024 / 1024 / 1024).toFixed(2) + ' GB';
}

function renderFolder(path, opts) {
  opts = opts || {};
  const expandSelf = opts.expandSelf !== false;

  currentPath = path;
  const dir = findDir(tree, path);
  const kids = dir && dir.children ? dir.children : [];

  const folders = kids.filter(k => k.type === 'dir').length;
  const files   = kids.filter(k => k.type === 'file').length;
  const parts = [];
  if (folders) parts.push(folders + ' folder' + (folders > 1 ? 's' : ''));
  if (files)   parts.push(files + ' file' + (files > 1 ? 's' : ''));
  const subtitle = parts.length ? parts.join('  •  ') : 'Empty folder';

  const title = path ? path.split('/').pop() : 'Root';

  let html = '<div class="breadcrumb">' + buildBreadcrumb(path) + '</div>';
  html += '<div class="page-title"><span class="icon">' + ICONS.folder + '</span>' + esc(title) + '</div>';
  html += '<div class="page-subtitle">' + subtitle + '</div>';

  if (kids.length === 0) {
    html += '<div class="empty">This folder is empty.</div>';
  } else {
    html += '<div class="file-list">';
    kids.forEach(it => {
      if (it.type === 'dir') {
        html += '<a href="#" class="file-row dir" data-nav="' + esc(it.path) + '">' +
                  '<span class="icon">' + ICONS.folder + '</span>' +
                  '<span class="name">' + esc(it.name) + '</span>' +
                  '<span class="size"></span>' +
                '</a>';
      } else {
        html += '<a href="' + fileUrl(it.path) + '" class="file-row" data-view="' + esc(it.path) + '">' +
                  '<span class="icon">' + ICONS.file + '</span>' +
                  '<span class="name">' + esc(it.name) + '</span>' +
                  '<span class="size">' + formatSize(it.size) + '</span>' +
                  '<span class="row-actions">' +
                    '<button type="button" class="row-action-btn copy-link" ' +
                      'data-raw="' + esc(absoluteFileUrl(it.path)) + '" ' +
                      'title="Copy raw link">' + ICONS.link + '</button>' +
                  '</span>' +
                '</a>';
      }
    });
    html += '</div>';
  }

  const main = document.getElementById('main');
  main.innerHTML = html;
  main.scrollTop = 0;

  attachNavHandlers(main);
  setActiveByPath(path);
  expandToPath(path, expandSelf);
}

function attachNavHandlers(root) {
  root.querySelectorAll('[data-nav]').forEach(el => {
    el.onclick = e => { e.preventDefault(); renderFolder(el.dataset.nav); };
  });
  root.querySelectorAll('[data-view]').forEach(el => {
    el.onclick = e => { e.preventDefault(); viewFile(el.dataset.view); };
  });
  root.querySelectorAll('.copy-link').forEach(el => {
    el.onclick = e => {
      e.preventDefault();
      e.stopPropagation();
      copyToClipboard(el.dataset.raw).then(() => flashCopied(el)).catch(() => {});
    };
  });
}

/* ---------- File viewer ---------- */

async function viewFile(path) {
  const main = document.getElementById('main');
  const parts = path.split('/');
  const name = parts.pop();
  const parentPath = parts.join('/');
  const ext = (name.split('.').pop() || '').toLowerCase();
  const url = fileUrl(path);
  const rawUrl = absoluteFileUrl(path);

  let html = '<div class="breadcrumb">' + buildBreadcrumb(parentPath) + '</div>';
  html += '<div class="viewer-header">' +
            '<div class="viewer-title"><span class="icon">' + ICONS.file + '</span>' +
              '<span>' + esc(name) + '</span></div>' +
            '<div class="viewer-actions">' +
              '<a href="#" class="btn" id="btn-back">' + ICONS.back + 'Back</a>' +
              '<button type="button" class="btn" id="btn-copy" data-raw="' + esc(rawUrl) + '">' +
                ICONS.link + 'Copy link</button>' +
              '<a href="' + url + '" target="_blank" rel="noopener" class="btn">' +
                ICONS.external + 'Raw</a>' +
              '<a href="' + url + '" download class="btn btn-primary">' +
                ICONS.download + 'Download</a>' +
            '</div>' +
          '</div>';
  html += '<div class="content-wrap" id="content"></div>';

  main.innerHTML = html;
  main.scrollTop = 0;

  attachNavHandlers(main);
  setActiveByPath(parentPath);
  expandToPath(parentPath, true);

  document.getElementById('btn-back').onclick = e => {
    e.preventDefault();
    renderFolder(parentPath);
  };

  const copyBtn = document.getElementById('btn-copy');
  copyBtn.onclick = e => {
    e.preventDefault();
    copyToClipboard(rawUrl).then(() => {
      copyBtn.classList.add('copied');
      const original = copyBtn.innerHTML;
      copyBtn.innerHTML = ICONS.check + 'Copied';
      setTimeout(() => {
        copyBtn.classList.remove('copied');
        copyBtn.innerHTML = original;
      }, 1400);
    }).catch(() => {});
  };

  const content = document.getElementById('content');

  if (IMAGE_EXT.includes(ext)) {
    const wrap = document.createElement('div');
    wrap.className = 'image-view';
    const img = document.createElement('img');
    img.src = url;
    img.alt = name;
    wrap.appendChild(img);
    content.appendChild(wrap);
    return;
  }

  if (PDF_EXT.includes(ext)) {
    const wrap = document.createElement('div');
    wrap.className = 'pdf-view';
    const iframe = document.createElement('iframe');
    iframe.src = url;
    iframe.title = name;
    wrap.appendChild(iframe);
    content.appendChild(wrap);
    return;
  }

  if (BINARY_EXT.includes(ext)) {
    content.innerHTML = '<div class="binary-view">Preview not available for this file type.<br>' +
      '<a href="' + url + '" target="_blank" rel="noopener" class="btn">' + ICONS.external + 'Open raw</a> ' +
      '<a href="' + url + '" download class="btn">' + ICONS.download + 'Download file</a></div>';
    return;
  }

  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const text = await res.text();
    const pre = document.createElement('pre');
    pre.textContent = text;
    content.appendChild(pre);
  } catch (err) {
    content.innerHTML = '<div class="binary-view">Unable to display this file.<br>' +
      '<a href="' + url + '" target="_blank" rel="noopener" class="btn">' + ICONS.external + 'Open raw</a> ' +
      '<a href="' + url + '" download class="btn">' + ICONS.download + 'Download</a></div>';
  }
}
</script>

</body>
</html>
"""


if __name__ == '__main__':
    main()
