'use strict';

/* ============================================================
   MedSec — Questionnaire Autoresponder
   Vanilla JS SPA. No build step, no external dependencies.
   Coded strictly against docs/api-contract.md.
   ============================================================ */

/* ---------------------------------------------------------
   Small DOM helpers
   --------------------------------------------------------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') node.className = v;
    else if (k === 'html') node.innerHTML = v;
    else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) node.setAttribute(k, v);
  }
  for (const child of [].concat(children)) {
    if (child === null || child === undefined) continue;
    node.appendChild(typeof child === 'string' ? document.createTextNode(child) : child);
  }
  return node;
}

function escapeHtml(str) {
  return String(str ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

function fmtInt(n) {
  return Number.isFinite(n) ? n.toLocaleString('en-US') : '—';
}

function fmtPct(n, digits = 0) {
  return Number.isFinite(n) ? `${(n * 100).toFixed(digits)}%` : '—';
}

function fmtDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' });
}

function debounce(fn, ms) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

/* ---------------------------------------------------------
   API layer
   --------------------------------------------------------- */
class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function apiRequest(path, options = {}) {
  let res;
  try {
    res = await fetch(path, options);
  } catch (networkErr) {
    throw new ApiError(`Couldn't reach the server at ${path}. Is the backend running?`);
  }
  if (!res.ok) {
    let detail = '';
    try {
      const body = await res.clone().json();
      detail = body && (body.detail || body.message || body.error);
    } catch (_) { /* not JSON, ignore */ }
    throw new ApiError(
      `Request to ${path} failed (${res.status} ${res.statusText})${detail ? ': ' + detail : ''}`,
      res.status
    );
  }
  return res;
}

async function apiJson(path, options = {}) {
  const res = await apiRequest(path, options);
  return res.json();
}

const Api = {
  health: () => apiJson('/api/health'),
  listRuns: () => apiJson('/api/runs'),
  getRun: (runId) => apiJson(`/api/runs/${encodeURIComponent(runId)}`),
  createRunFromFile: (file, cols) => {
    const fd = new FormData();
    fd.append('file', file);
    if (cols.question_col) fd.append('question_col', cols.question_col);
    if (cols.section_col) fd.append('section_col', cols.section_col);
    if (cols.id_col) fd.append('id_col', cols.id_col);
    return apiJson('/api/runs', { method: 'POST', body: fd });
  },
  createRunFromSample: () => apiJson('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ use_sample: true })
  }),
  getAnswers: (runId, { route, status } = {}) => {
    const params = new URLSearchParams();
    if (route) params.set('route', route);
    if (status) params.set('status', status);
    const qs = params.toString();
    return apiJson(`/api/runs/${encodeURIComponent(runId)}/answers${qs ? '?' + qs : ''}`);
  },
  submitReview: (answerId, payload) => apiJson(`/api/answers/${encodeURIComponent(answerId)}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }),
  metrics: () => apiJson('/api/metrics'),
  exportRun: (runId) => apiRequest(`/api/runs/${encodeURIComponent(runId)}/export`)
};

/* ---------------------------------------------------------
   Global state
   --------------------------------------------------------- */
const state = {
  view: 'dashboard',
  runs: [],
  runsLoaded: false,
  metrics: null,
  selectedRunId: null,
  answers: [],
  filters: { route: '', status: '' },
  reviewerName: localStorage.getItem('medsec.reviewerName') || ''
};

/* ---------------------------------------------------------
   Error banner / toasts
   --------------------------------------------------------- */
const errorBanner = $('#error-banner');
const errorBannerText = $('#error-banner-text');
let errorBannerTimer = null;

function showGlobalError(message) {
  errorBannerText.textContent = message;
  errorBanner.hidden = false;
  clearTimeout(errorBannerTimer);
  errorBannerTimer = setTimeout(hideGlobalError, 9000);
}
function hideGlobalError() {
  errorBanner.hidden = true;
  clearTimeout(errorBannerTimer);
}
$('#error-banner-close').addEventListener('click', hideGlobalError);

const toastRegion = $('#toast-region');
function showToast(message, kind = 'default') {
  const node = el('div', { class: `toast${kind === 'error' ? ' toast--error' : kind === 'success' ? ' toast--success' : ''}` }, message);
  toastRegion.appendChild(node);
  setTimeout(() => node.remove(), 4200);
}

/* ---------------------------------------------------------
   Tabs / view routing
   --------------------------------------------------------- */
function setView(name, { skipHash } = {}) {
  state.view = name;
  $$('.view').forEach((v) => { v.hidden = v.dataset.viewPanel !== name; });
  $$('.tab-btn').forEach((btn) => {
    const active = btn.dataset.view === name;
    btn.setAttribute('aria-current', active ? 'page' : 'false');
    if (!active) btn.removeAttribute('aria-current');
  });
  if (!skipHash) {
    history.replaceState(null, '', `#${name}`);
  }
  window.scrollTo({ top: 0, behavior: 'instant' in window ? 'instant' : 'auto' });

  if (name === 'dashboard') loadDashboard();
  if (name === 'review') initReviewView();
}

