#!/usr/bin/env python3
"""Génère un explorateur de fichiers statique pour GitHub Pages."""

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
    print("Site généré dans ./site")


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Explorateur de fichiers</title>
<style>
  :root {
    --bg: #ffffff;
    --bg-sidebar: #f6f8fa;
    --bg-code: #f6f8fa;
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
    --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; }
  body {
    font-family: var(--sans);
    font-size: 14px;
    color: var(--text);
    background: var(--bg);
    display: flex;
    height: 100vh;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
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
  }
  .sidebar-header {
    padding: 16px 16px 12px;
    border-bottom: 1px solid var(--border-subtle);
    font-size: 12px;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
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
  .node:hover { background: rgba(175, 184, 193, 0.2); }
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
    background: var(--bg);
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
    font-family: var(--mono);
    flex-shrink: 0;
  }
  .file-row.dir .size { display: none; }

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
  .viewer-actions { display: flex; gap: 8px; flex-shrink: 0; }

  .btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 13px;
    font-weight: 500;
    text-decoration: none;
    cursor: pointer;
    transition: background 0.1s;
  }
  .btn:hover { background: var(--row-hover); }
  .btn-primary {
    background: var(--accent);
    border-color: var(--accent);
    color: #fff;
  }
  .btn-primary:hover { background: var(--accent-hover); border-color: var(--accent-hover); }

  .content-wrap {
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    background: var(--bg);
  }
  pre {
    padding: 16px 20px;
    background: var(--bg-code);
    font-family: var(--mono);
    font-size: 13px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-wrap: break-word;
    overflow-x: auto;
    margin: 0;
  }
  .image-view { padding: 24px; text-align: center; background: var(--bg-code); }
  .image-view img { max-width: 100%; height: auto; border-radius: 4px; }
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
    background: rgba(175, 184, 193, 0.5);
    border-radius: 6px;
    border: 3px solid transparent;
    background-clip: content-box;
  }
  ::-webkit-scrollbar-thumb:hover {
    background: rgba(140, 149, 159, 0.7);
    background-clip: content-box;
    border: 3px solid transparent;
  }
</style>
</head>
<body>

<aside>
  <div class="sidebar-header">Explorateur de fichiers</div>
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
};

const BINARY_EXT = ['png','jpg','jpeg','gif','svg','ico','webp','bmp','pdf','zip','tar','gz',
                    'mp4','mp3','woff','woff2','ttf','eot','otf','exe','bin','iso'];
const IMAGE_EXT  = ['png','jpg','jpeg','gif','svg','webp','bmp','ico'];

let tree = [];
let currentPath = '';

const esc = s => String(s).replace(/[&<>"']/g, c =>
  ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]));

fetch('tree.json')
  .then(r => r.json())
  .then(data => {
    tree = data;
    renderTree();
    renderFolder('');
  })
  .catch(() => {
    document.getElementById('main').innerHTML =
      '<div class="empty">Impossible de charger le manifeste du dépôt.</div>';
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
        renderFolder(item.path);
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

function expandToPath(path) {
  if (!path) return;
  const parts = path.split('/');
  let acc = '';
  parts.forEach(p => {
    acc = acc ? acc + '/' + p : p;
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
  let html = '<a href="#" data-nav="">' + ICONS.home + 'Racine</a>';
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

function fileUrl(path) {
  return 'files/' + path.split('/').map(encodeURIComponent).join('/');
}

function renderFolder(path) {
  currentPath = path;
  const dir = findDir(tree, path);
  const kids = dir && dir.children ? dir.children : [];

  const folders = kids.filter(k => k.type === 'dir').length;
  const files   = kids.filter(k => k.type === 'file').length;
  let subtitle;
  if (!folders && !files)       subtitle = 'Dossier vide';
  else if (folders && files)    subtitle = folders + ' dossier' + (folders > 1 ? 's' : '') +
                                          ' • ' + files + ' fichier' + (files > 1 ? 's' : '');
  else if (folders)             subtitle = folders + ' dossier' + (folders > 1 ? 's' : '');
  else                          subtitle = files + ' fichier' + (files > 1 ? 's' : '');

  const title = path ? path.split('/').pop() : 'Racine';

  let html = '<div class="breadcrumb">' + buildBreadcrumb(path) + '</div>';
  html += '<div class="page-title"><span class="icon">' + ICONS.folder + '</span>' + esc(title) + '</div>';
  html += '<div class="page-subtitle">' + subtitle + '</div>';

  if (kids.length === 0) {
    html += '<div class="empty">Ce dossier ne contient aucun élément.</div>';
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
  expandToPath(path);
}

function attachNavHandlers(root) {
  root.querySelectorAll('[data-nav]').forEach(el => {
    el.onclick = e => { e.preventDefault(); renderFolder(el.dataset.nav); };
  });
  root.querySelectorAll('[data-view]').forEach(el => {
    el.onclick = e => { e.preventDefault(); viewFile(el.dataset.view); };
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

  let html = '<div class="breadcrumb">' + buildBreadcrumb(parentPath) + '</div>';
  html += '<div class="viewer-header">' +
            '<div class="viewer-title"><span class="icon">' + ICONS.file + '</span>' +
              '<span>' + esc(name) + '</span></div>' +
            '<div class="viewer-actions">' +
              '<a href="#" class="btn" id="btn-back">' + ICONS.back + 'Retour</a>' +
              '<a href="' + url + '" download class="btn btn-primary">' + ICONS.download + 'Télécharger</a>' +
            '</div>' +
          '</div>';
  html += '<div class="content-wrap" id="content"></div>';

  main.innerHTML = html;
  main.scrollTop = 0;

  attachNavHandlers(main);
  setActiveByPath(parentPath);
  expandToPath(parentPath);

  document.getElementById('btn-back').onclick = e => {
    e.preventDefault();
    renderFolder(parentPath);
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

  if (BINARY_EXT.includes(ext)) {
    content.innerHTML = '<div class="binary-view">Aperçu non disponible pour ce type de fichier.<br>' +
      '<a href="' + url + '" download class="btn">' + ICONS.download + 'Télécharger le fichier</a></div>';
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
    content.innerHTML = '<div class="binary-view">Impossible d\'afficher le fichier.<br>' +
      '<a href="' + url + '" download class="btn">' + ICONS.download + 'Télécharger</a></div>';
  }
}
</script>

</body>
</html>
"""


if __name__ == '__main__':
    main()
