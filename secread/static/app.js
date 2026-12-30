let FILES = [];
const tree = document.getElementById('tree');
const q = document.getElementById('q');
const crumb = document.getElementById('crumb');
const viewer = document.getElementById('viewer');
const rlist = document.getElementById('rlist');

const enc = p => p.split('/').map(encodeURIComponent).join('/');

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

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

async function loadIndex(rebuild) {
  const r = await fetch('/api/index' + (rebuild ? '?rebuild=1' : ''));
  const d = await r.json();
  FILES = d.files;
  draw(q.value.toLowerCase());
}

async function loadRepos(fetchRemote) {
  rlist.className = 'repos-body loading';
  rlist.textContent = 'checking...';
  const r = await fetch('/api/repos' + (fetchRemote ? '?fetch=1' : ''));
  const d = await r.json();
  rlist.className = 'repos-body';
  if (!d.repos.length) {
    rlist.innerHTML = '<div class="rrow"><span>no repos</span></div>';
    return;
  }
  rlist.innerHTML = d.repos.map(r => {
    const label = r.status === 'fresh' ? 'up to date'
                : r.status === 'behind' ? 'behind ' + r.behind
                : r.status;
    return '<div class="rrow">' +
      '<span>' + escapeHtml(r.name) + '</span>' +
      '<span class="state ' + r.status + '">' + label + '</span>' +
    '</div>';
  }).join('');
}

async function updateRepos(pull) {
  rlist.className = 'repos-body loading';
  rlist.textContent = pull ? 'pulling...' : 'checking updates...';
  const r = await fetch('/api/repos/update' + (pull ? '?pull=1' : ''), { method: 'POST' });
  await r.json();
  await loadRepos(false);
}

document.getElementById('btn-refresh').onclick = () => loadIndex(true);
document.getElementById('btn-check').onclick = () => loadRepos(true);
document.getElementById('btn-pull').onclick = () => updateRepos(true);
q.oninput = e => draw(e.target.value.toLowerCase());

loadIndex();
loadRepos(false);
