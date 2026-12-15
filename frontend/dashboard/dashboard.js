// GitSovereign — dashboard shell logic. View switching + evidence polling.
// No analytics, no external fetches beyond same-origin /api/* and local library.

const VIEWS = ['dashboard', 'builder', 'voice', 'repos', 'library', 'evidence'];

function switchView(name) {
  for (const v of VIEWS) {
    const el = document.getElementById(`view-${v}`);
    if (el) el.style.display = v === name ? '' : 'none';
  }
  document.querySelectorAll('.nav-item').forEach((el) => {
    el.classList.toggle('active', el.dataset.view === name);
  });
  if (name === 'library') {
    import('../library/library.js').then((m) => m.loadLibraryCatalog()).catch(() => {});
  }
}

document.querySelectorAll('.nav-item').forEach((el) => {
  el.addEventListener('click', () => switchView(el.dataset.view));
});

function renderSeal(status, reason) {
  const cls = status === 'allowed' ? 'seal' : 'seal denied';
  const label = status === 'allowed' ? 'VERIFIED' : 'DENIED';
  return `<span class="${cls}">${label} — ${reason}</span>`;
}

async function pollEvidence() {
  try {
    const res = await fetch('/api/evidence/recent');
    if (!res.ok) throw new Error('unreachable');
    const events = await res.json();
    document.getElementById('stat-evidence').textContent = `${events.length} events`;
    document.getElementById('net-status').textContent = 'connected';

    const feedHtml = events
      .slice(0, 8)
      .map(
        (e) => `
        <div class="evidence-row">
          <span>${e.action}</span>
          ${renderSeal(e.decision, e.reason)}
        </div>`
      )
      .join('');
    document.getElementById('dashboard-evidence-feed').innerHTML =
      feedHtml || '<p style="color:var(--muted)">No events yet.</p>';
    const full = document.getElementById('evidence-full-feed');
    if (full) full.innerHTML = feedHtml;
  } catch {
    document.getElementById('net-status').textContent = 'backend offline (local shell only)';
  }
}

document.getElementById('stat-runtime').textContent = navigator.onLine
  ? 'browser online'
  : 'browser offline';
pollEvidence();
setInterval(pollEvidence, 5000);

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('./service-worker.js').catch(() => {});
}

export { switchView };
