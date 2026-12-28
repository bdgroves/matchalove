/* Find your matcha: six dials and a tried-it list rank every tea by how close it comes.
   Data: window.TASTE from taste-data.js (built by scripts/pages.py). Levels per tea:
   null = the shop doesn't say, 0 = said to be low, 1–3 = a little / some / lots. */
(function () {
  const D = window.TASTE; if (!D) return;
  const AX = D.axes.map(a => a.k), LAB = D.axes.map(a => a.l);
  const WORD = { null: 'not described', 0: 'low', 1: 'a little', 2: 'some', 3: 'lots' };
  const byId = Object.fromEntries(D.teas.map(t => [t.id, t]));
  const $ = s => document.querySelector(s);
  const store = {
    get() { try { return JSON.parse(localStorage.getItem('matchalove.tried') || '[]'); } catch (e) { return []; } },
    set(v) { try { localStorage.setItem('matchalove.tried', JSON.stringify(v)); } catch (e) {} },
  };
  let tried = store.get().filter(x => byId[x.id]);
  const fromTea = byId[new URLSearchParams(location.search).get('tea')];
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* which levels to use for a tea: its own, or (if asked, and it has none) its cultivar's */
  function levels(t, allowCult) {
    const known = t.lv.filter(v => v !== null).length;
    if (known >= 2) return { lv: t.lv, from: 'notes' };
    if (allowCult && t.cl && t.cl.filter(v => v !== null).length >= 2) return { lv: t.cl, from: 'cultivar' };
    return null;
  }
  const UNKNOWN_GAP = 0.9;              // a taste the shop never mentions: a small gap, not none, not a big one
  function gap(a, b) { return (a === null || b === null) ? UNKNOWN_GAP : Math.abs(a - b); }
  function dist(x, y) {                  // mean gap across axes where at least one side is known
    let s = 0, n = 0;
    for (let i = 0; i < 6; i++) { if (x[i] === null && y[i] === null) continue; s += gap(x[i], y[i]); n++; }
    return n ? s / n : 1.5;
  }

  function dials() {
    const out = {};
    for (const a of AX) { const v = document.querySelector(`input[name="d-${a}"]:checked`)?.value; if (v !== undefined && v !== '') out[a] = +v; }
    return out;
  }

  function rank() {
    const want = dials(), allowCult = $('#opt-cult').checked, shop = $('#opt-shop').value;
    const likes = tried.filter(x => x.r > 0).map(x => levels(byId[x.id], true)).filter(Boolean).map(l => l.lv);
    const nopes = tried.filter(x => x.r < 0).map(x => levels(byId[x.id], true)).filter(Boolean).map(l => l.lv);
    const triedIds = new Set(tried.map(x => x.id));
    const hasPrefs = Object.keys(want).length || likes.length || nopes.length;
    const res = [];
    for (const t of D.teas) {
      if (shop && t.s !== shop) continue;
      if (fromTea && t.id === fromTea.id) continue;          // don't recommend the tea you started from
      const L = levels(t, allowCult); if (!L) continue;
      let pen = 0, w = 0;
      for (const [a, v] of Object.entries(want)) { pen += gap(v, L.lv[AX.indexOf(a)]); w += 1; }
      let score = w ? 1 - (pen / w) / 3 : 0.6;                      // 1 = every dial matched
      if (likes.length) score += 0.35 * (1 - Math.min(...likes.map(l => dist(l, L.lv))) / 3);
      if (nopes.length) score -= 0.35 * (1 - Math.min(...nopes.map(l => dist(l, L.lv))) / 3);
      res.push({ t, L, score, tried: triedIds.has(t.id) });
    }
    const max = 1 + (likes.length ? 0.35 : 0);
    res.forEach(r => r.pct = Math.max(0, Math.min(100, Math.round(100 * r.score / max))));
    res.sort((a, b) => b.score - a.score || a.t.n.localeCompare(b.t.n));
    render(res, hasPrefs, want);
  }

  function mini(lv) {
    return '<span class="mini">' + lv.map((v, i) => `<span class="md" title="${LAB[i]}: ${WORD[v]}"><b>${LAB[i][0]}</b>` +
      (v === null ? '<span class="md-na">–</span>' : v === 0 ? '<span class="md-low">low</span>' :
        [0, 1, 2].map(k => `<i class="${k < v ? 'on' : ''}"></i>`).join('')) + '</span>').join('') + '</span>';
  }

  function why(r, want) {
    const bits = [];
    for (const [a, v] of Object.entries(want)) {
      const i = AX.indexOf(a), got = r.L.lv[i];
      if (got !== null && Math.abs(got - v) <= 0.5) {
        const words = (r.t.w[a] || []).slice(0, 2).join(', ');
        bits.push(`${LAB[i].toLowerCase()}${words ? ` (“${esc(words)}”)` : ''}`);
      }
    }
    return bits.length ? 'Matches you on ' + bits.join(', ') : '';
  }

  function render(res, hasPrefs, want) {
    const list = $('#matches'), shown = res.filter(r => !r.tried).slice(0, 30);
    $('#match-count').textContent = hasPrefs
      ? `${res.length} teas ranked. The top ${shown.length} you haven't tried:`
      : `Set a dial or rate a tea to rank all ${res.length} teas. Until then, here they are A to Z.`;
    if (!hasPrefs) shown.sort((a, b) => a.t.n.localeCompare(b.t.n));
    list.innerHTML = shown.map(r => {
      const t = r.t, price = t.x ? ` · ${t.cur === 'JPY' ? '¥' + Math.round(t.x).toLocaleString() : '$' + t.x.toFixed(2)} / 30 g` : '';
      const cult = t.c.length ? (t.cs ? `<a href="../cultivars/${t.cs}/">${esc(t.c.join(', '))}</a>` : esc(t.c.join(', '))) : 'cultivar not named';
      return `<li class="m">${hasPrefs ? `<span class="m-pct" aria-label="${r.pct} percent match">${r.pct}</span>` : ''}
        <div class="m-body"><a class="m-name" href="../${esc(t.pg)}">${esc(t.n)}</a>
        <span class="m-meta"><a href="${esc(t.u)}" rel="noopener">${esc(D.shops[t.s])} ↗</a>${t.a ? ` · <a href="${esc(t.a)}" rel="noopener sponsored">Amazon ↗</a> (paid link)` : ''} · ${cult}${t.f.length ? ' · ' + esc(t.f.join(', ')) : ''}${price}</span>
        ${mini(r.L.lv)}${r.L.from === 'cultivar' ? '<span class="small"> profile from its cultivar: the shop has no tasting notes</span>' : ''}
        ${hasPrefs ? `<span class="m-why">${why(r, want)}</span>` : ''}</div>
        <span class="m-rate"><button type="button" data-rate="1" data-id="${esc(t.id)}" aria-label="I loved ${esc(t.n)}">👍</button><button type="button" data-rate="-1" data-id="${esc(t.id)}" aria-label="Not for me: ${esc(t.n)}">👎</button></span></li>`;
    }).join('');
  }

  function renderTried() {
    $('#tried').innerHTML = tried.map(x => {
      const t = byId[x.id], L = levels(t, true);
      return `<li class="tr ${x.r > 0 ? 'yes' : 'no'}"><span class="tr-r">${x.r > 0 ? '👍' : '👎'}</span>
        <span class="tr-n"><a href="../${esc(t.pg)}">${esc(t.n)}</a> <span class="small">${esc(D.shops[t.s])}</span></span>
        ${L ? mini(L.lv) + (L.from === 'cultivar' ? `<span class="small">no notes from the shop; using ${esc(t.c[0])}’s profile</span>` : '')
            : '<span class="small">no notes from the shop and no cultivar profile, so it can’t steer the ranking yet</span>'}
        <button type="button" class="tr-x" data-del="${esc(x.id)}" aria-label="Remove ${esc(t.n)}">×</button></li>`;
    }).join('');
  }

  function setTried(id, r) {
    tried = tried.filter(x => x.id !== id); if (r) tried.unshift({ id, r });
    store.set(tried); renderTried(); rank();
  }

  // suggestions for the tried box
  const q = $('#tried-q'), sug = $('#tried-sug');
  q.addEventListener('input', () => {
    const s = q.value.trim().toLowerCase();
    if (s.length < 2) { sug.innerHTML = ''; return; }
    const words = s.split(/\s+/);
    const hits = D.teas.filter(t => words.every(w => (t.n + ' ' + D.shops[t.s] + ' ' + t.c.join(' ')).toLowerCase().includes(w))).slice(0, 8);
    sug.innerHTML = hits.map(t => `<li role="option"><span>${esc(t.n)} <span class="small">${esc(D.shops[t.s])}</span></span>
      <button type="button" data-rate="1" data-id="${esc(t.id)}">👍 Loved it</button><button type="button" data-rate="-1" data-id="${esc(t.id)}">👎 Not for me</button></li>`).join('')
      || '<li class="small">No tea by that name in MatchaLove yet.</li>';
  });
  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.rate) { setTried(b.dataset.id, +b.dataset.rate); if (b.closest('#tried-sug')) { q.value = ''; sug.innerHTML = ''; } }
    else if (b.dataset.del) setTried(b.dataset.del, 0);
    else if (b.dataset.preset !== undefined) {
      document.querySelectorAll('.dial input[value=""]').forEach(i => i.checked = true);
      for (const kv of b.dataset.preset.split(',').filter(Boolean)) {
        const [a, v] = kv.split(':'); const i = document.querySelector(`input[name="d-${a}"][value="${v}"]`); if (i) i.checked = true;
      }
      rank();
    }
  });
  $('#dials').addEventListener('change', rank);
  $('#opt-cult').addEventListener('change', rank);
  $('#opt-shop').addEventListener('change', rank);

  // ?like=okumidori : start from a cultivar's profile
  const like = new URLSearchParams(location.search).get('like');
  if (like && D.cultivars[like]) {
    D.cultivars[like].lv.forEach((v, i) => { if (v !== null) { const inp = document.querySelector(`input[name="d-${AX[i]}"][value="${v}"]`); if (inp) inp.checked = true; } });
    $('#match-count').dataset.like = D.cultivars[like].name;
  }
  // ?tea=<id> : start from one tea's taste ("Find teas like this")
  if (fromTea) {
    const L = levels(fromTea, true);
    if (L) L.lv.forEach((v, i) => { if (v !== null) { const inp = document.querySelector(`input[name="d-${AX[i]}"][value="${v}"]`); if (inp) inp.checked = true; } });
    const note = document.createElement('p'); note.className = 'from-tea';
    note.innerHTML = L ? `Dials set from <a href="../${esc(fromTea.pg)}">${esc(fromTea.n)}</a>. Change any of them, or rate teas below.`
                       : `<a href="../${esc(fromTea.pg)}">${esc(fromTea.n)}</a> has no tasting notes yet, so there's no taste to start from.`;
    $('#dials').prepend(note);
  }
  renderTried(); rank();
})();