$$('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => setView(btn.dataset.view));
});

function initRouteFromHash() {
  const hash = (location.hash || '').replace('#', '');
  const valid = ['dashboard', 'intake', 'review'];
  setView(valid.includes(hash) ? hash : 'dashboard', { skipHash: true });
}

/* ---------------------------------------------------------
   Provider badge (GET /api/health)
   --------------------------------------------------------- */
async function loadHealth() {
  const badge = $('#provider-badge');
  const text = $('#provider-badge-text');
  try {
    const data = await Api.health();
    if (data.provider === 'claude') {
      badge.dataset.state = 'claude';
      text.textContent = 'Claude-powered';
    } else {
      badge.dataset.state = 'offline';
      text.textContent = 'Offline mode';
    }
  } catch (err) {
    badge.dataset.state = 'error';
    text.textContent = 'Backend unreachable';
  }
}

/* ---------------------------------------------------------
   Donut chart (hand-rolled SVG, no chart libs)
   --------------------------------------------------------- */
const ROUTE_ORDER = ['auto_answered', 'needs_review', 'abstained'];
const ROUTE_META = {
  auto_answered: { label: 'Auto-answered', varColor: 'var(--color-auto)', pillClass: 'pill--auto', badge: 'auto' },
  needs_review: { label: 'Needs review', varColor: 'var(--color-review)', pillClass: 'pill--review', badge: 'review' },
  abstained: { label: 'Abstained', varColor: 'var(--color-abstain)', pillClass: 'pill--abstain', badge: 'abstain' }
};

