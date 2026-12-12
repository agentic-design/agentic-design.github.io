// The figures and evidence are exported from the local research artifacts.
export async function setupVerification() {
  const root = document.querySelector('#verification');
  const buttons = [...root.querySelectorAll('[data-check]')];
  const select = root.querySelector('#verification-select');
  const image = root.querySelector('#verification-image');
  const base = 'assets/verification/';
  let items;
  try {
    const response = await fetch(`${base}manifest.json`);
    if (!response.ok) throw new Error('Verification manifest unavailable');
    items = await response.json();
  } catch {
    root.querySelector('#verification-status').textContent = 'The figures remain available through the download links.';
    return;
  }
  let index = 0;
  function show(next) {
    index = (next + items.length) % items.length;
    const item = items[index];
    select.value = item.id;
    buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.check === item.id)));
    image.src = `${base}${item.id}.webp`;
    image.alt = item.alt;
    root.querySelector('#verification-full').href = `${base}${item.id}.png`;
    root.querySelector('#verification-example').textContent = item.example;
    root.querySelector('#verification-caption').textContent = item.description;
    root.querySelector('#verification-note').textContent = item.note;
    root.querySelector('#verification-status').textContent = `${index + 1} of ${items.length}: ${item.title}`;
    root.querySelectorAll('[data-format]').forEach(link => { link.href = `${base}${item.id}.${link.dataset.format}`; });
  }
  buttons.forEach(button => button.addEventListener('click', () => show(items.findIndex(item => item.id === button.dataset.check))));
  select.addEventListener('change', () => show(items.findIndex(item => item.id === select.value)));
  root.querySelector('[data-verification-prev]').addEventListener('click', () => show(index - 1));
  root.querySelector('[data-verification-next]').addEventListener('click', () => show(index + 1));
  root.querySelector('.verification-checks').addEventListener('keydown', event => {
    const current = buttons.indexOf(document.activeElement);
    if (current < 0) return;
    let next;
    if (event.key === 'ArrowRight') next = (current + 1) % buttons.length;
    else if (event.key === 'ArrowLeft') next = (current + buttons.length - 1) % buttons.length;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = buttons.length - 1;
    else return;
    event.preventDefault(); buttons[next].focus(); show(next);
  });
  show(0);
}
