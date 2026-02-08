document.addEventListener('DOMContentLoaded', function () {
  const dataEl = document.getElementById('live-activity-data');
  const textEl = document.getElementById('live-activity-text');
  if (!dataEl || !textEl) return;

  let items = [];
  try {
    items = JSON.parse(dataEl.textContent || '[]');
  } catch (e) {
    items = [];
  }

  if (!items.length) return;

  let idx = 0;
  textEl.textContent = items[idx];
  setInterval(function () {
    idx = (idx + 1) % items.length;
    textEl.textContent = items[idx];
  }, 4000);
});
