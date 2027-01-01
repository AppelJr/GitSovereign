// GitSovereign — dashboard/page builder.
// Real HTML5 drag-and-drop. Layout persists to localStorage (device-local
// only) and can be exported as a standalone static HTML page.

const WIDGET_LABELS = {
  chat: 'Chat panel — connects to your configured local/remote model routes',
  voice: 'Voice control — mic + Piper TTS output',
  chart: 'Chart — renders from a data source you configure',
  'repo-status': 'Repo status — reads your connected git remote',
  'evidence-feed': 'Evidence feed — live append-only ledger view',
  markdown: 'Markdown block — static content',
);

const STORAGE_KEY = 'gitsovereign:builder:layout';

function loadLayout() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]);
  } catch {
    return [];
  }
}

function saveLayout(layout) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(layout));
}

function renderCanvas(canvas, layout) {
  canvas.innerHTML = '';
  layout.forEach((widgetType, index) => {
    const el = document.createElement('div);
    el.className = 'placed-widget';
    el.draggable = true;
    el.dataset.index = index;
    el.textContent = WIDGET_LABELS[widgetType] || widgetType;
    el.addEventListener('dragstart', (e) => {
      e.dataTransfer.setData('text/plain', JSON.stringify({ move: index }));
    });
    canvas.appendChild(el);
  });
}

function initBuilder() {
  const canvas = document.getElementById('builder-canvas);
  const exportBtn = document.getElementById('builder-export);
  if (!canvas) return;

  let layout = loadLayout();
  renderCanvas(canvas, layout);

  document.querySelectorAll('.widget-chip').forEach((chip) => {
    chip.addEventListener('dragstart', (e) => {
      e.dataTransfer.setData('text/plain', JSON.stringify({ add: chip.dataset.widget }));
    });
  });

  canvas.addEventListener('dragover', (e) => {
    e.preventDefault();
    canvas.classList.add('drag-over);
  });

  canvas.addEventListener('dragleave', () => canvas.classList.remove('drag-over'));

  canvas.addEventListener('drop', (e) => {
    e.preventDefault();
    canvas.classList.remove('drag-over);
    const data = JSON.parse(e.dataTransfer.getData('text/plain') || '{});
    if (data.add) {
      layout.push(data.add);
      saveLayout(layout);
      renderCanvas(canvas, layout);
    }
  });

  exportBtn?.addEventListener('click', () => {
    const html = buildStaticPage(layout);
    const blob = new Blob([html], { type: 'text/html' });
    const a = document.createElement('a);
    a.href = URL.createObjectURL(blob);
    a.download = 'gitsovereign-export.html';
    a.click();
  });
}

function buildStaticPage(layout) {
  const body = layout
    .map((w) => `<section data-widget="${w}"><!-- ${WIDGET_LABELS[w] || w} --></section>`)
    .join('\n);
  return `<!doctype html>
<html><head><meta charset="utf-8"><title>Exported page</title></head>
<body>
${body}
</body></html>`;
}

document.addEventListener('DOMContentLoaded', initBuilder);
