/* MatchaLove: the map, the filters and the list. No dependencies. */
(function () {
  const D = JSON.parse(document.getElementById('data').textContent);
  const teas = D.teas;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const GRADES = { competition: 'Competition', ceremonial: 'Ceremonial', premium: 'Premium', latte: 'Latte', culinary: 'Culinary' };
  const PAGE = 40;
  let shown = PAGE;

  // ── filters ──
  const f = { q: $('#q'), pref: $('#f-pref'), cult: $('#f-cult'), grade: $('#f-grade'), shop: $('#f-shop'), sort: $('#sort') };
  const counts = (key) => {
    const m = {};
    teas.forEach(t => [].concat(t[key] || []).forEach(v => { if (v) m[v] = (m[v] || 0) + 1; }));
    return Object.entries(m).sort((a, b) => b[1] - a[1]);
  };
  const fill = (sel, items, label = v => v) => items.forEach(([v, n]) => {
    const o = document.createElement('option'); o.value = v; o.textContent = `${label(v)} (${n})`; sel.appendChild(o);
  });
  fill(f.pref, counts('f'));
  fill(f.cult, counts('c'));
  fill(f.grade, counts('g'), v => GRADES[v] || v);
  fill(f.shop, counts('s'), v => D.shops[v] || v);
  const AMZ = '@amazon', nAmz = teas.filter(t => t.a).length;
  if (nAmz) fill(f.shop, [[AMZ, nAmz]], () => 'On Amazon');

  function matches(t) {
    const q = f.q.value.trim().toLowerCase();
    if (q) {
      const hay = [t.n, t.p, (t.c || []).join(' '), (t.f || []).join(' '), D.shops[t.s], t.t].join(' ').toLowerCase();
      if (!q.split(/\s+/).every(w => hay.includes(w))) return false;
    }
    if (f.pref.value && !(t.f || []).includes(f.pref.value)) return false;
    if (f.cult.value && !(t.c || []).includes(f.cult.value)) return false;
    if (f.grade.value && t.g !== f.grade.value) return false;
    if (f.shop.value && (f.shop.value === AMZ ? !t.a : t.s !== f.shop.value)) return false;
    return true;
  }

  const money = (x, cur) => x == null ? '' : cur === 'JPY' ? '¥' + Math.round(x).toLocaleString() : '$' + x.toFixed(2);

  function row(t) {
    const meta = [];
    if (t.p) meta.push(esc(t.p));
    if (t.c && t.c.length) meta.push('<b>' + t.c.map(esc).join(' + ') + '</b>' + (t.sc ? ' · single cultivar' : ''));
    if (t.f && t.f.length) meta.push(t.f.map(esc).join(', '));
    if (t.g) meta.push(GRADES[t.g]);
    if (t.o) meta.push('organic');
    const price = t.x != null ? `<span class="price">${money(t.x, t.cur)}<small>per 30 g</small></span>` : '';
    return `<li class="tea">
      <h3><a href="${esc(t.pg)}">${esc(t.n)}</a></h3>
      <div class="buy">${price}<a class="btn" href="${esc(t.u)}" rel="${t.r}" target="_blank">Buy at ${esc(D.shops[t.s])} ↗</a>${t.a ? `<a class="btn btn-amz" href="${esc(t.a)}" rel="noopener sponsored" target="_blank">Buy on Amazon ↗</a><small class="paid-tag">paid link</small>` : ''}<a class="more" href="${esc(t.pg)}">Read more →</a></div>
      <div class="meta">${meta.join(' · ')}</div>
      ${t.t ? `<p class="taste">“${esc(t.t.length > 180 ? t.t.slice(0, 177).replace(/\s+\S*$/, '') + '…' : t.t)}”</p>` : ''}
      ${t.d && t.d.length ? `<div class="flag">⚑ ${esc(t.d.join('; '))}</div>` : ''}
    </li>`;
  }

  function render(resetPage) {
    if (resetPage) shown = PAGE;
    let list = teas.filter(matches);
    const s = f.sort.value;
    if (s !== 'name') {
      list = list.filter(t => t.x != null);
      // compare like with like: yen and dollars sort within their own currency, dollars first
      list.sort((a, b) => (a.cur === b.cur ? (s === 'lo' ? a.x - b.x : b.x - a.x) : a.cur === 'USD' ? -1 : 1));
    }
    $('#list').innerHTML = list.slice(0, shown).map(row).join('');
    const active = f.q.value || f.pref.value || f.cult.value || f.grade.value || f.shop.value;
    $('#count').textContent = `${list.length} of ${teas.length} teas` + (s !== 'name' ? ' with a price' : '');
    $('#clear').hidden = !active;
    $('#more').hidden = list.length <= shown;
    $('#more').textContent = `Show more (${list.length - shown} left)`;
    // keep the map in step with the prefecture filter
    $$('.pf').forEach(p => p.classList.toggle('on', p.dataset.pref === f.pref.value));
    $$('.pref-table tr').forEach(r => r.classList.toggle('on', r.dataset.pref === f.pref.value));
  }

  Object.values(f).forEach(el => el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', () => render(true)));
  $('#more').addEventListener('click', () => { shown += PAGE; render(false); });
  $('#clear').addEventListener('click', () => {
    f.q.value = ''; f.pref.value = ''; f.cult.value = ''; f.grade.value = ''; f.shop.value = '';
    render(true);
  });

  function goTo(key, value) {
    f.q.value = ''; f.pref.value = ''; f.cult.value = ''; f.grade.value = ''; f.shop.value = '';
    f[key].value = value;
    render(true);
    $('#teas').scrollIntoView({ behavior: 'smooth' });
  }
  $$('.cult-btn').forEach(b => b.addEventListener('click', () => goTo('cult', b.dataset.cult)));
  $$('.pref-btn').forEach(b => b.addEventListener('click', () => goTo('pref', b.dataset.pref)));

  const amzBtn = $('#on-amazon');
  if (amzBtn) { amzBtn.hidden = !nAmz; amzBtn.addEventListener('click', () => goTo('shop', AMZ)); }
  if (location.hash === '#amazon' && nAmz) setTimeout(() => goTo('shop', AMZ), 0);

  // ── map: hover tooltip, click to filter ──
  const tip = $('#tip'), wrap = $('.map-wrap');
  function showTip(p, x, y) {
    const n = +p.dataset.n, name = p.dataset.pref, top = (D.prefTop[name] || []);
    tip.innerHTML = `<b>${esc(name)}</b><span class="tn">${n} tea${n === 1 ? '' : 's'}</span>` +
      (top.length ? `Mostly ${top.map(esc).join(', ')}` : 'No cultivar named');
    tip.hidden = false;
    const r = wrap.getBoundingClientRect();
    let left = x - r.left + 14, topY = y - r.top + 14;
    left = Math.min(left, r.width - tip.offsetWidth - 4);
    tip.style.left = Math.max(4, left) + 'px';
    tip.style.top = topY + 'px';
  }
  $$('.pf').forEach(p => {
    if (p.dataset.n === '0') return;
    p.addEventListener('mousemove', e => showTip(p, e.clientX, e.clientY));
    p.addEventListener('mouseleave', () => { tip.hidden = true; });
    p.addEventListener('focus', () => { const b = p.getBoundingClientRect(); showTip(p, b.left + b.width / 2, b.top + b.height / 2); });
    p.addEventListener('blur', () => { tip.hidden = true; });
    const pick = () => { tip.hidden = true; goTo('pref', f.pref.value === p.dataset.pref ? '' : p.dataset.pref); };
    p.addEventListener('click', pick);
    p.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
  });

  render(true);
})();
