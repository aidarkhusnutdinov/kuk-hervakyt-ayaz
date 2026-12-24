const poems = [...document.querySelectorAll('[data-work]')];
const languageLinks = [...document.querySelectorAll('[data-language]')];
const contents = document.querySelector('.contents details');
const contentsLinks = new Map(
  [...document.querySelectorAll('.contents a')].map(link => [link.hash.slice(1), link])
);

const compactContents = matchMedia('(max-width: 52rem)');

if (contents) {
  contents.open = !compactContents.matches;
  compactContents.addEventListener('change', event => {
    contents.open = !event.matches;
  });
  contents.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!compactContents.matches || !link || event.metaKey || event.ctrlKey ||
        event.altKey || event.shiftKey) return;

    const target = document.getElementById(link.hash.slice(1));
    if (!target) return;
    event.preventDefault();
    contents.open = false;
    if (location.hash !== link.hash) history.pushState(null, '', link.hash);
    target.querySelector('h2').focus({ preventScroll: true });
    target.scrollIntoView();
  });
}

let activePoem;
function markPoem(poem) {
  if (poem === activePoem) return;
  contentsLinks.get(activePoem?.id)?.removeAttribute('aria-current');
  contentsLinks.get(poem?.id)?.setAttribute('aria-current', 'location');
  activePoem = poem;

  const available = poem?.dataset.languages.split(' ') ?? [];
  for (const link of languageLinks) {
    link.hash = available.includes(link.dataset.language) ? poem.id : '';
  }
}

function updateReadingPosition() {
  const readingLine = document.querySelector('.masthead').getBoundingClientRect().bottom + 84;
  let current = null;
  for (const poem of poems) {
    if (poem.getBoundingClientRect().top > readingLine) break;
    current = poem;
  }
  markPoem(current);
}

if (poems.length) {
  let scheduled = false;
  function scheduleUpdate() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      updateReadingPosition();
    });
  }

  updateReadingPosition();
  window.addEventListener('scroll', scheduleUpdate, { passive: true });
  window.addEventListener('resize', scheduleUpdate);
  window.addEventListener('load', scheduleUpdate);
  window.addEventListener('hashchange', scheduleUpdate);
  document.fonts.ready.then(scheduleUpdate);
}

document.addEventListener('click', event => {
  const button = event.target.closest('.audio-toggle');
  if (!button) return;
  const panel = document.getElementById(button.getAttribute('aria-controls'));
  panel.hidden = !panel.hidden;
  for (const toggle of button.closest('article').querySelectorAll('.audio-toggle')) {
    toggle.setAttribute('aria-expanded', String(!panel.hidden));
  }
  if (panel.hidden) {
    panel.querySelector('audio').pause();
  } else {
    panel.querySelector('audio').focus();
  }
});