function buildDonutSvg(counts) {
  const total = ROUTE_ORDER.reduce((sum, k) => sum + (counts[k] || 0), 0);
  const size = 170, r = 60, cx = size / 2, cy = size / 2, stroke = 30;
  const circumference = 2 * Math.PI * r;

  if (total === 0) {
    return `<svg viewBox="0 0 ${size} ${size}">
      <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--color-border)" stroke-width="${stroke}"/>
      <text x="${cx}" y="${cy + 2}" text-anchor="middle" class="donut-total-value">0</text>
      <text x="${cx}" y="${cy + 22}" text-anchor="middle" class="donut-total-label">TOTAL</text>
    </svg>`;
  }

  let cumulative = 0;
  const segments = ROUTE_ORDER.map((key) => {
    const value = counts[key] || 0;
    const fraction = value / total;
    const dash = fraction * circumference;
    const gap = circumference - dash;
    const offset = -cumulative * circumference;
    cumulative += fraction;
    return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${ROUTE_META[key].varColor}"
      stroke-width="${stroke}" stroke-dasharray="${dash} ${gap}" stroke-dashoffset="${offset}"
      transform="rotate(-90 ${cx} ${cy})" stroke-linecap="butt"><title>${ROUTE_META[key].label}: ${value}</title></circle>`;
  }).join('');

  return `<svg viewBox="0 0 ${size} ${size}">
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--color-border)" stroke-width="${stroke}"/>
    ${segments}
    <text x="${cx}" y="${cy + 2}" text-anchor="middle" class="donut-total-value">${fmtInt(total)}</text>
    <text x="${cx}" y="${cy + 22}" text-anchor="middle" class="donut-total-label">TOTAL</text>
  </svg>`;
}

function buildRoutingLegend(counts) {
  const total = ROUTE_ORDER.reduce((sum, k) => sum + (counts[k] || 0), 0);
  return ROUTE_ORDER.map((key) => {
    const value = counts[key] || 0;
    const pct = total ? fmtPct(value / total) : '0%';
    return `<li><span class="swatch" style="background:${ROUTE_META[key].varColor}"></span>
      ${ROUTE_META[key].label} <strong>${fmtInt(value)} (${pct})</strong></li>`;
  }).join('');
}

/* Stacked bar for review progress (pure CSS/flex, no chart lib) */
const REVIEW_ORDER = ['pending', 'approved', 'edited', 'rejected'];
const REVIEW_META = {
  pending: { label: 'Pending', varColor: 'var(--color-status-pending)' },
  approved: { label: 'Approved', varColor: 'var(--color-status-approved)' },
  edited: { label: 'Edited', varColor: 'var(--color-status-edited)' },
  rejected: { label: 'Rejected', varColor: 'var(--color-status-rejected)' }
};

function buildStackedBar(counts) {
  const total = REVIEW_ORDER.reduce((sum, k) => sum + (counts[k] || 0), 0);
  if (total === 0) {
    return `<div class="stacked-bar__segment" style="width:100%;background:var(--color-border)"></div>`;
  }
  return REVIEW_ORDER.map((key) => {
    const value = counts[key] || 0;
    if (!value) return '';
    const pct = (value / total) * 100;
    return `<div class="stacked-bar__segment" style="width:${pct}%;background:${REVIEW_META[key].varColor}" title="${REVIEW_META[key].label}: ${value}"></div>`;
  }).join('');
}

function buildReviewLegend(counts) {
  const total = REVIEW_ORDER.reduce((sum, k) => sum + (counts[k] || 0), 0);
  return REVIEW_ORDER.map((key) => {
    const value = counts[key] || 0;
    const pct = total ? fmtPct(value / total) : '0%';
    return `<li><span class="swatch" style="background:${REVIEW_META[key].varColor}"></span>
      ${REVIEW_META[key].label} <strong>${fmtInt(value)} (${pct})</strong></li>`;
  }).join('');
}

/* Tiny hand-rolled sparkline for evals history */
function buildSparkline(history, key) {
  const values = history.map((h) => h[key]).filter((v) => Number.isFinite(v));
  if (values.length < 2) return '';
  const w = 280, h = 36, pad = 3;
  const min = Math.min(...values), max = Math.max(...values);
  const range = max - min || 1;
  const points = values.map((v, i) => {
    const x = pad + (i / (values.length - 1)) * (w - pad * 2);
    const y = h - pad - ((v - min) / range) * (h - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');
  return `<svg class="sparkline" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
    <polyline points="${points}" fill="none" stroke="var(--color-primary)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>`;
}

/* ---------------------------------------------------------
   Dashboard
   --------------------------------------------------------- */
async function loadDashboard() {
  const loading = $('#dashboard-loading');
  const errorBlock = $('#dashboard-error');
  const content = $('#dashboard-content');

  loading.hidden = false;
  errorBlock.hidden = true;
  content.hidden = true;

  try {
    const metrics = await Api.metrics();
    state.metrics = metrics;
    renderDashboard(metrics);
    loading.hidden = true;
    content.hidden = false;
  } catch (err) {
    loading.hidden = true;
    $('#dashboard-error-text').textContent = err.message;
    errorBlock.hidden = false;
    showGlobalError(err.message);
  }
}

function renderDashboard(metrics) {
  const routing = metrics.routing || {};
  const review = metrics.review_progress || {};
  const questionsTotal = metrics.questions_total || 0;
  const autoRate = questionsTotal ? (routing.auto_answered || 0) / questionsTotal : 0;
  const pendingTotal = review.pending || 0;

  $('#stat-runs').textContent = fmtInt(metrics.runs_total || 0);
  $('#stat-questions').textContent = fmtInt(questionsTotal);
  $('#stat-pending').textContent = fmtInt(pendingTotal);
  $('#stat-auto-rate').textContent = fmtPct(autoRate);

  $('#routing-chart').innerHTML = buildDonutSvg(routing);
  $('#routing-legend').innerHTML = buildRoutingLegend(routing);

  $('#review-progress-bar').innerHTML = buildStackedBar(review);
  $('#review-progress-legend').innerHTML = buildReviewLegend(review);

  renderEvals(metrics.evals);
  renderRunsTable(metrics.per_run || []);
}

function renderEvals(evals) {
  const container = $('#evals-content');
  if (!evals) {
    container.innerHTML = `
      <div class="evals-empty">
        <svg class="evals-empty__icon" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <rect x="5" y="9" width="22" height="17" rx="2.5" stroke="currentColor" stroke-width="1.6"/>
          <path d="M10 15h12M10 19h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>
          <path d="M11 9V6.5a2.5 2.5 0 0 1 2.5-2.5h5a2.5 2.5 0 0 1 2.5 2.5V9" stroke="currentColor" stroke-width="1.6"/>
        </svg>
        <p><strong>No evaluation run yet.</strong></p>
        <p>Run the eval suite to see recall@5, MRR, faithfulness, and abstention metrics here.</p>
      </div>`;
    return;
  }

  const metricsRow = [
    ['Recall@5', evals.recall_at_5],
    ['MRR', evals.mrr],
    ['Faithfulness', evals.faithfulness],
    ['Abstention precision', evals.abstention_precision],
    ['Abstention recall', evals.abstention_recall]
  ];

  const gatesHtml = evals.gates_passed
    ? `<span class="evals-gate evals-gate--pass"><svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M3 8.5 6.2 12 13 4" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg> Gates passed</span>`
    : `<span class="evals-gate evals-gate--fail"><svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg> Gates failed</span>`;

  const history = Array.isArray(evals.history) ? evals.history : [];
  const sparkHtml = history.length >= 2
    ? `<div><span class="stat-label">Recall@5 trend</span>${buildSparkline(history, 'recall_at_5')}</div>`
    : '';

  container.innerHTML = `
    <div class="evals-grid">
      ${metricsRow.map(([label, value]) => `
        <div class="evals-metric">
          <span class="evals-metric__label">${label}</span>
          <span class="evals-metric__value">${fmtPct(value, 1)}</span>
        </div>`).join('')}
    </div>
    ${gatesHtml}
    ${sparkHtml}
    <p class="evals-meta">Last ran ${fmtDate(evals.ran_at)}</p>
  `;
}

function renderRunsTable(perRun) {
  const wrap = $('#runs-table-wrap');
  if (!perRun.length) {
    wrap.innerHTML = `<div class="state-block state-empty" style="padding:32px 16px;">
      <p>No runs yet. Go to Intake to process a questionnaire.</p>
    </div>`;
    return;
  }

  const rows = perRun.map((run) => {
    const c = run.counts || {};
    return `<tr>
      <td class="runs-table__filename" data-label="File">${escapeHtml(run.filename || run.run_id)}</td>
      <td data-label="Created">${fmtDate(run.created_at)}</td>
      <td class="num" data-label="Auto">${fmtInt(c.auto_answered || 0)}</td>
      <td class="num" data-label="Review">${fmtInt(c.needs_review || 0)}</td>
      <td class="num" data-label="Abstained">${fmtInt(c.abstained || 0)}</td>
      <td class="num" data-label="Total">${fmtInt(c.total || 0)}</td>
      <td data-label="Review queue"><a href="#review" class="runs-table__link" data-open-run="${escapeHtml(run.run_id)}">Open in Review →</a></td>
    </tr>`;
  }).join('');

  wrap.innerHTML = `<table class="runs-table">
    <thead><tr>
      <th>File</th><th>Created</th><th>Auto</th><th>Review</th><th>Abstained</th><th>Total</th><th>Review queue</th>
    </tr></thead>
    <tbody>${rows}</tbody>
  </table>`;

  $$('[data-open-run]', wrap).forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      state.selectedRunId = link.dataset.openRun;
      setView('review');
    });
  });
}

