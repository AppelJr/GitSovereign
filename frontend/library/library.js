// GitSovereign — first-party Library browser.
// Loads local catalog.json only. No CDN. No third-party viewers.

async function loadLibraryCatalog() {
  const root = document.getElementById('library-root');
  if (!root) return;
  try {
    const res = await fetch('library/catalog.json', { cache: 'no-store' });
    if (!res.ok) throw new Error(`catalog HTTP ${res.status}`);
    const catalog = await res.json();
    root.innerHTML = renderCatalog(catalog);
  } catch (err) {
    root.innerHTML = `<p style="color:var(--muted)">Library catalog unavailable: ${String(err.message || err)}. File is first-party at frontend/library/catalog.json.</p>`;
  }
}

function renderCatalog(catalog) {
  const categories = catalog.categories || [];
  const header = `
    <p style="color:var(--muted); margin-bottom:16px">
      Updated ${catalog.updated || '—'} · schema ${catalog.schema || '—'}
      <br/>${catalog.note || ''}
    </p>`;
  const body = categories
    .map((cat) => {
      const rows = (cat.entries || [])
        .map(
          (e) => `
          <div class="evidence-row" style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap">
            <div>
              <strong>${escapeHtml(e.name)}</strong>
              <div style="color:var(--muted); font-size:0.9em">${escapeHtml(e.role || '')}</div>
              ${e.note ? `<div style="color:var(--muted); font-size:0.85em">${escapeHtml(e.note)}</div>` : ''}
            </div>
            <span class="seal">${escapeHtml(e.visibility || 'unknown')}</span>
          </div>`
        )
        .join('');
      return `
        <div class="panel" style="margin-bottom:14px">
          <h2>${escapeHtml(cat.label || cat.id)}</h2>
          ${rows || '<p style="color:var(--muted)">Empty category</p>'}
        </div>`;
    })
    .join('');
  return header + body;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export { loadLibraryCatalog };
