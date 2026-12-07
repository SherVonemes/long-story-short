const dialog = document.querySelector('#context');
const el = id => document.getElementById(id);
const smallFolio = window.matchMedia('(max-width: 760px)');
let album = [];
let position = 0;
let trigger;

function setIndex(open) {
  const visible = open && smallFolio.matches;
  dialog.classList.toggle('index-open', visible);
  el('index-toggle').setAttribute('aria-expanded', String(visible));
  el('index-toggle').textContent = visible ? 'К материалу' : 'Все материалы';
}

function renderIndex() {
  const list = el('album-list');
  list.replaceChildren();
  for (const [index, key] of album.entries()) {
    const item = items[key];
    const row = document.createElement('li');
    const button = document.createElement('button');
    const title = document.createElement('span');
    const date = document.createElement('small');
    button.type = 'button';
    title.textContent = item.title;
    date.textContent = [item.kind, item.date].filter(Boolean).join(' · ');
    button.append(title, date);
    button.addEventListener('click', () => {
      position = index;
      setIndex(false);
      showItem();
      el('caption').focus({ preventScroll: true });
    });
    row.append(button);
    list.append(row);
  }
  el('album-index').scrollTop = 0;
}

function setZoom(expanded) {
  el('plate').classList.toggle('enlarged', expanded);
  el('plate').tabIndex = expanded ? 0 : -1;
  el('zoom').setAttribute('aria-pressed', String(expanded));
  el('zoom').textContent = expanded ? 'Уменьшить' : 'Увеличить';
  el('plate').scrollTo(0, 0);
}

function showItem() {
  const item = items[album[position]];
  setZoom(false);
  const hasImage = Boolean(item.local);
  dialog.classList.toggle('document-only', !hasImage);
  el('visual').hidden = el('plate').hidden = el('zoom').hidden = !hasImage;
  el('image-failure').hidden = true;
  el('photo').alt = item.title;
  if (hasImage) el('photo').src = item.local;
  else el('photo').removeAttribute('src');
  el('kind').textContent = item.kind;
  el('item-date').textContent = item.date || '';
  el('caption').textContent = item.title;
  el('credit').textContent = item.author || '';
  el('annotation').textContent = item.description || '';
  el('annotation').hidden = !item.description;
  el('original').href = item.source;
  el('rights').textContent = item.license === 'PD' ? 'Общественное достояние' : item.license;
  el('rights').hidden = !item.licenseUrl || item.licenseUrl === item.original;
  if (item.licenseUrl) el('rights').href = item.licenseUrl;
  el('counter').textContent = (position + 1) + ' / ' + album.length;
  el('prev').disabled = el('next').disabled = album.length < 2;
  el('album-list').querySelector('[aria-current]')?.removeAttribute('aria-current');
  el('album-list').children[position].firstElementChild.setAttribute('aria-current', 'true');
  el('folio-body').scrollTop = 0;
}

function advance(by) {
  position = (position + by + album.length) % album.length;
  setIndex(false);
  showItem();
}
document.querySelectorAll('[data-context]').forEach(button => {
  button.addEventListener('click', () => {
    trigger = button;
    const chapter = button.closest('.chapter');
    album = albums[button.dataset.context];
    position = button.dataset.exhibit ? album.indexOf(button.dataset.exhibit) : 0;
    el('context-chapter').textContent = chapter.querySelector('h2').textContent;
    const sign = dialog.querySelector('.document-sign');
    sign.setAttribute('viewBox', chapter.querySelector('.chapter-sign').getAttribute('viewBox'));
    sign.firstElementChild.setAttribute('href', '#orn-' + chapter.id);
    renderIndex();
    setIndex(false);
    showItem();
    dialog.showModal();
    el('close-context').focus({preventScroll: true});
  });
});

