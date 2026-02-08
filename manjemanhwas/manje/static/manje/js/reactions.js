function getCookie(name) {
  const cookies = document.cookie ? document.cookie.split('; ') : [];
  for (let i = 0; i < cookies.length; i++) {
    const parts = cookies[i].split('=');
    const key = decodeURIComponent(parts.shift());
    const value = parts.join('=');
    if (key === name) return decodeURIComponent(value);
  }
  return null;
}

function clearReactedState(container) {
  container.querySelectorAll('.reaction-link').forEach(btn => {
    btn.classList.remove('reacted');
  });
}

function handleReactionClick(event, el) {
  if (event) event.preventDefault();
  const btn = el;
  if (!btn) return;
  const container = btn.closest('.reaction-actions');
  if (!container) return;
  const action = container.dataset.action;
  const reaction = btn.dataset.reaction;
  if (!action || !reaction) return;

  const csrftoken = getCookie('csrftoken');
  fetch(action, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
      'X-CSRFToken': csrftoken
    },
    body: `reaction=${encodeURIComponent(reaction)}`
  }).then(resp => {
    if (!resp.ok) throw new Error('Network response not ok');
    clearReactedState(container);
    btn.classList.add('reacted');
    btn.classList.add('react-animate');
    setTimeout(() => btn.classList.remove('react-animate'), 220);
  }).catch(() => {
    window.location.href = action;
  });
}

document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.reaction-link').forEach(function (btn) {
    btn.addEventListener('keydown', function (event) {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      handleReactionClick(event, btn);
    });
  });
});
