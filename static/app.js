/* Day 14. Decoder. front-end. */

(() => {
  'use strict';

  const CSRF_COOKIE = 'csrf_token';
  function getCookie(name) {
    return document.cookie.split(';').map(s => s.trim()).find(s => s.startsWith(name + '='))?.slice(name.length + 1);
  }
  function csrfHeaders(extra = {}) {
    return { 'X-CSRF-Token': getCookie(CSRF_COOKIE) || '', ...extra };
  }
  const $ = (id) => document.getElementById(id);
  let lastRunId = null;

  // ---- Sample chips ------------------------------------------------
  document.querySelectorAll('[data-sample]').forEach(b => {
    b.addEventListener('click', async () => {
      try {
        const res = await fetch(`/api/samples/${encodeURIComponent(b.dataset.sample)}`);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        $('f-text').value = data.text || '';
        document.querySelectorAll('[data-sample]').forEach(x => x.classList.toggle('active', x === b));
        $('run-status').textContent = `Loaded sample: ${b.dataset.sample}. Press Decode to run.`;
      } catch (err) {
        $('run-status').textContent = `Error: ${err.message}`;
      }
    });
  });

  $('clear-btn').addEventListener('click', () => {
    $('f-text').value = '';
    document.querySelectorAll('[data-sample]').forEach(x => x.classList.remove('active'));
    $('run-status').textContent = 'Cleared. Paste text or pick a sample.';
  });

  // ---- Submit ------------------------------------------------------
  $('run-btn').addEventListener('click', async () => {
    const text = ($('f-text').value || '').trim();
    if (!text) {
      $('run-status').textContent = 'Paste some text first.';
      return;
    }
    const docType = $('f-doc-type').value || null;
    const skipAi = $('f-skip-ai').checked;
    const btn = $('run-btn'); btn.disabled = true;
    $('run-status').textContent = 'Decoding...';
    try {
      const res = await fetch('/api/analyse', {
        method: 'POST',
        headers: csrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ text, doc_type: docType, skip_ai: skipAi }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      lastRunId = data.run_id;
      $('run-id-pill').hidden = false;
      $('run-id-val').textContent = data.run_id.slice(0, 8);
      render(data);
      const cs = data.explainer || {};
      $('run-status').textContent =
        `Done in ${data.elapsed_ms} ms. AI source: ${cs.source || 'fallback'}` +
        (cs.cost_usd ? `, $${cs.cost_usd.toFixed(6)}` : '');
    } catch (err) {
      $('run-status').textContent = `Error: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  });

  // ---- Render ------------------------------------------------------
  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  function render(d) {
    $('empty-state').hidden = true;
    $('result').hidden = false;

    const dt = d.doc_type || {};
    $('dt-pill').textContent = (dt.label || 'Generic').toUpperCase();
    $('dt-conf').textContent = ((dt.confidence || 0) * 100).toFixed(0) + '%';
    $('dt-terms').textContent = (d.explainer?.explanations || []).length;
    $('dt-hits').textContent = (d.hits || []).length;
    $('dt-density').textContent = d.density != null
      ? `${d.density.toFixed(1)} per 100w`
      : 'n/a';

    $('reading-sub').textContent = `${d.word_count} words / ${(d.hits || []).length} hits`;
    $('ai-summary').textContent = d.explainer?.summary || '';

    // Annotated reading: replace each hit span with <span class="hi cat-X">term</span>
    renderAnnotatedReading(d.text || '', d.hits || []);

    // Legend (only categories that actually appear)
    renderLegend(d.category_counts || {});

    // Term cards (one per distinct term, in source-occurrence order)
    renderTermCards(d.explainer?.explanations || [], d.hits || []);

    // Rewrites
    const rewrites = d.explainer?.plain_english_rewrites || [];
    if (rewrites.length) {
      $('rewrites-section').hidden = false;
      $('rewrites').innerHTML = rewrites.map(r => `
        <div class="rewrite">
          <p class="orig">${escapeHtml(r.original)}</p>
          <p class="plain">${escapeHtml(r.plain)}</p>
        </div>
      `).join('');
    } else {
      $('rewrites-section').hidden = true;
    }

    // New jargon
    const nj = d.explainer?.new_jargon || [];
    if (nj.length) {
      $('new-jargon-section').hidden = false;
      $('new-jargon').innerHTML = nj.map(t => `<span>${escapeHtml(t)}</span>`).join('');
    } else {
      $('new-jargon-section').hidden = true;
    }

    // Charts
    if (d.charts) {
      if (d.charts.density) $('fig-density').src = d.charts.density + '?t=' + Date.now();
      if (d.charts.category_mix) $('fig-cat').src = d.charts.category_mix + '?t=' + Date.now();
    }

    // Reset download links
    ['dl-xlsx', 'dl-terms', 'dl-hits'].forEach(id => {
      const a = $(id); a.hidden = true; a.removeAttribute('href');
    });

    const com = d.explainer || {};
    $('ai-meta').textContent = [
      com.source ? `source ${com.source}` : '',
      com.model ? `model ${com.model}` : '',
      com.latency_ms ? `${com.latency_ms} ms` : '',
      com.cost_usd != null ? `$${com.cost_usd.toFixed(6)}` : '',
    ].filter(Boolean).join(' / ');
  }

  function renderAnnotatedReading(text, hits) {
    // hits already source-ordered + non-overlapping (server enforces both)
    const root = $('reading-body');
    root.innerHTML = '';
    if (!hits.length) {
      root.textContent = text;
      return;
    }
    let cursor = 0;
    const frag = document.createDocumentFragment();
    hits.forEach((h, i) => {
      if (h.start > cursor) {
        frag.appendChild(document.createTextNode(text.slice(cursor, h.start)));
      }
      const span = document.createElement('span');
      span.className = `hi cat-${h.category}`;
      span.textContent = text.slice(h.start, h.end);
      span.dataset.code = h.code;
      span.dataset.idx = String(i);
      span.title = `${h.term} (${h.category.replace('_', ' ')})`;
      span.addEventListener('click', () => focusTerm(h.code, span));
      frag.appendChild(span);
      cursor = h.end;
    });
    if (cursor < text.length) {
      frag.appendChild(document.createTextNode(text.slice(cursor)));
    }
    root.appendChild(frag);
  }

  function renderLegend(catCounts) {
    const root = $('legend');
    root.innerHTML = Object.entries(catCounts)
      .sort((a, b) => b[1] - a[1])
      .map(([cat, n]) => `
        <span class="legend-chip">
          <span class="legend-swatch" style="background:var(--c-${categoryToCssVar(cat)})"></span>
          ${escapeHtml(cat.replace('_', ' '))} (${n})
        </span>
      `).join('');
  }

  function categoryToCssVar(cat) {
    // CSS vars are --c-<cat> where corporate_finance -> corporate
    if (cat === 'corporate_finance') return 'corporate';
    return cat;
  }

  function renderTermCards(explanations, hits) {
    const occCounts = {};
    for (const h of hits) {
      occCounts[h.code] = (occCounts[h.code] || 0) + 1;
    }
    const root = $('term-list');
    root.innerHTML = explanations.map(e => `
      <div class="term-card" data-code="${e.code}">
        <div class="row1">
          <span class="term">${escapeHtml(e.term)}</span>
          <span class="badge cat-${e.category}">${escapeHtml(e.category.replace('_', ' '))}</span>
          <span class="occ">x${occCounts[e.code] || 0}</span>
        </div>
        <p class="plain">${escapeHtml(e.plain_english)}</p>
        <p class="example">${escapeHtml(e.worked_example)}</p>
      </div>
    `).join('');
    root.querySelectorAll('.term-card').forEach(card => {
      card.addEventListener('click', () => {
        const code = card.dataset.code;
        const span = document.querySelector(`.hi[data-code="${code}"]`);
        focusTerm(code, span);
      });
    });
  }

  function focusTerm(code, fromEl) {
    // Mark active card
    document.querySelectorAll('.term-card').forEach(c => {
      c.classList.toggle('active', c.dataset.code === code);
    });
    // Mark active highlights + flash + scroll into view
    const allHi = document.querySelectorAll(`.hi[data-code="${code}"]`);
    document.querySelectorAll('.hi.active').forEach(s => s.classList.remove('active'));
    allHi.forEach(s => s.classList.add('active'));
    const target = fromEl?.classList?.contains('hi') ? fromEl : (allHi[0] || null);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      target.classList.remove('flash');
      // restart animation
      // eslint-disable-next-line no-void
      void target.offsetWidth;
      target.classList.add('flash');
      setTimeout(() => target.classList.remove('flash'), 1500);
    }
    // Also scroll the active term card into view in the side dock
    const activeCard = document.querySelector(`.term-card[data-code="${code}"]`);
    if (activeCard) {
      activeCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  // ---- Export ------------------------------------------------------
  $('export-btn').addEventListener('click', async () => {
    if (!lastRunId) { $('run-status').textContent = 'Decode something first.'; return; }
    const btn = $('export-btn'); btn.disabled = true;
    try {
      const fd = new FormData(); fd.append('run_id', lastRunId);
      const res = await fetch('/api/export', { method: 'POST', headers: csrfHeaders(), body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setDl($('dl-xlsx'), data.xlsx, 'Workbook');
      setDl($('dl-terms'), data.terms_csv, 'Terms CSV');
      setDl($('dl-hits'), data.hits_csv, 'Hits CSV');
    } catch (err) {
      $('run-status').textContent = `Export error: ${err.message}`;
    } finally {
      btn.disabled = false;
    }
  });
  function setDl(a, fname, label) {
    if (!fname) { a.hidden = true; return; }
    a.hidden = false;
    a.href = `/api/download/${encodeURIComponent(fname)}`;
    a.textContent = label;
    a.download = fname;
  }
})();
