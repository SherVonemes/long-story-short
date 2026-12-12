const dialog = document.querySelector('#context');
const el = id => document.getElementById(id);
const smallFolio = window.matchMedia('(max-width: 760px)');
let album = [];
let position = 0;
let trigger;

function setIndex(open) {
  const visible = open;
  setNotes(false);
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
    if (item.local) {
      const thumb = document.createElement('img');
      thumb.alt = '';
      thumb.loading = 'lazy';
      thumb.src = item.local;
      button.append(thumb);
    }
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

function setNotes(visible) {
  dialog.classList.toggle('show-notes', visible);
  el('info').setAttribute('aria-expanded', String(visible));
  el('notes').inert = !visible && !dialog.classList.contains('document-only');
}

function showItem() {
  const item = items[album[position]];
  setZoom(false);
  const hasImage = Boolean(item.local);
  dialog.classList.toggle('document-only', !hasImage);
  setNotes(false);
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
  el('original').href = item.reference || item.source;
  el('original').textContent = item.reference ? 'Данные ↗' : 'Открыть оригинал ↗';
  el('map-ref').hidden = !item.reference;
  el('map-ref').textContent = 'Картографическая основа ↗';
  if (item.reference) el('map-ref').href = item.source;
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
    const chapter = el(button.dataset.context);
    const chronicle = button.dataset.timeline;
    album = chronicle ? timeline : albums[button.dataset.context];
    position = chronicle ? timeline.indexOf(chronicle) : (button.dataset.exhibit ? album.indexOf(button.dataset.exhibit) : 0);
    el('context-chapter').textContent = chronicle ? 'Чувашия в четырёх десятилетиях' : chapter.querySelector('h2').textContent;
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

function toggleScale(event) {
  const box = el('plate');
  const pic = el('photo');
  const scale = Math.min(box.clientWidth / pic.naturalWidth, box.clientHeight / pic.naturalHeight);
  const width = pic.naturalWidth * scale;
  const height = pic.naturalHeight * scale;
  const byPhoto = event.target === pic;
  const x = byPhoto ? (event.offsetX - (box.clientWidth - width)/2) / width : 0.5;
  const y = byPhoto ? (event.offsetY - (box.clientHeight - height)/2) / height : 0.5;
  const expand = !box.classList.contains('enlarged');
  if (expand) pic.style.setProperty('--enlargement', Math.max(box.clientWidth * 1.8, width * 2.3) + 'px');
  setZoom(expand);
  if (expand) {
    box.scrollLeft = box.scrollWidth*x - box.clientWidth/2;
    box.scrollTop = box.scrollHeight*y - box.clientHeight/2;
  }
}
el('zoom').addEventListener('click', toggleScale);
el('photo').addEventListener('click', toggleScale);
el('info').addEventListener('click', () => {
  setNotes(!dialog.classList.contains('show-notes'));
  if (dialog.classList.contains('show-notes')) el('hide-notes').focus();
});
el('hide-notes').addEventListener('click', () => {setNotes(false); el('info').focus()});
dialog.addEventListener('cancel', e => {
  if(dialog.classList.contains('show-notes')) {e.preventDefault(); el('hide-notes').click()}
  else if(dialog.classList.contains('index-open')) {e.preventDefault(); el('index-toggle').click()}
  else if(el('plate').classList.contains('enlarged')) {e.preventDefault(); setZoom(false)}
});
let swipe;
el('plate').addEventListener('touchstart', event => {
  swipe = event.touches.length === 1 && !el('plate').classList.contains('enlarged') ? event.touches[0] : null;
}, {passive:true});
el('plate').addEventListener('touchend', event => {
  if(!swipe) return;
  const dx=event.changedTouches[0].clientX-swipe.clientX, dy=event.changedTouches[0].clientY-swipe.clientY;
  if(Math.abs(dx)>50 && Math.abs(dx)>Math.abs(dy)*1.8) advance(dx<0 ? 1 : -1);
  swipe=null;
}, {passive:true});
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

for (const sheet of document.querySelectorAll('.cities-sheet')) {
  const format = (v, sign = false) => v.toLocaleString('ru-RU', {
    maximumFractionDigits: 1, signDisplay: sign ? 'exceptZero' : 'auto'
  }).replace('-', '−');
  for (const button of sheet.querySelectorAll('[data-year]')) {
    button.addEventListener('click', () => {
      const year = button.dataset.year;
      sheet.querySelectorAll('[data-year]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
      sheet.querySelector('[data-selected]').textContent = year;
      for (const row of sheet.querySelectorAll('[data-history]')) {
        const series = JSON.parse(row.dataset.history);
        const value = series[year];
        const diff = (value/series[1989]-1)*100;
        row.cells[2].textContent = value == null ? '—' : format(value);
        row.cells[3].textContent = value == null ? '—' : format(diff,true)+'%';
        row.cells[3].className = diff<0?'loss':diff>0?'gain':'';
      }
    });
  }
}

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
  const companion = figure.closest('.pair-mortgages,.pair-prices,.pair-grain,.pair-grp,.pair-stock,.pair-countyRye,.pair-grainHarvest');
  const choose = (index, sync = true) => {
    if (sync && companion) {
      for (const other of companion.querySelectorAll('.time-chart')) {
        if (other !== figure) other.dispatchEvent(new CustomEvent('compare', {detail:data.dates[index]}));
      }
    }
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
  figure.addEventListener('compare', e => {
    const index = data.dates.indexOf(e.detail);
    if (index >= 0) choose(index, false);
  });
  choose(data.dates.length - 1, false);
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

// Build the index from the actual tables. Each series has its own bookmark,
// including those behind disclosures and those sharing a plot.
const directory = el('directory');
const query = el('find-series');
const normalize = text => text.toLowerCase().replaceAll('ё', 'е');
const catalogue = [...document.querySelectorAll('[data-series]')].map(series => {
  const figure = series.closest('figure');
  const chapter = series.closest('.chapter');
  const key = series.dataset.series;
  const rows = series.querySelectorAll('tbody tr');
  const year = row => row.cells[0].textContent.match(/\d{4}/)?.[0] || '';
  const dates = [...new Set([year(rows[0]), year(rows[rows.length-1])])].join('–');
  const title = series.querySelector('h4').textContent;
  const label = chapterLinks[chapters.indexOf(chapter)].textContent;
  const text = [label, title, figure.querySelector('h3').textContent,
    series.querySelector('p').textContent,
    ...[...rows].map(r => r.cells[0].textContent)].join(' ');
  return {key, title, dates, label, figure, search:normalize(text)};
});

function filterCatalogue() {
  const words = normalize(query.value).trim().split(/\s+/).map(w => w.length > 4 ? w.replace(/[аяыеиу]$/, '') : w);
  const hits = catalogue.filter(row => words.every(w => row.search.includes(w)));
  el('matches').textContent = 'Найдено ' + hits.length + ' из ' + catalogue.length;
  const list = el('results-list');
  const links = hits.map(row => {
    const link = document.createElement('a');
    link.href = '#chart-' + row.key;
    const name = document.createElement('strong');
    const info = document.createElement('span');
    name.textContent = row.title;
    info.textContent = [row.label, row.dates].filter(Boolean).join(' · ');
    link.append(name, info);
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      directory.close();
      if (location.hash === link.hash) revealChart();
      else location.hash = link.hash;
    });
    return link;
  });
  list.replaceChildren(...links);
  if (!hits.length) list.textContent = 'Попробуйте другое слово или год.';
  list.scrollTop = 0;
}
function revealChart() {
  if (!location.hash.startsWith('#chart-')) return;
  const target = catalogue.find(row => '#chart-' + row.key === location.hash);
  if (!target) return;
  const {figure} = target;
  const fold = figure.closest('details.more');
  if (fold) fold.open = true;
  figure.tabIndex = -1;
  figure.focus({preventScroll:true});
  figure.scrollIntoView({block:'start', behavior:'instant'});
  scheduleChapter();
}
document.querySelectorAll('.open-directory').forEach(button => {
  button.addEventListener('click', () => {
    filterCatalogue();
    directory.showModal();
    query.focus();
    query.select();
  });
});
el('directory-close').addEventListener('click', () => directory.close());
directory.addEventListener('click', event => { if (event.target === directory) directory.close(); });
query.addEventListener('input', filterCatalogue);
query.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.isComposing) {
    event.preventDefault();
    el('results-list').querySelector('a')?.click();
  }
});
window.addEventListener('hashchange', revealChart);
document.fonts.ready.then(revealChart);

// A printed URL can point directly at an image, including a map.
function showPhotoLink() {
  if (!location.hash.startsWith('#photo-')) return;
  const key = location.hash.slice(7);
  const chapter = Object.keys(albums).find(id => albums[id].includes(key));
  if (!chapter) return;
  const onFilm = timeline.includes(key);
  const opener = onFilm ? document.querySelector('[data-timeline]') : el(chapter).querySelector('.ctx');
  (onFilm ? el('photos') : el(chapter)).scrollIntoView({block:'start', behavior:'instant'});
  opener.click();
  position = album.indexOf(key);
  showItem();
}
window.addEventListener('hashchange', showPhotoLink);
document.fonts.ready.then(showPhotoLink);
