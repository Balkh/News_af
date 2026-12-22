/* Pamir Post — app.js (runs once; re-inits per htmx swap) */
(function () {
  'use strict';

  /* ---------- helpers ---------- */
  var FA = '۰۱۲۳۴۵۶۷۸۹';
  function faDigits(s) {
    return String(s).replace(/\d/g, function (d) { return FA[+d]; });
  }
  function bodyLang() {
    var b = document.body;
    return (b && (b.getAttribute('lang') || b.dataset.lang)) || 'fa';
  }

  /* ---------- CSRF: always send the fresh token from the cookie ----------
     The static hx-headers token on <body> can go stale across sessions;
     the cookie is always current, so prefer it on every htmx request. */
  function csrfCookie() {
    var m = document.cookie.match(/(?:^|; )csrftoken=([^;]*)/);
    return m ? decodeURIComponent(m[1]) : '';
  }
  document.body.addEventListener('htmx:configRequest', function (e) {
    var t = csrfCookie();
    if (t) e.detail.headers['X-CSRFToken'] = t;
  });

  /* ---------- visible error toast (never fail silently) ---------- */
  function toast(msg) {
    var t = document.getElementById('pp-toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'pp-toast';
      t.className = 'pp-toast';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.classList.add('is-on');
    clearTimeout(t.__timer);
    t.__timer = setTimeout(function () { t.classList.remove('is-on'); }, 4200);
  }
  document.body.addEventListener('htmx:responseError', function () {
    var lang = bodyLang();
    toast(lang === 'fa'
      ? 'ارسال ناموفق بود — لطفاً صفحه را یک بار رفرش کن و دوباره تلاش کن.'
      : 'Sending failed — please refresh the page once and try again.');
  });
  document.body.addEventListener('htmx:sendError', function () {
    var lang = bodyLang();
    toast(lang === 'fa'
      ? 'ارتباط برقرار نشد — اینترنتت را بررسی کن.'
      : 'Connection failed — please check your network.');
  });

  /* ---------- theme (night / day) ---------- */
  function setCookie(name, value) {
    document.cookie = name + '=' + value + '; path=/; max-age=31536000; samesite=lax';
  }
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('#theme-toggle');
    if (!btn) return;
    var dark = document.documentElement.classList.toggle('dark');
    setCookie('pp-theme', dark ? 'dark' : 'light');
  });

  /* ---------- relative time ---------- */
  var RTF_FA = null, RTF_EN = null;
  function relTime(iso, lang) {
    var t = new Date(iso).getTime();
    if (isNaN(t)) return '';
    var diffSec = Math.max(1, Math.round((Date.now() - t) / 1000));
    if (diffSec < 90) return lang === 'fa' ? 'همین حالا' : 'just now';
    var diffMin = Math.round(diffSec / 60);
    if (diffMin < 60) {
      if (lang === 'fa') return faDigits(diffMin) + ' دقیقه پیش';
      return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(-diffMin, 'minute');
    }
    var diffHr = Math.round(diffMin / 60);
    if (diffHr < 24) {
      if (lang === 'fa') return faDigits(diffHr) + ' ساعت پیش';
      return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(-diffHr, 'hour');
    }
    var diffDay = Math.round(diffHr / 24);
    if (diffDay < 7) {
      if (lang === 'fa') return faDigits(diffDay) + ' روز پیش';
      return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(-diffDay, 'day');
    }
    return null; /* fall back to server text */
  }
  function timeAgoAll() {
    var lang = bodyLang();
    var els = document.querySelectorAll('time[data-ts]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var txt = relTime(el.getAttribute('data-ts'), lang);
      if (txt) el.textContent = txt;
    }
  }
  setInterval(timeAgoAll, 45000);

  /* ---------- search overlay ---------- */
  var overlay = null, searchInput = null;
  function openSearch() {
    if (!overlay) return;
    overlay.hidden = false;
    setTimeout(function () { if (searchInput) searchInput.focus(); }, 30);
  }
  function closeSearch() {
    if (!overlay) return;
    overlay.hidden = true;
    if (searchInput) searchInput.value = '';
  }
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (overlay && overlay.hidden) openSearch(); else closeSearch();
    }
    if (e.key === 'Escape') closeSearch();
  });
  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-search-open]')) { e.preventDefault(); openSearch(); }
    if (e.target.closest('[data-search-close]')) closeSearch();
  });

  /* ---------- copy link ---------- */
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-copy]');
    if (!btn) return;
    var label = btn.querySelector('[data-copy-label]');
    var old = label ? label.textContent : '';
    navigator.clipboard.writeText(window.location.href).then(function () {
      if (!label) return;
      var lang = bodyLang();
      label.textContent = lang === 'fa' ? 'لینک کپی شد!' : 'Copied!';
      setTimeout(function () { label.textContent = old; }, 1800);
    }).catch(function () {});
  });

  /* ---------- donate amount chips ---------- */
  document.addEventListener('click', function (e) {
    var chip = e.target.closest('.amount-chip');
    if (!chip) return;
    var box = chip.closest('.donate-box');
    if (!box) return;
    var input = box.querySelector('#amount-input');
    if (input) input.value = chip.getAttribute('data-amount');
    var chips = box.querySelectorAll('.amount-chip');
    for (var i = 0; i < chips.length; i++) chips[i].classList.remove('is-on');
    chip.classList.add('is-on');
  });

  /* ---------- reading progress ---------- */
  window.addEventListener('scroll', function () {
    var bar = document.getElementById('progress');
    if (!bar) return;
    var h = document.documentElement.scrollHeight - window.innerHeight;
    var p = h > 0 ? Math.min(1, window.scrollY / h) : 1;
    bar.style.width = (p * 100).toFixed(1) + '%';
  }, { passive: true });

  /* ---------- advanced hero slider ---------- */
  var Slider = function (root) {
    var self = this;
    this.root = root;
    this.slides = Array.prototype.slice.call(root.querySelectorAll('.hs-slide'));
    this.dots = Array.prototype.slice.call(root.querySelectorAll('.hs-dot'));
    this.prevBtn = root.querySelector('.hs-prev');
    this.nextBtn = root.querySelector('.hs-next');
    this.curEl = root.querySelector('.hs-cur');
    this.bar = root.querySelector('.hs-bar');
    this.index = Math.max(0, this.slides.findIndex(function (s) { return s.classList.contains('is-active'); }));
    this.DUR = 6500;
    this.lang = bodyLang();
    this.timer = null;
    this.start = null;
    this.paused = false;
    this.raf = null;

    this.go = function (n) {
      this.index = (n + this.slides.length) % this.slides.length;
      for (var i = 0; i < this.slides.length; i++) {
        var on = i === this.index;
        this.slides[i].classList.toggle('is-active', on);
        var link = this.slides[i].querySelector('.hs-link');
        if (link) link.setAttribute('tabindex', on ? '0' : '-1');
        if (this.dots[i]) this.dots[i].classList.toggle('is-on', on);
      }
      if (this.curEl) this.curEl.textContent = this.lang === 'fa' ? faDigits(this.index + 1) : String(this.index + 1);
      this.start = performance.now();
    };
    this.next = function () { this.go(this.index + 1); };
    this.prev = function () { this.go(this.index - 1); };

    this.tick = function (now) {
      if (self.paused) { self.raf = requestAnimationFrame(self.tick); return; }
      if (self.start === null) self.start = now;
      var el = now - self.start;
      if (self.bar) self.bar.style.width = Math.min(100, (el / self.DUR) * 100).toFixed(1) + '%';
      if (el >= self.DUR) { self.next(); }
      self.raf = requestAnimationFrame(self.tick);
    };

    this.pause = function () { self.paused = true; };
    this.resume = function () { self.paused = false; self.start = null; };

    this.attach = function () {
      if (this.prevBtn) this.prevBtn.addEventListener('click', function () { self.prev(); self.start = null; });
      if (this.nextBtn) this.nextBtn.addEventListener('click', function () { self.next(); self.start = null; });
      this.dots.forEach(function (d) {
        d.addEventListener('click', function () { self.go(parseInt(d.getAttribute('data-index'), 10) || 0); self.start = null; });
      });
      root.addEventListener('mouseenter', self.pause);
      root.addEventListener('mouseleave', self.resume);
      root.addEventListener('focusin', self.pause);
      root.addEventListener('focusout', self.resume);

      /* touch / pointer swipe */
      var x0 = null, y0 = null;
      root.addEventListener('pointerdown', function (e) {
        if (e.target.closest('.hs-arrow') || e.target.closest('.hs-dot')) return;
        x0 = e.clientX; y0 = e.clientY; self.pause();
      });
      root.addEventListener('pointerup', function (e) {
        if (x0 === null) return;
        var dx = e.clientX - x0, dy = e.clientY - y0;
        x0 = null;
        self.resume();
        if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy)) {
          var rtl = document.documentElement.dir === 'rtl' || (document.body && document.body.dir === 'rtl');
          if ((dx < 0 && !rtl) || (dx > 0 && rtl)) self.next(); else self.prev();
          self.start = null;
        }
      });
      root.addEventListener('pointercancel', function () { x0 = null; self.resume(); });

      /* keyboard */
      root.addEventListener('keydown', function (e) {
        var rtl = (document.documentElement.dir === 'rtl');
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
          var forward = (e.key === 'ArrowRight') !== rtl;
          if (forward) self.next(); else self.prev();
          self.start = null;
          e.preventDefault();
        }
      });

      document.addEventListener('visibilitychange', function () {
        if (document.hidden) self.pause(); else self.resume();
      });

      this.raf = requestAnimationFrame(this.tick);
      if (this.bar) this.bar.style.width = '0%';
    };
    this.destroy = function () {
      if (this.raf) cancelAnimationFrame(this.raf);
    };
    this.attach();
    this.go(this.index);
  };

  /* ---------- page init (idempotent) ---------- */
  function syncLangDir() {
    /* htmx swaps only <body> innerHTML, so lang/dir attrs on <html>/<body>
       go stale after a boosted navigation — derive them from the URL. */
    var m = window.location.pathname.match(/^\/(fa|en)(\/|$)/);
    var lang = m ? m[1] : 'fa';
    var dir = lang === 'fa' ? 'rtl' : 'ltr';
    document.documentElement.setAttribute('lang', lang);
    document.documentElement.setAttribute('dir', dir);
    document.body.setAttribute('lang', lang);
    document.body.setAttribute('dir', dir);
  }

  function initAll() {
    /* keep <html>/<body> lang+dir in sync with the current URL */
    syncLangDir();

    /* re-grab overlay refs after swaps */
    overlay = document.getElementById('search-overlay');
    searchInput = document.getElementById('search-input');
    if (overlay && overlay.hidden === false) { /* keep state */ }

    timeAgoAll();

    /* slider cleanup + init */
    if (window.__ppSlider) { try { window.__ppSlider.destroy(); } catch (e) {} window.__ppSlider = null; }
    var sliderEl = document.getElementById('hero-slider');
    if (sliderEl) window.__ppSlider = new Slider(sliderEl);
  }

  document.addEventListener('DOMContentLoaded', initAll);
  document.body.addEventListener('htmx:afterSettle', initAll);
  document.body.addEventListener('htmx:afterSwap', function () {
    /* close search overlay after navigating to a result */
    if (overlay && !overlay.hidden) closeSearch();
  });
})();

