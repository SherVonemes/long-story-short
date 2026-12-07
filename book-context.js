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
    position = 0;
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
