const dialog = document.querySelector('#context');
const el = id => document.getElementById(id);
let album = [];
let position = 0;
let trigger;

function resetZoom() {
  el('plate').classList.remove('enlarged');
  el('zoom').setAttribute('aria-pressed', 'false');
  el('zoom').textContent = 'Увеличить';
  el('plate').scrollTo(0, 0);
}

function showItem() {
  const item = items[album[position]];
  resetZoom();
  dialog.classList.toggle('document-only', !item.local);
  el('plate').hidden = !item.local;
  el('zoom').hidden = !item.local;
  if (item.local) el('photo').src = item.local;
  else el('photo').removeAttribute('src');
  el('photo').alt = item.title;
  el('kind').textContent = item.kind + '  /  ' + item.date;
  el('caption').textContent = item.title;
  el('credit').textContent = item.author;
  el('annotation').textContent = item.description || '';
  el('annotation').hidden = !item.description;
  el('original').href = item.source;
  el('rights').textContent = item.license === 'PD' ? 'Общественное достояние' : item.license;
  el('rights').hidden = !item.licenseUrl || item.licenseUrl === item.original;
  if (item.licenseUrl) el('rights').href = item.licenseUrl;
  el('counter').textContent = (position + 1) + ' / ' + album.length;
  el('prev').disabled = el('next').disabled = album.length < 2;
  el('folio-body').scrollTop = 0;
}

function advance(by) {
  position = (position + by + album.length) % album.length;
  showItem();
}

document.querySelectorAll('[data-context]').forEach(button => {
  button.addEventListener('click', () => {
    trigger = button;
    album = albums[button.dataset.context];
    position = button.dataset.exhibit ? album.indexOf(button.dataset.exhibit) : 0;
    el('context-chapter').textContent = button.closest('section').querySelector('h2').textContent;
    showItem();
    dialog.showModal();
    el('close-context').focus({preventScroll: true});
  });
});
function toggleZoom() {
  const expanded = el('plate').classList.toggle('enlarged');
  el('zoom').setAttribute('aria-pressed', String(expanded));
  el('zoom').textContent = expanded ? 'Уменьшить' : 'Увеличить';
}
el('zoom').addEventListener('click', toggleZoom);
el('prev').addEventListener('click', () => advance(-1));
el('next').addEventListener('click', () => advance(1));
el('close-context').addEventListener('click', () => dialog.close());
dialog.addEventListener('close', () => trigger?.focus({preventScroll:true}));
dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
dialog.addEventListener('keydown', event => {
  if (el('zoom').getAttribute('aria-pressed') === 'true') return;
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault();
    advance(event.key === 'ArrowLeft' ? -1 : 1);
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
