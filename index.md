---
layout: default
title: "lasagna.pizza"
---
<div id="player" hidden>
  <button id="close" aria-label="Close">&times;</button>
</div>
<script>
  var player = document.getElementById('player');
  document.body.addEventListener('click', function (e) {
    if (!player.hidden || e.target.closest('#player')) return;
    var iframe = document.createElement('iframe');
    iframe.src = 'https://www.youtube.com/embed/qkP2F7kWn7A?autoplay=1&rel=0';
    iframe.allow = 'autoplay; encrypted-media; fullscreen';
    iframe.allowFullscreen = true;
    player.appendChild(iframe);
    player.hidden = false;
  });
  document.getElementById('close').addEventListener('click', function () {
    var iframe = player.querySelector('iframe');
    if (iframe) iframe.remove();
    player.hidden = true;
  });
</script>