el('zoom').addEventListener('click', () => setZoom(!el('plate').classList.contains('enlarged')));
el('photo').addEventListener('error', () => {
  if (!el('photo').hasAttribute('src') || el('photo').naturalWidth) return;
  el('plate').hidden = el('zoom').hidden = true;
  el('image-failure').hidden = false;
});
el('index-toggle').addEventListener('click', () => {
  const open = !dialog.classList.contains('index-open');
  setIndex(open);
  if (open) el('album-list').querySelector('[aria-current]').focus();
  else el('caption').focus({preventScroll:true});
});
smallFolio.addEventListener('change', () => {
  if (!dialog.open) return;
  setIndex(false);
  if (dialog.contains(document.activeElement) && !document.activeElement.getClientRects().length)
    el('caption').focus({preventScroll:true});
});
el('prev').addEventListener('click', () => advance(-1));
el('next').addEventListener('click', () => advance(1));
el('close-context').addEventListener('click', () => dialog.close());
dialog.addEventListener('close', () => trigger?.focus({preventScroll:true}));
dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
dialog.addEventListener('keydown', e => {
  if (el('zoom').getAttribute('aria-pressed') === 'true' || dialog.classList.contains('index-open')) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    advance(e.key === 'ArrowLeft' ? -1 : 1);
  }
});

function attachChart(figure) {
  const data = JSON.parse(figure.dataset.chart);
  const svg = figure.querySelector('.time-plot');
  const range = figure.querySelector('input[type="range"]');
  const labels = [...figure.querySelectorAll('[data-reading]')];
  const gap = figure.querySelector('[data-gap]');
  const cursor = svg.querySelector('.cursor');
  const date = figure.querySelector('.read-date');
  const markers = data.ys.map((_, j) => {
    const marker = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    marker.setAttribute('class', 'selected-point s' + j);
    marker.setAttribute('r', '3.8');
    svg.append(marker);
    return marker;
  });
  const choose = index => {
    const x = data.x[index];
    range.value = index;
    date.textContent = data.dates[index];
    cursor.setAttribute('d', 'M' + x + ' 10V146');
    labels.forEach((element, series) => {
      element.textContent = data.values[series][index];
      markers[series].setAttribute('cx', x);
      markers[series].setAttribute('cy', data.ys[series][index]);
    });
    if (gap) gap.textContent = data.gap[index];
    const reading = [...figure.querySelectorAll('.legend > span')].map(el => el.textContent.trim());
    range.setAttribute('aria-valuetext', [date.textContent, ...reading].join(', '));
  };
  function chooseAt(event) {
    const matrix = svg.getScreenCTM();
    if (!matrix) return;
    const localX = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse()).x;
    const nearest = data.x.reduce((best, x, i) =>
      Math.abs(x - localX) < Math.abs(data.x[best] - localX) ? i : best, 0);
    choose(nearest);
  }
  range.addEventListener('input', () => choose(Number(range.value)));
  svg.addEventListener('click', chooseAt);
  svg.addEventListener('pointermove', event => { if (event.pointerType === 'mouse') chooseAt(event); });
  choose(data.dates.length - 1);
  figure.querySelector('.period-control').hidden = false;
}

document.querySelectorAll('.time-chart').forEach(attachChart);
const nav = document.querySelector('.strip nav');
const chapterLinks = [...nav.querySelectorAll('a')];
const chapters = chapterLinks.map(a => document.getElementById(a.hash.slice(1)));
let active = -1;
let scheduled = false;
function updateChapter() {
  scheduled = false;
  const boundary = nav.getBoundingClientRect().height + window.innerHeight * .28;
  let index = -1;
  for (let i = 0; i < chapters.length; i++) {
    if (chapters[i].getBoundingClientRect().top <= boundary) index = i;
  }
  if (document.getElementById('references').getBoundingClientRect().top <= boundary) index = -1;
  if (active === index) return;
  if (active >= 0) chapterLinks[active].removeAttribute('aria-current');
  active = index;
  if (active < 0) return;
  const link = chapterLinks[active];
  link.setAttribute('aria-current', 'location');
  if (nav.scrollWidth > nav.clientWidth) {
    const box = nav.getBoundingClientRect();
    const item = link.getBoundingClientRect();
    if (item.left < box.left + 12 || item.right > box.right - 12) {
      nav.scrollLeft += item.left - box.left - (box.width - item.width) / 2;
    }
  }
}
function scheduleChapter() {
  if (!scheduled) {
    scheduled = true;
    requestAnimationFrame(updateChapter);
  }
}
window.addEventListener('scroll', scheduleChapter, { passive: true });
window.addEventListener('resize', scheduleChapter);
updateChapter();
