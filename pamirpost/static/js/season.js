/* Pamir Post — seasonal particles (Shamsi seasons).
   Reads <body data-season="winter|autumn|spring|summer"> set by the
   `season` context processor; (re)builds the fixed overlay layer.
   The layer is rebuilt after every htmx boosted navigation because
   body innerHTML swaps wipe it. */
(function () {
  'use strict';

  var COUNTS = { winter: 54, autumn: 24, spring: 18, summer: 14 };

  function rand(a, b) { return a + Math.random() * (b - a); }
  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

  function makeShape(key) {
    var s = document.createElement('span');
    s.className = 'pp-shape';
    if (key === 'winter') {
      /* real snowfall has depth: far flakes are tiny & faint, near ones are
         big soft out-of-focus blobs (bokeh). Weighted pick: 40/40/20. */
      s.classList.add('pp-flake');
      var depth = pick(['far', 'far', 'mid', 'mid', 'near']);
      s.classList.add('pp-' + depth);
      var size = depth === 'near' ? rand(7, 13)
               : depth === 'mid'  ? rand(4, 7)
               :                    rand(2, 4);
      s.style.width = size.toFixed(1) + 'px';
      s.style.height = size.toFixed(1) + 'px';
      s.style.opacity = (depth === 'near' ? rand(0.75, 0.95)
                       : depth === 'mid'  ? rand(0.5, 0.8)
                       :                    rand(0.35, 0.55)).toFixed(2);
      /* each flake sways on its own rhythm — no synchronized motion */
      s.style.setProperty('--swayDur', rand(2.2, 4.6).toFixed(1) + 's');
      s.style.setProperty('--swayAmp', rand(0.8, 2.6).toFixed(1) + 'vw');
    } else if (key === 'autumn') {
      s.classList.add('pp-leaf');
      var L = rand(18, 32);
      s.style.width = L.toFixed(1) + 'px';
      s.style.height = L.toFixed(1) + 'px';
      s.style.setProperty('--c1', pick(['#d97706', '#b45309', '#ca8a04', '#9a3412', '#c2410c']));
      s.style.setProperty('--c2', pick(['#f59e0b', '#dc2626', '#854d0e', '#ea580c', '#a16207']));
      s.style.setProperty('--spin', rand(2.6, 4.5).toFixed(1) + 's');
    } else if (key === 'spring') {
      s.classList.add('pp-petal');
      var P = rand(9, 16);
      s.style.width = P.toFixed(1) + 'px';
      s.style.height = P.toFixed(1) + 'px';
      s.style.setProperty('--c1', pick(['#f9a8d4', '#fda4af', '#f0abfc']));
      s.style.setProperty('--c2', pick(['#ec4899', '#e11d48', '#d946ef']));
      s.style.setProperty('--spin', rand(3, 5).toFixed(1) + 's');
    } else {
      s.classList.add('pp-glint');
      var G = rand(3, 7);
      s.style.width = G.toFixed(1) + 'px';
      s.style.height = G.toFixed(1) + 'px';
    }
    return s;
  }

  function build(layer, key) {
    var n = COUNTS[key] || 0;
    if (!n) return;
    var small = window.innerWidth < 520;
    var count = small ? Math.round(n / 2) : n;

    layer.innerHTML = '';
    var tint = document.createElement('div');
    tint.className = 'pp-tint';
    layer.appendChild(tint);

    for (var i = 0; i < count; i++) {
      var drop = document.createElement('span');
      drop.className = 'pp-drop' + (key === 'summer' ? ' pp-rise' : '');
      var shape = makeShape(key);
      var d, sway;
      if (key === 'winter') {
        /* deeper (far) snow falls slower; near snow sweeps across faster */
        var near = shape.classList.contains('pp-near');
        var mid  = shape.classList.contains('pp-mid');
        d    = near ? rand(7, 11)  : mid ? rand(10, 15) : rand(15, 21);
        sway = near ? rand(-12, 12) : rand(-7, 7);
      } else {
        d    = rand(9, 18);
        sway = rand(-9, 9);
      }
      drop.style.left = rand(-4, 100).toFixed(2) + 'vw';
      drop.style.setProperty('--d', d.toFixed(1) + 's');
      /* start already spread through the whole cycle, not bunched at top */
      drop.style.setProperty('--delay', (-rand(0, d)).toFixed(1) + 's');
      drop.style.setProperty('--sway', sway.toFixed(1) + 'vw');
      drop.appendChild(shape);
      layer.appendChild(drop);
    }
  }

  function init() {
    var key = document.body && document.body.getAttribute('data-season');
    if (!key) return;
    var layer = document.getElementById('pp-season');
    if (layer && layer.childElementCount) return; /* already decorated */
    if (!layer) {
      layer = document.createElement('div');
      layer.id = 'pp-season';
      layer.setAttribute('aria-hidden', 'true');
      document.body.appendChild(layer);
    }
    build(layer, key);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
  document.body.addEventListener('htmx:afterSettle', init);

  /* small debug/QA hook: ppSeason.preview('winter') forces a season locally */
  window.ppSeason = {
    init: init,
    preview: function (key) {
      if (key) document.body.setAttribute('data-season', key);
      var l = document.getElementById('pp-season');
      if (l) l.remove();
      init();
    },
  };
})();
