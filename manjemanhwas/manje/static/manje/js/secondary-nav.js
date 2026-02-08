(function () {
  'use strict';

  function closeAll() {
    document.querySelectorAll('.sec-nav-item.open').forEach(function (el) {
      el.classList.remove('open');
      var btn = el.querySelector('.sec-nav-btn');
      if (btn) btn.setAttribute('aria-expanded', 'false');
      var panel = el.querySelector('.dropdown-panel');
      if (panel) panel.setAttribute('aria-hidden', 'true');
    });
  }

  function toggleItem(item) {
    var isOpen = item.classList.contains('open');
    closeAll();
    if (!isOpen) {
      item.classList.add('open');
      var btn = item.querySelector('.sec-nav-btn');
      if (btn) btn.setAttribute('aria-expanded', 'true');
      var panel = item.querySelector('.dropdown-panel');
      if (panel) panel.setAttribute('aria-hidden', 'false');
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    var items = Array.prototype.slice.call(document.querySelectorAll('.sec-nav-item'));

    items.forEach(function (item) {
      var btn = item.querySelector('.sec-nav-btn');
      var panel = item.querySelector('.dropdown-panel');
      if (!btn || !panel) return;

      var isTouch = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
      if (!isTouch) {
        item.addEventListener('mouseenter', function () {
          item.classList.add('open');
          btn.setAttribute('aria-expanded', 'true');
          panel.setAttribute('aria-hidden', 'false');
        });
        item.addEventListener('mouseleave', function () {
          item.classList.remove('open');
          btn.setAttribute('aria-expanded', 'false');
          panel.setAttribute('aria-hidden', 'true');
        });
      }

      btn.addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        toggleItem(item);
      });

      btn.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          toggleItem(item);
        } else if (ev.key === 'Escape') {
          closeAll();
          btn.focus();
        }
      });
    });

    document.addEventListener('click', function (ev) {
      var inside = ev.target.closest('.secondary-nav');
      if (!inside) closeAll();
    });

    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') closeAll();
    });

    function alignPanels() {
      var list = document.querySelector('.sec-nav-list');
      if (!list) return;
      var listRect = list.getBoundingClientRect();
      items.forEach(function (item) {
        var panel = item.querySelector('.dropdown-panel');
        if (!panel) return;
        panel.classList.remove('right-align');
        var panelRect = panel.getBoundingClientRect();
        if (panelRect.right > window.innerWidth - 8) {
          panel.classList.add('right-align');
        }
      });
    }

    window.addEventListener('resize', function () { try { alignPanels(); } catch (e) {} });
    try { alignPanels(); } catch (e) {}
  });
})();
