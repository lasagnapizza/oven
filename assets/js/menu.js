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

  // One thing in the room changes each time: when the flash goes off because you pointed at
  // the photo, or when the tab has been left. It never goes back. The first photo is the whole
  // room. Each one after it is clear except for what changed, and is laid over the ones before.
  var room = document.querySelector('[data-room]');
  if (room) {
    var shots = room.querySelectorAll('img');
    var caption = room.querySelector('[data-caption-text]');
    var now = 0;
    var last = 0;

    window.addEventListener('load', function () {
      shots.forEach(function (img) {
        if (img.dataset.src) img.src = img.dataset.src;
      });
    });

    var turn = function () {
      var next = shots[now + 1];
      if (!next || !next.complete || !next.naturalWidth) return;
      shots[now].setAttribute('aria-hidden', 'true');
      next.classList.add('is-on');
      next.removeAttribute('aria-hidden');
      caption.textContent = next.dataset.caption;
      now += 1;
    };

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) turn();
    });

    // The flash is in the stylesheet and starts at the same moment, so it covers the change.
    // Not twice in a row: a pointer that wobbles on the edge would use up the whole room.
    room.addEventListener('pointerenter', function (e) {
      if (e.pointerType !== 'mouse' || e.timeStamp - last < 1500) return;
      last = e.timeStamp;
      turn();
    });

    // A phone has nothing to point with. There the room changes while its photo is scrolled away.
    if (!window.matchMedia('(hover: hover)').matches && 'IntersectionObserver' in window) {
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
