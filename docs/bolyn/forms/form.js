if (window.location.hostname === 'www.ultramilausha.tatar') {
  const canonical = new URL(window.location.href);
  canonical.hostname = 'ultramilausha.tatar';
  window.location.replace(canonical);
}

const form = document.forms.namedItem('bolyn-feedback');
const status = form.querySelector('.status');
const submit = form.querySelector('button[type="submit"]');

for (const prompt of form.querySelectorAll('.follow-up')) {
  const question = prompt.closest('fieldset');
  const details = prompt.closest('details');
  const answer = details.querySelector('textarea');

  const updateFollowUp = () => {
    const show = Boolean(question.querySelector('[data-follow-up]:checked'));
    prompt.hidden = !show;
    if (show) {
      answer.setAttribute('aria-describedby', prompt.id);
      details.open = true;
    } else {
      answer.removeAttribute('aria-describedby');
    }
  };

  question.addEventListener('change', (event) => {
    if (event.target.type === 'radio') updateFollowUp();
  });
  updateFollowUp();
}

form.addEventListener('input', () => {
  status.textContent = '';
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (submit.disabled) return;

  const data = new FormData(form);
  const hasAnswer = Array.from(data).some(([name, value]) =>
    !['form-name', 'nickname', 'participant-name'].includes(name) && value.trim()
  );
  if (!hasAnswer) {
    status.textContent = 'Зинһар, кимендә бер сорауга җавап бир.';
    return;
  }

  submit.disabled = true;
  status.textContent = 'Җаваплар җибәрелә…';
  try {
    const response = await fetch(form.action, {
      method: 'POST',
      credentials: 'omit',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams(data),
    });
    if (!response.ok) throw new Error('Form submission failed');
    window.location.assign('./thanks/');
  } catch {
    submit.disabled = false;
    status.textContent = 'Җаваплар җибәрелмәде. Тагын бер тапкыр җибәреп кара.';
  }
});

window.addEventListener('pageshow', (event) => {
  if (event.persisted) {
    submit.disabled = false;
    status.textContent = '';
  }
});
