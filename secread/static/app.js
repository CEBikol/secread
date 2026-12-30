let FILES = [];
let ROOT = null;
let openSet = null;

const tree = document.getElementById('tree');
const q = document.getElementById('q');
const crumb = document.getElementById('crumb');
const viewer = document.getElementById('viewer');

const OPEN_KEY = 'secread-tree-open';
const enc = p => p.split('/').map(encodeURIComponent).join('/');

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

const tools = document.createElement('div');
tools.className = 'tree-tools';
tools.innerHTML = '<button id="btn-expand" title="развернуть всё">+</button>' +
  '<button id="btn-collapse" title="свернуть всё">-</button>' +
  '<span class="hint">FOLDERS</span>';
tree.parentNode.insertBefore(tools, tree);

function buildTree(files) {
  const root = {name: '', children: {}, files: []};
  for (const f of files) {
    const parts = f.path.split('/');
    let node = root;
    for (let i = 0; i < parts.length - 1; i++) {
      const seg = parts[i];
      if (!node.children[seg]) node.children[seg] = {name: seg, children: {}, files: []};
      node = node.children[seg];
    }
    node.files.push(f);
  }
  (function dedupe(n) {
    const pdfs = new Set(n.files.filter(f => f.kind === 'pdf').map(f => f.name.replace(/\.pdf$/i, '')));
    n.files = n.files.filter(f => !(f.kind === 'text' && pdfs.has(f.name.replace(/\.txt$/i, ''))));
    for (const c of Object.values(n.children)) dedupe(c);
  })(root);
  (function calc(n) {
    n.count = n.files.length;
    for (const c of Object.values(n.children)) n.count += calc(c);
    return n.count;
  })(root);
  return root;
}

function initOpen() {
  const saved = localStorage.getItem(OPEN_KEY);
  if (saved) { openSet = new Set(JSON.parse(saved)); return; }
  openSet = new Set();
  (function walk(n, prefix, depth) {
    for (const c of Object.values(n.children)) {
      const path = prefix ? prefix + '/' + c.name : c.name;
      if (depth < 1 || c.files.length > 0) openSet.add(path);
      walk(c, path, depth + 1);
    }
  })(ROOT, '', 0);
  saveOpen();
}

function saveOpen() {
  localStorage.setItem(OPEN_KEY, JSON.stringify(Array.from(openSet)));
}

function render() {
  const filter = q.value.trim().toLowerCase();
  tree.innerHTML = '';
  if (filter) { renderFlat(filter); return; }
  renderChildren(ROOT, '', 0);
  if (!tree.children.length) tree.innerHTML = '<div class="node empty">пусто</div>';
}

function renderChildren(node, prefix, depth) {
  const folders = Object.values(node.children).sort((a, b) => a.name.localeCompare(b.name));
  for (const f of folders) {
    const path = prefix ? prefix + '/' + f.name : f.name;
    const open = openSet.has(path);
    const row = document.createElement('div');
    row.className = 'node folder' + (open ? ' open' : '');
    row.style.paddingLeft = (8 + depth * 12) + 'px';
    row.innerHTML = '<span class="tw">' + (open ? '▾' : '▸') + '</span>' +
      '<span class="fname">' + escapeHtml(f.name) + '</span>' +
      '<span class="cnt">' + f.count + '</span>';
    row.onclick = () => {
      if (openSet.has(path)) openSet.delete(path); else openSet.add(path);
      saveOpen();
      render();
    };
    tree.appendChild(row);
    if (open) renderChildren(f, path, depth + 1);
  }
  const files = node.files.slice().sort((a, b) => a.name.localeCompare(b.name));
  for (const fl of files) {
    const a = document.createElement('a');
    a.className = 'node file';
    a.href = '#';
    a.style.paddingLeft = (8 + depth * 12 + 18) + 'px';
    a.innerHTML = '<span class="kind">' + fl.kind.toUpperCase() + '</span> ' + escapeHtml(fl.name);
    a.title = fl.path;
    a.onclick = () => { openFile(fl, a); return false; };
    tree.appendChild(a);
  }
}

function openFile(f, el) {
  viewer.src = '/view/' + enc(f.path);
  crumb.innerHTML = '<strong>//</strong> ' + escapeHtml(f.path);
  document.querySelectorAll('#tree a.on').forEach(x => x.classList.remove('on'));
  el.classList.add('on');
}

function renderFlat(filter) {
  let shown = 0;
  for (const f of FILES) {
    if (!f.name.toLowerCase().includes(filter) && !f.path.toLowerCase().includes(filter)) continue;
    shown++;
    const a = document.createElement('a');
    a.className = 'node file';
    a.href = '#';
    a.style.paddingLeft = '8px';
    a.innerHTML = '<span class="kind">' + f.kind.toUpperCase() + '</span> ' + escapeHtml(f.name);
    a.title = f.path;
    a.onclick = () => { openFile(f, a); return false; };
    tree.appendChild(a);
  }
  if (!shown) tree.innerHTML = '<div class="node empty">ничего не найдено</div>';
}

document.getElementById('btn-expand').onclick = () => {
  (function walk(n, prefix) {
    for (const c of Object.values(n.children)) {
      const path = prefix ? prefix + '/' + c.name : c.name;
      openSet.add(path);
      walk(c, path);
    }
  })(ROOT, '');
  saveOpen();
  render();
};

document.getElementById('btn-collapse').onclick = () => {
  openSet = new Set();
  saveOpen();
  render();
};

q.oninput = () => render();

async function loadIndex() {
  const r = await fetch('/api/index');
  const d = await r.json();
  FILES = d.files || [];
  ROOT = buildTree(FILES);
  if (!openSet) initOpen();
  render();
}

loadIndex();