$('[data-retry="dashboard"]')?.addEventListener('click', loadDashboard);

/* ---------------------------------------------------------
   Intake
   --------------------------------------------------------- */
const dropzone = $('#dropzone');
const fileInput = $('#file-input');
const uploadForm = $('#upload-form');
const uploadSubmitBtn = $('#upload-submit');
const dropzoneFilename = $('#dropzone-filename');
const dropzoneText = $('#dropzone-text');
let selectedFile = null;

function setSelectedFile(file) {
  if (!file) return;
  if (!/\.xlsx$/i.test(file.name)) {
    showToast('Please choose an .xlsx file.', 'error');
    return;
  }
  selectedFile = file;
  dropzoneFilename.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(0)} KB)`;
  dropzoneFilename.hidden = false;
  dropzoneText.textContent = 'Drag & drop a different .xlsx file, or click to browse';
  uploadSubmitBtn.disabled = false;
}

dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); }
});
fileInput.addEventListener('change', () => {
  if (fileInput.files && fileInput.files[0]) setSelectedFile(fileInput.files[0]);
});
['dragenter', 'dragover'].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.add('is-dragover'); });
});
['dragleave', 'dragend'].forEach((evt) => {
  dropzone.addEventListener(evt, () => dropzone.classList.remove('is-dragover'));
});
dropzone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropzone.classList.remove('is-dragover');
  const file = e.dataTransfer.files && e.dataTransfer.files[0];
  if (file) setSelectedFile(file);
});

uploadForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!selectedFile) return;
  const cols = {
    question_col: $('#col-question').value.trim(),
    section_col: $('#col-section').value.trim(),
    id_col: $('#col-id').value.trim()
  };
  uploadSubmitBtn.disabled = true;
  try {
    const result = await Api.createRunFromFile(selectedFile, cols);
    handleRunCreated(result);
  } catch (err) {
    showGlobalError(err.message);
    showToast('Upload failed: ' + err.message, 'error');
  } finally {
    uploadSubmitBtn.disabled = !selectedFile;
  }
});

$('#run-sample-btn').addEventListener('click', async () => {
  const btn = $('#run-sample-btn');
  btn.disabled = true;
  try {
    const result = await Api.createRunFromSample();
    handleRunCreated(result);
  } catch (err) {
    showGlobalError(err.message);
    showToast('Couldn\u2019t start sample run: ' + err.message, 'error');
  } finally {
    btn.disabled = false;
  }
});

function handleRunCreated(result) {
  const statusCard = $('#run-status-card');
  statusCard.hidden = false;
  statusCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  renderRunStatusPending(result.run_id);

  if (result.status === 'done') {
    finalizeRunStatus(result.run_id).catch((err) => showGlobalError(err.message));
  } else {
    pollRunStatus(result.run_id);
  }
}

function renderRunStatusPending(runId) {
  $('#run-status-body').innerHTML = `
    <div class="run-status-row">
      <span class="spinner" aria-hidden="true"></span>
      <span>Processing run <code>${escapeHtml(runId)}</code>…</span>
    </div>`;
}

async function pollRunStatus(runId, attempt = 0) {
  const MAX_ATTEMPTS = 30;
  try {
    const run = await Api.getRun(runId);
    if (run.status === 'done') {
      renderRunStatusDone(run);
      state.metrics = null; // invalidate cached dashboard metrics
      return;
    }
    if (run.status === 'error') {
      renderRunStatusError(runId);
      return;
    }
    if (attempt >= MAX_ATTEMPTS) {
      renderRunStatusTimeout(runId);
      return;
    }
    setTimeout(() => pollRunStatus(runId, attempt + 1), 1200);
  } catch (err) {
    renderRunStatusError(runId, err.message);
  }
}

async function finalizeRunStatus(runId) {
  const run = await Api.getRun(runId);
  if (run.status === 'done') renderRunStatusDone(run);
  else if (run.status === 'error') renderRunStatusError(runId);
  else pollRunStatus(runId);
}

function renderRunStatusDone(run) {
  const c = run.counts || {};
  $('#run-status-body').innerHTML = `
    <p><strong>${escapeHtml(run.filename || run.run_id)}</strong> finished processing ${fmtInt(c.total || 0)} question${(c.total || 0) === 1 ? '' : 's'}.</p>
    <div class="run-status-counts">
      <span class="mini-pill mini-pill--done">Auto-answered: ${fmtInt(c.auto_answered || 0)}</span>
      <span class="mini-pill" style="background:var(--color-review-bg);color:var(--color-review)">Needs review: ${fmtInt(c.needs_review || 0)}</span>
      <span class="mini-pill" style="background:var(--color-abstain-bg);color:var(--color-abstain)">Abstained: ${fmtInt(c.abstained || 0)}</span>
    </div>
    <div class="run-status-actions">
      <button type="button" class="btn btn--primary" id="go-to-review-btn">Open in Review queue</button>
    </div>`;
  $('#go-to-review-btn').addEventListener('click', () => {
    state.selectedRunId = run.run_id;
    setView('review');
  });
  state.runsLoaded = false; // refresh run list next time review/dashboard is opened
}

function renderRunStatusError(runId, detail) {
  $('#run-status-body').innerHTML = `
    <div class="state-error" style="padding:14px 16px;border-radius:10px;">
      <p>Run <code>${escapeHtml(runId)}</code> failed to process.${detail ? ' ' + escapeHtml(detail) : ''}</p>
      <p>Check the file format and try again.</p>
    </div>`;
}

function renderRunStatusTimeout(runId) {
  $('#run-status-body').innerHTML = `
    <div class="state-error" style="padding:14px 16px;border-radius:10px;">
      <p>Run <code>${escapeHtml(runId)}</code> is taking longer than expected.</p>
      <p>Check the Dashboard shortly, or refresh to see the latest status.</p>
    </div>`;
}

/* ---------------------------------------------------------
   Review queue
   --------------------------------------------------------- */
const runSelect = $('#run-select');
const filterRoute = $('#filter-route');
const filterStatus = $('#filter-status');
const reviewerNameInput = $('#reviewer-name');
const exportBtn = $('#export-btn');
const answerList = $('#answer-list');
const answerCardTemplate = $('#answer-card-template');

reviewerNameInput.value = state.reviewerName;
reviewerNameInput.addEventListener('input', debounce(() => {
  state.reviewerName = reviewerNameInput.value.trim();
  localStorage.setItem('medsec.reviewerName', state.reviewerName);
}, 300));

async function initReviewView() {
  if (!state.runsLoaded) {
    try {
      state.runs = await Api.listRuns();
      state.runsLoaded = true;
      populateRunSelect();
    } catch (err) {
      showReviewError(err.message);
      showGlobalError(err.message);
      return;
    }
  } else {
    populateRunSelect();
  }

  if (!state.runs.length) {
    showReviewEmpty('No runs yet. Head to Intake to process a questionnaire first.');
    return;
  }

  if (state.selectedRunId && state.runs.some((r) => r.run_id === state.selectedRunId)) {
    runSelect.value = state.selectedRunId;
  } else {
    state.selectedRunId = runSelect.value || state.runs[0].run_id;
    runSelect.value = state.selectedRunId;
  }

  exportBtn.disabled = !state.selectedRunId;
  await loadAnswers();
}

function populateRunSelect() {
  runSelect.innerHTML = state.runs.map((r) => {
    const label = `${r.filename || r.run_id} — ${fmtDate(r.created_at)}`;
    return `<option value="${escapeHtml(r.run_id)}">${escapeHtml(label)}</option>`;
  }).join('');
}

runSelect.addEventListener('change', () => {
  state.selectedRunId = runSelect.value;
  exportBtn.disabled = !state.selectedRunId;
  loadAnswers();
});
filterRoute.addEventListener('change', () => {
  state.filters.route = filterRoute.value;
  loadAnswers();
});
filterStatus.addEventListener('change', () => {
  state.filters.status = filterStatus.value;
  loadAnswers();
});
$('[data-retry="review"]')?.addEventListener('click', () => loadAnswers());

function showReviewLoading(isLoading) {
  $('#review-loading').hidden = !isLoading;
}
function showReviewEmpty(message) {
  $('#review-loading').hidden = true;
  $('#review-error').hidden = true;
  answerList.innerHTML = '';
  const emptyBlock = $('#review-empty');
  $('#review-empty-text').textContent = message;
  emptyBlock.hidden = false;
  $('#review-summary').textContent = '';
}
function showReviewError(message) {
  $('#review-loading').hidden = true;
  $('#review-empty').hidden = true;
  answerList.innerHTML = '';
  $('#review-error-text').textContent = message;
  $('#review-error').hidden = false;
}

async function loadAnswers() {
  if (!state.selectedRunId) return;
  showReviewLoading(true);
  $('#review-empty').hidden = true;
  $('#review-error').hidden = true;
  answerList.innerHTML = '';

  try {
    const answers = await Api.getAnswers(state.selectedRunId, state.filters);
    state.answers = answers;
    showReviewLoading(false);
    if (!answers.length) {
      showReviewEmpty('No answers match the current filters.');
      return;
    }
    $('#review-summary').textContent = `${fmtInt(answers.length)} answer${answers.length === 1 ? '' : 's'}`;
    answerList.innerHTML = '';
    answers.forEach((answer) => answerList.appendChild(renderAnswerCard(answer)));
  } catch (err) {
    showReviewError(err.message);
    showGlobalError(err.message);
  }
}

function statusLabel(status) {
  return { pending: 'Pending', approved: 'Approved', edited: 'Edited', rejected: 'Rejected' }[status] || status;
}
function statusBadgeClass(status) {
  return { pending: 'status-badge--pending', approved: 'status-badge--approved', edited: 'status-badge--edited', rejected: 'status-badge--rejected' }[status] || 'status-badge--pending';
}

function renderAnswerCard(answer) {
  const frag = answerCardTemplate.content.cloneNode(true);
  const li = frag.querySelector('.answer-card');
  li.dataset.answerId = answer.answer_id;

  frag.querySelector('[data-role="question"]').textContent = answer.question || '';
  li.querySelector('.answer-card__qid').textContent = answer.question_id || '';
  li.querySelector('.answer-card__section').textContent = answer.section || '';

  const routeMeta = ROUTE_META[answer.route] || { label: answer.route, pillClass: 'pill--review' };
  const routePill = frag.querySelector('[data-role="route-pill"]');
  routePill.textContent = routeMeta.label;
  routePill.classList.add(routeMeta.pillClass);

  const abstainCallout = frag.querySelector('[data-role="abstain-callout"]');
  if (answer.abstain_reason) {
    abstainCallout.hidden = false;
    frag.querySelector('[data-role="abstain-text"]').textContent = answer.abstain_reason;
  }

  const draftDisplay = frag.querySelector('[data-role="draft-display"]');
  draftDisplay.textContent = answer.final_text || answer.draft || '';

  const editTextarea = frag.querySelector('[data-role="edit-textarea"]');
  editTextarea.value = answer.draft || '';

  const confidencePct = Number.isFinite(answer.confidence) ? Math.round(answer.confidence * 100) : null;
  const fill = frag.querySelector('[data-role="confidence-fill"]');
  const label = frag.querySelector('[data-role="confidence-label"]');
  if (confidencePct === null) {
    frag.querySelector('[data-role="confidence-meter"]').hidden = true;
  } else {
    fill.style.width = `${confidencePct}%`;
    label.textContent = `${confidencePct}% confidence`;
  }

  const statusBadge = frag.querySelector('[data-role="status-badge"]');
  statusBadge.textContent = statusLabel(answer.status);
  statusBadge.classList.add(statusBadgeClass(answer.status));

  const citations = answer.citations || [];
  const citationsBlock = frag.querySelector('[data-role="citations"]');
  frag.querySelector('[data-role="citations-summary"]').textContent = `Citations (${citations.length})`;
  const citationsList = frag.querySelector('[data-role="citations-list"]');
  if (!citations.length) {
    citationsBlock.hidden = true;
  } else {
    citationsList.innerHTML = citations.map((c) => `
      <li class="citation-item">
        <div class="citation-item__head">
          <span class="citation-marker">${escapeHtml(c.marker || '')}</span>
          <span class="citation-title">${escapeHtml(c.doc_title || c.doc_id || '')}</span>
          <span class="citation-score">score ${Number.isFinite(c.score) ? c.score.toFixed(2) : '—'}</span>
        </div>
        <blockquote>"${escapeHtml(c.quote || '')}"</blockquote>
      </li>`).join('');
  }

  wireAnswerCardActions(li, frag, answer);
  return li;
}

function wireAnswerCardActions(li, frag, answer) {
  const actionsDefault = frag.querySelector('[data-role="actions-default"]');
  const actionsEdit = frag.querySelector('[data-role="actions-edit"]');
  const editTextarea = frag.querySelector('[data-role="edit-textarea"]');
  const draftDisplay = frag.querySelector('[data-role="draft-display"]');

  frag.querySelector('[data-action="approve"]').addEventListener('click', () => {
    performReview(answer.answer_id, 'approve');
  });
  frag.querySelector('[data-action="reject"]').addEventListener('click', () => {
    performReview(answer.answer_id, 'reject');
  });
  frag.querySelector('[data-action="edit"]').addEventListener('click', () => {
    actionsDefault.hidden = true;
    actionsEdit.hidden = false;
    draftDisplay.hidden = true;
    editTextarea.hidden = false;
    editTextarea.focus();
  });
  frag.querySelector('[data-action="cancel-edit"]').addEventListener('click', () => {
    actionsDefault.hidden = false;
    actionsEdit.hidden = true;
    draftDisplay.hidden = false;
    editTextarea.hidden = true;
  });
  frag.querySelector('[data-action="save-edit"]').addEventListener('click', () => {
    const text = editTextarea.value.trim();
    if (!text) {
      showToast('Edited answer cannot be empty.', 'error');
      return;
    }
    performReview(answer.answer_id, 'edit', text);
  });
}

async function performReview(answerId, action, editedText) {
  const idx = state.answers.findIndex((a) => a.answer_id === answerId);
  if (idx === -1) return;
  const previous = state.answers[idx];
  const cardEl = $(`.answer-card[data-answer-id="${cssEscape(answerId)}"]`);

  const optimisticStatus = action === 'approve' ? 'approved' : action === 'reject' ? 'rejected' : 'edited';
  const optimistic = {
    ...previous,
    status: optimisticStatus,
    final_text: action === 'edit' ? editedText : previous.final_text,
    reviewer: state.reviewerName || previous.reviewer
  };
  state.answers[idx] = optimistic;
  if (cardEl) {
    cardEl.classList.add('is-updating');
    cardEl.replaceWith(renderAnswerCard(optimistic));
  }

  try {
    const payload = { action, reviewer: state.reviewerName || 'Reviewer' };
    if (action === 'edit') payload.edited_text = editedText;
    const updated = await Api.submitReview(answerId, payload);
    const newIdx = state.answers.findIndex((a) => a.answer_id === answerId);
    if (newIdx !== -1) state.answers[newIdx] = updated;
    const el2 = $(`.answer-card[data-answer-id="${cssEscape(answerId)}"]`);
    if (el2) el2.replaceWith(renderAnswerCard(updated));
    showToast(`Answer ${action === 'approve' ? 'approved' : action === 'reject' ? 'rejected' : 'saved'}.`, 'success');
    updateReviewSummaryCount();
  } catch (err) {
    const revertIdx = state.answers.findIndex((a) => a.answer_id === answerId);
    if (revertIdx !== -1) state.answers[revertIdx] = previous;
    const el3 = $(`.answer-card[data-answer-id="${cssEscape(answerId)}"]`);
    if (el3) el3.replaceWith(renderAnswerCard(previous));
    showToast('Couldn\u2019t save review: ' + err.message, 'error');
    showGlobalError(err.message);
  }
}

function updateReviewSummaryCount() {
  const n = state.answers.length;
  $('#review-summary').textContent = `${fmtInt(n)} answer${n === 1 ? '' : 's'}`;
}

function cssEscape(value) {
  return window.CSS && CSS.escape ? CSS.escape(value) : String(value).replace(/["\\]/g, '\\$&');
}

/* Export */
exportBtn.addEventListener('click', async () => {
  if (!state.selectedRunId) return;
  exportBtn.disabled = true;
  const original = exportBtn.innerHTML;
  exportBtn.innerHTML = '<span class="spinner" style="width:15px;height:15px;border-width:2px;"></span> Exporting…';
  try {
    const res = await Api.exportRun(state.selectedRunId);
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(disposition);
    const filename = match ? decodeURIComponent(match[1]) : `${state.selectedRunId}-export.xlsx`;

    const url = URL.createObjectURL(blob);
    const a = el('a', { href: url, download: filename, class: 'visually-hidden' });
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    showToast('Export downloaded.', 'success');
  } catch (err) {
    showToast('Export failed: ' + err.message, 'error');
    showGlobalError(err.message);
  } finally {
    exportBtn.disabled = false;
    exportBtn.innerHTML = original;
  }
});

/* ---------------------------------------------------------
   Boot
   --------------------------------------------------------- */
function boot() {
  loadHealth();
  initRouteFromHash();
  window.addEventListener('hashchange', initRouteFromHash);
}

document.addEventListener('DOMContentLoaded', boot);
