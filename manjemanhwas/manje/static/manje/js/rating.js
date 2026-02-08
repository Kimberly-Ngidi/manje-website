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

function highlightStars(container, selected) {
  container.querySelectorAll('.star-btn').forEach(btn => {
    const s = parseInt(btn.dataset.score, 10);
    btn.textContent = s <= selected ? '★' : '☆';
    btn.style.color = s <= selected ? '#FFD166' : '#666';
  });
}

document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.star-rating').forEach(function (container) {
    const slug = container.dataset.slug;
    // initial highlight if server provided user_rating via data attribute (optional)
    container.querySelectorAll('.star-btn').forEach(btn => {
      btn.addEventListener('click', function () {
        const score = parseInt(this.dataset.score, 10);
        const csrftoken = getCookie('csrftoken');
        fetch(`/series/${slug}/rate/`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-CSRFToken': csrftoken
          },
          body: `score=${score}`
        }).then(resp => {
          if (!resp.ok) throw new Error('Network response not ok');
          return resp.text();
        }).then(() => {
          // after successful rating, update UI: highlight stars and refresh avg via small GET
          highlightStars(container, score);
          // fetch series page fragment to update avg and count
          fetch(window.location.href, { headers: { 'X-Requested-With': 'XMLHttpRequest' } }).then(r => r.text()).then(html => {
            try {
              const tmp = document.createElement('div'); tmp.innerHTML = html;
              const newAvg = tmp.querySelector('#avg-rating');
              const newCount = tmp.querySelector('#rating-count');
              if (newAvg) document.querySelector('#avg-rating').textContent = newAvg.textContent;
              if (newCount) document.querySelector('#rating-count').textContent = newCount.textContent;
            } catch (e) {}
          }).catch(() => {});
        }).catch(() => alert('Could not submit rating.'));
      });
    });
  });
});
