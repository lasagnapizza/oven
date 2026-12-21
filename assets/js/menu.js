(function () {
  // The footer knows when you sat down.
  var clock = document.querySelector('[data-clock]');
  if (clock) {
    var seated = new Date();
    var hm = function (d) {
      return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    };
    var tick = function () {
      clock.textContent = 'You were seated at ' + hm(seated) + '. It is ' + hm(new Date()) + ' and the oven is on.';
    };
    tick();
    setInterval(tick, 20000);
  }

  // The room changes only while nobody is looking: when its photo has been
  // scrolled out of view, or the tab has been left. It never goes back.
  var room = document.querySelector('[data-room]');
  if (room) {
    var shots = room.querySelectorAll('img');
    var caption = room.querySelector('[data-caption-text]');
    var now = 0;

    window.addEventListener('load', function () {
      shots.forEach(function (img) {
        if (img.dataset.src) img.src = img.dataset.src;
      });
    });

    var turn = function () {
      var next = shots[now + 1];
      if (!next || !next.complete || !next.naturalWidth) return;
      shots[now].classList.remove('is-on');
      shots[now].setAttribute('aria-hidden', 'true');
      next.classList.add('is-on');
      next.removeAttribute('aria-hidden');
      caption.textContent = next.dataset.caption;
      now += 1;
    };

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) turn();
    });

    if ('IntersectionObserver' in window) {
      var seen = false;
      new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) seen = true;
        else if (seen) {
          seen = false;
          turn();
        }
      }).observe(room);
    }
  }
})();
