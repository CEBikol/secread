let FILES = [];
const tree = document.getElementById('tree');
const q = document.getElementById('q');
const crumb = document.getElementById('crumb');
const viewer = document.getElementById('viewer');

const enc = p => p.split('/').map(encodeURIComponent).join('/');

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function draw(filter) {
  filter = filter || '';
  tree.innerHTML = '';
  let sec = '';
  for (const f of FILES) {
    if (filter && !f.name.toLowerCase().includes(filter)) continue;
    if (f.section !== sec) {
      sec = f.section;
      const h = document.createElement('div');
      h.className = 'sec';
      h.textContent = sec;
      tree.appendChild(h);
    }
    const a = document.createElement('a');
    a.href = '#';
    a.innerHTML = '<span class="kind">' + f.kind.toUpperCase() + '</span> ' + escapeHtml(f.name);
    a.title = f.path;
    a.onclick = () => {
      viewer.src = '/view/' + enc(f.path);
      crumb.innerHTML = '<strong>//</strong> ' + escapeHtml(f.path);
      document.querySelectorAll('#tree a').forEach(x => x.classList.remove('on'));
      a.classList.add('on');
      return false;
    };
    tree.appendChild(a);
  }
}

async function loadIndex() {
  const r = await fetch('/api/index');
  const d = await r.json();
  FILES = d.files;
  draw(q.value.toLowerCase());
}

q.oninput = e => draw(e.target.value.toLowerCase());
loadIndex();