/* ---------- گالری: لایت‌باکس (dialog) ---------- */
(function () {
  function openLightbox(btn) {
    var lb = document.getElementById('g-lightbox');
    if (!lb) return;
    document.getElementById('g-lightbox-img').src = btn.dataset.src || '';
    document.getElementById('g-lightbox-title').textContent = btn.dataset.title || '';
    document.getElementById('g-lightbox-caption').textContent = btn.dataset.caption || '';
    if (typeof lb.showModal === 'function') lb.showModal();
    else lb.setAttribute('open', '');
  }

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-lightbox]');
    if (btn) { e.preventDefault(); openLightbox(btn); return; }
    var closeBtn = e.target.closest('[data-lightbox-close]');
    if (closeBtn) {
      var lb = closeBtn.closest('dialog');
      if (lb) { if (typeof lb.close === 'function') lb.close(); else lb.removeAttribute('open'); }
      return;
    }
    /* click on backdrop area closes */
    var dlg = e.target.closest('dialog.g-lightbox');
    if (dlg && e.target === dlg) { if (typeof dlg.close === 'function') dlg.close(); else dlg.removeAttribute('open'); }
  });

  /* ---------- back-to-top button (appears after scrolling down) ---------- */
  var TO_TOP_THRESHOLD = 380;

  function ensureToTop() {
    var b = document.getElementById('pp-to-top');
    if (b) return b;
    b = document.createElement('button');
    b.id = 'pp-to-top';
    b.type = 'button';
    b.className = 'pp-to-top';
    var fa = ((document.body && (document.body.getAttribute('lang') || document.body.dataset.lang)) || 'fa') === 'fa';
    b.setAttribute('aria-label', fa ? 'بازگشت به بالای صفحه' : 'Back to top');
    b.setAttribute('title', fa ? 'بازگشت به بالا' : 'Back to top');
    b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
      + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
      + '<path d="M12 19V6"/><path d="m5 12 7-7 7 7"/></svg>';
    document.body.appendChild(b);
    return b;
  }

  function syncToTop() {
    var b = document.getElementById('pp-to-top');
    if (b) b.classList.toggle('is-on', window.scrollY > TO_TOP_THRESHOLD);
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('#pp-to-top');
    if (!b) return;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
  });

  window.addEventListener('scroll', syncToTop, { passive: true });

  function initToTop() { ensureToTop(); syncToTop(); }
  initToTop();
  /* re-create after htmx boosted navigation (body innerHTML swap wipes it) */
  document.body.addEventListener('htmx:afterSettle', initToTop);
})();
