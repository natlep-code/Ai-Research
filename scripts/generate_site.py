#!/usr/bin/env python3
"""Génère un explorateur de fichiers statique pour GitHub Pages."""

import json
import shutil
from pathlib import Path

ROOT = Path('.')
OUT = Path('site')

# Dossiers / fichiers exclus de l'explorateur
IGNORE_NAMES = {'.git', '.github', 'site', 'node_modules', '__pycache__', 'venv', '.venv'}
IGNORE_FILES = {'.gitignore', '.gitattributes', '.DS_Store'}


def should_ignore(path: Path) -> bool:
    if path.name in IGNORE_NAMES or path.name in IGNORE_FILES:
        return True
    parts = path.relative_to(ROOT).parts
    return any(p in IGNORE_NAMES for p in parts)


def build_tree(path: Path):
    """Construit une arborescence récursive (JSON-sérialisable)."""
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

    # Copie physique des fichiers pour pouvoir les afficher / télécharger
    for src in ROOT.rglob('*'):
        if not src.is_file() or should_ignore(src):
            continue
        rel = src.relative_to(ROOT)
        dest = OUT / 'files' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(src, dest)
        except OSError as e:
            print(f"⚠️  Skip {src}: {e}")

    # Arborescence JSON
    tree = build_tree(ROOT)
    (OUT / 'tree.json').write_text(json.dumps(tree, ensure_ascii=False), encoding='utf-8')

    # Page HTML
    (OUT / 'index.html').write_text(INDEX_HTML, encoding='utf-8')
    print("✅ Site généré dans ./site")


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Explorateur de fichiers</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         display: flex; height: 100vh; background: #0d1117; color: #c9d1d9; }
  aside { width: 300px; background: #161b22; border-right: 1px solid #30363d;
          overflow-y: auto; padding: 12px; flex-shrink: 0; }
  main { flex: 1; overflow-y: auto; padding: 24px; }
  .node { cursor: pointer; padding: 4px 8px; border-radius: 6px; user-select: none;
          font-size: 14px; }
  .node:hover { background: #21262d; }
  .node.active { background: #1f6feb; color: #fff; }
  .folder > .children { margin-left: 14px; display: none; }
  .folder.open > .children { display: block; }
  .icon { margin-right: 6px; }
  .toggle { display: inline-block; width: 12px; color: #8b949e; }
  .breadcrumb { margin-bottom: 16px; color: #8b949e; font-size: 14px; }
  .breadcrumb a { color: #58a6ff; text-decoration: none; }
  .breadcrumb a:hover { text-decoration: underline; }
  .file-item { display: flex; justify-content: space-between; align-items: center;
               padding: 8px 12px; border-radius: 6px; margin-bottom: 4px;
               background: #161b22; border: 1px solid #21262d; }
  .file-item:hover { border-color: #30363d; }
  .file-item a { color: #58a6ff; text-decoration: none; }
  .file-item a:hover { text-decoration: underline; }
  .size { color: #8b949e; font-size: 12px; }
  pre { background: #161b22; padding: 16px; border-radius: 6px; overflow-x: auto;
        border: 1px solid #30363d; white-space: pre-wrap; word-wrap: break-word;
        font-family: ui-monospace, monospace; font-size: 13px; }
  h2 { margin-bottom: 16px; }
  .file-header { display: flex; justify-content: space-between; align-items: center;
                 margin-bottom: 16px; }
  button { background: #21262d; color: #c9d1d9; border: 1px solid #30363d;
           padding: 6px 12px; border-radius: 6px; cursor: pointer; }
  button:hover { background: #30363d; }
  img { max-width: 100%; border-radius: 6px; }
  .empty { color: #8b949e; }
</style>
</head>
<body>
<aside id="tree">
  <h3 style="margin-bottom:8px;color:#8b949e;font-size:12px;text-transform:uppercase;">Fichiers</h3>
  <div id="tree-content"></div>
</aside>
<main id="main"></main>

<script>
const BINARY_EXT = ['png','jpg','jpeg','gif','svg','ico','webp','bmp','pdf','zip','tar','gz',
                    'mp4','mp3','woff','woff2','ttf','eot','otf','exe','bin','iso'];
const IMAGE_EXT = ['png','jpg','jpeg','gif','svg','webp','bmp','ico'];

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
  .catch(err => {
    document.getElementById('main').innerHTML =
      '<p class="empty">Erreur de chargement : ' + esc(err) + '</p>';
  });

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
      head.innerHTML = '<span class="toggle">▶</span><span class="icon">📁</span>' + esc(item.name);
      head.onclick = e => {
        e.stopPropagation();
        wrap.classList.toggle('open');
        head.querySelector('.toggle').textContent = wrap.classList.contains('open') ? '▼' : '▶';
        setActive(head);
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
      node.innerHTML = '<span class="toggle"></span><span class="icon">📄</span>' + esc(item.name);
      node.onclick = e => {
        e.stopPropagation();
        setActive(node);
        viewFile(item.path);
      };
      frag.appendChild(node);
    }
  });
  return frag;
}

function setActive(el) {
  document.querySelectorAll('.node.active').forEach(n => n.classList.remove('active'));
  el.classList.add('active');
}

function findDir(items, path) {
  if (!path) return { children: items, name: '' };
  for (const it of items) {
    if (it.type === 'dir') {
      if (it.path === path) return it;
      const r = findDir(it.children || [], path);
      if (r) return r;
    }
  }
  return null;
}

function renderFolder(path) {
  currentPath = path;
  const dir = findDir(tree, path);
  const main = document.getElementById('main');

  const parts = path ? path.split('/') : [];
  let bc = '<a href="#" data-nav="">🏠 Racine</a>';
  let acc = '';
  parts.forEach(p => {
    acc = acc ? acc + '/' + p : p;
    bc += ' / <a href="#" data-nav="' + esc(acc) + '">' + esc(p) + '</a>';
  });

  let html = '<div class="breadcrumb">' + bc + '</div>';
  html += '<h2>' + (path ? esc(path) : 'Racine') + '</h2>';

  const kids = dir && dir.children ? dir.children : [];
  if (kids.length === 0) {
    html += '<p class="empty">Dossier vide</p>';
  } else {
    kids.forEach(it => {
      if (it.type === 'dir') {
        html += '<div class="file-item"><a href="#" data-nav="' + esc(it.path) + '">📁 ' + esc(it.name) + '</a></div>';
      } else {
        html += '<div class="file-item"><a href="#" data-view="' + esc(it.path) + '">📄 ' + esc(it.name) + '</a>'
             + '<span class="size">' + formatSize(it.size) + '</span></div>';
      }
    });
  }

  main.innerHTML = html;
  main.querySelectorAll('[data-nav]').forEach(a =>
    a.onclick = e => { e.preventDefault(); renderFolder(a.dataset.nav); });
  main.querySelectorAll('[data-view]').forEach(a =>
    a.onclick = e => { e.preventDefault(); viewFile(a.dataset.view); });
}

function formatSize(b) {
  if (b < 1024) return b + ' o';
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + ' Ko';
  return (b / 1024 / 1024).toFixed(1) + ' Mo';
}

async function viewFile(path) {
  const main = document.getElementById('main');
  const name = path.split('/').pop();
  const ext = (path.split('.').pop() || '').toLowerCase();
  const url = 'files/' + path.split('/').map(encodeURIComponent).join('/');
  const back = currentPath ? currentPath : '';

  main.innerHTML =
    '<div class="breadcrumb"><a href="#" id="back">← Retour</a></div>' +
    '<div class="file-header"><h2>' + esc(name) + '</h2>' +
    '<a href="' + url + '" download><button>⬇ Télécharger</button></a></div>' +
    '<div id="content" class="empty">Chargement…</div>';

  document.getElementById('back').onclick = e => {
    e.preventDefault();
    renderFolder(back);
  };

  const content = document.getElementById('content');

  if (IMAGE_EXT.includes(ext)) {
    content.innerHTML = '<img src="' + url + '" alt="' + esc(name) + '">';
    return;
  }

  if (BINARY_EXT.includes(ext)) {
    content.innerHTML = 'Aperçu non disponible — <a href="' + url + '">ouvrir le fichier</a>';
    return;
  }

  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const text = await res.text();
    const pre = document.createElement('pre');
    pre.textContent = text;
    content.innerHTML = '';
    content.appendChild(pre);
  } catch (e) {
    content.innerHTML = 'Impossible d\'afficher le fichier — <a href="' + url + '">télécharger</a>';
  }
}
</script>
</body>
</html>
"""


if __name__ == '__main__':
    main()
