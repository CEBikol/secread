function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById('tab-' + tab.dataset.tab).classList.add('active');
    loadTab(tab.dataset.tab);
  });
});

function loadTab(name) {
  if (name === 'repos') loadRepos(false);
  if (name === 'index') loadIndex();
  if (name === 'cron') loadCron();
  if (name === 'system') loadSystem();
}

async function loadRepos(doFetch) {
  const box = document.getElementById('repos-list');
  box.innerHTML = '<div class="card">проверка...</div>';
  const r = await fetch('/admin/api/repos?fetch=' + (doFetch ? '1' : '0'));
  const d = await r.json();
  if (!d.repos.length) { box.innerHTML = '<div class="empty">репозиториев нет</div>'; return; }
  box.innerHTML = d.repos.map(x => {
    const label = x.status === 'fresh' ? 'актуально'
      : x.status === 'behind' ? 'позади на ' + x.behind
      : x.status;
    return '<div class="repo-card"><span class="state ' + esc(x.status) + '">' + esc(label) + '</span>' +
      '<span class="name">' + esc(x.name) + '</span>' +
      '<div class="meta">ветка ' + esc(x.branch || '?') +
      ' | коммит ' + esc((x.last_commit_date || '?').slice(0, 10)) +
      ' | ' + esc(x.last_commit_subject || '') + '</div></div>';
  }).join('');
}

async function loadIndex() {
  const box = document.getElementById('index-info');
  box.textContent = 'загрузка...';
  const r = await fetch('/admin/api/index');
  const d = await r.json();
  box.innerHTML = 'файлов: ' + esc(d.count) + '<br>путь: ' + esc(d.root) +
    '<br>собран: ' + esc(d.generated);
}

async function loadCron() {
  const box = document.getElementById('cron-list');
  box.textContent = 'загрузка...';
  const r = await fetch('/admin/api/cron');
  const d = await r.json();
  if (!d.installed.length) {
    box.innerHTML = '<div class="empty">задачи не установлены. доступны пресеты: ' +
      esc(d.available.join(', ')) + '</div>';
    return;
  }
  box.innerHTML = d.installed.map(t =>
    '<div class="card"><strong>' + esc(t.name) + '</strong> ' + esc(t.schedule) +
    '<br>' + esc(t.line) + '</div>').join('');
}

async function loadSystem() {
  const box = document.getElementById('system-info');
  const r = await fetch('/admin/api/system');
  const d = await r.json();
  box.innerHTML = 'библиотека: ' + esc(d.lib_dir) +
    '<br>пользователь: ' + esc(d.user || '?') +
    '<br>вход: ' + esc(d.login_time || '?') +
    '<br>сессия до: ' + esc(d.expiry || '?') +
    '<br>время сервера: ' + esc(d.server_time);
}

document.getElementById('btn-check').addEventListener('click', () => loadRepos(true));

document.getElementById('btn-pull').addEventListener('click', async (e) => {
  const btn = e.target;
  btn.disabled = true; btn.textContent = 'подтягиваю...';
  await fetch('/admin/api/repos/update', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({pull: true})});
  btn.disabled = false; btn.textContent = 'Подтянуть все (pull)';
  loadRepos(false);
});

document.getElementById('btn-rebuild').addEventListener('click', async (e) => {
  const btn = e.target;
  btn.disabled = true; btn.textContent = 'пересобираю...';
  await fetch('/admin/api/index/rebuild', {method: 'POST'});
  btn.disabled = false; btn.textContent = 'Пересобрать индекс';
  loadIndex();
});

document.getElementById('btn-cron-install').addEventListener('click', async () => {
  if (!confirm('Установить все cron-задачи secread?')) return;
  await fetch('/admin/api/cron/install', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  loadCron();
});

document.getElementById('btn-cron-uninstall').addEventListener('click', async () => {
  if (!confirm('Удалить все cron-задачи secread из crontab?')) return;
  await fetch('/admin/api/cron/uninstall', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  loadCron();
});

loadRepos(false);
