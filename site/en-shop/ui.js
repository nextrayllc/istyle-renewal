/* I-style Renewal — interactions
   hero split-wipe slider / header states / drawer / reveals / parallax / contact form */
(() => {
  'use strict';
  const d = document;
  const root = d.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Header: scrolled / hide-on-scroll-down ---------- */
  const header = d.querySelector('[data-header]');
  const pagetop = d.querySelector('[data-pagetop]');
  let lastY = scrollY;
  let ticking = false;
  const onScroll = () => {
    const y = Math.max(scrollY, 0);
    if (header) {
      header.classList.toggle('is-scrolled', y > 60);
      const goingDown = y > lastY + 4;
      const goingUp = y < lastY - 4;
      if (root.classList.contains('menu-open')) header.classList.remove('is-hidden');
      else if (goingDown && y > innerHeight * 0.6) header.classList.add('is-hidden');
      else if (goingUp || y < 120) header.classList.remove('is-hidden');
    }
    if (pagetop) pagetop.classList.toggle('is-show', y > innerHeight * 0.9);
    lastY = y;
    ticking = false;
  };
  addEventListener('scroll', () => {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  onScroll();

  /* ---------- Drawer menu ---------- */
  const menuBtn = d.querySelector('[data-menu-btn]');
  const drawer = d.getElementById('drawer');
  if (menuBtn && drawer) {
    const outside = () => d.querySelectorAll('main, footer, .sns-rail, .pagetop, .skip');
    drawer.inert = true;
    const setMenu = (open) => {
      menuBtn.setAttribute('aria-expanded', String(open));
      menuBtn.querySelector('.menu-btn__label').textContent = open ? 'Close' : 'Menu';
      drawer.classList.toggle('is-open', open);
      drawer.inert = !open;
      root.classList.toggle('menu-open', open);
      outside().forEach((el) => { el.inert = open; });
      if (open) setTimeout(() => drawer.querySelector('a')?.focus({ preventScroll: true }), 350);
    };
    menuBtn.addEventListener('click', () => setMenu(menuBtn.getAttribute('aria-expanded') !== 'true'));
    addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && drawer.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); }
    });
    drawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => setMenu(false)));
    matchMedia('(min-width: 1240px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });
  }

  /* ---------- Reveal on scroll ---------- */
  // Masked (clip-path) elements report no intersection while fully clipped,
  // so they are observed through their parent box instead.
  const revealTargets = d.querySelectorAll('[data-reveal], .lines, [data-mask], .worries');
  const proxyOf = (el) => (el.hasAttribute('data-mask') ? el.parentElement : el);
  if ('IntersectionObserver' in window && !reduce) {
    const map = new Map();
    revealTargets.forEach((el) => {
      const key = proxyOf(el);
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(el);
    });
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        (map.get(entry.target) || []).forEach((el) => el.classList.add('is-inview'));
        io.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.01 });
    map.forEach((_, key) => io.observe(key));
  } else {
    revealTargets.forEach((el) => el.classList.add('is-inview'));
  }
  // stagger indexes for headline lines
  d.querySelectorAll('.lines').forEach((el) => {
    el.querySelectorAll('.line > span').forEach((s, i) => s.style.setProperty('--i', i));
  });

  /* ---------- Parallax on full-bleed photos ---------- */
  const px = [...d.querySelectorAll('[data-parallax]')];
  if (px.length && !reduce) {
    let raf = 0;
    const update = () => {
      raf = 0;
      const vh = innerHeight;
      px.forEach((el) => {
        const r = el.parentElement.getBoundingClientRect();
        if (r.bottom < -50 || r.top > vh + 50) return;
        const p = (r.top + r.height / 2 - vh / 2) / (vh + r.height); // -0.5 .. 0.5
        el.style.transform = `translate3d(0, ${(p * -14).toFixed(2)}%, 0)`;
      });
    };
    addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    addEventListener('resize', update);
    update();
  }

  /* ---------- Hero: split-wipe slider ---------- */
  const hero = d.querySelector('[data-hero]');
  if (hero) {
    const slides = [...hero.querySelectorAll('.hero__slide')];
    const segs = [...hero.querySelectorAll('.tape__seg')];
    const pauseBtn = hero.querySelector('[data-hero-pause]');
    const noEl = hero.querySelector('[data-hero-no]');
    const nameEl = hero.querySelector('[data-hero-name]');
    const live = hero.querySelector('[data-hero-live]');
    const DURATION = 6800;
    let idx = 0;
    let elapsed = 0;
    let last = performance.now();
    let userPaused = reduce;
    let inView = true;
    let leaveTimer = 0;

    const paint = (i) => {
      const s = slides[i];
      hero.style.setProperty('--a', s.dataset.a);
      hero.style.setProperty('--b', s.dataset.b);
      if (noEl) noEl.textContent = String(i + 1).padStart(2, '0');
      if (nameEl) nameEl.textContent = s.dataset.name;
      segs.forEach((seg, k) => {
        seg.classList.toggle('is-done', k < i);
        seg.style.setProperty('--p', k < i ? 1 : 0);
        if (k === i) seg.setAttribute('aria-current', 'true'); else seg.removeAttribute('aria-current');
      });
      slides.forEach((sl, k) => sl.setAttribute('aria-hidden', String(k !== i)));
    };

    const go = (n, announce = false) => {
      n = (n + slides.length) % slides.length;
      if (n === idx) return;
      const prev = slides[idx];
      slides.forEach((s) => s !== prev && s.classList.remove('is-leaving'));
      prev.classList.remove('is-active');
      prev.classList.add('is-leaving');
      idx = n;
      const cur = slides[idx];
      void cur.offsetWidth; // restart the wipe from the hidden state
      cur.classList.add('is-active');
      elapsed = 0;
      paint(idx);
      if (announce && live) live.textContent = `Slide ${idx + 1} of ${slides.length}: ${cur.dataset.name}`;
      clearTimeout(leaveTimer);
      leaveTimer = setTimeout(() => prev.classList.remove('is-leaving'), reduce ? 0 : 1700);
    };

    const tick = (t) => {
      const dt = t - last;
      last = t;
      if (!userPaused && inView && !d.hidden) {
        elapsed += dt;
        const p = Math.min(elapsed / DURATION, 1);
        segs[idx]?.style.setProperty('--p', p.toFixed(4));
        if (p >= 1) go(idx + 1);
      }
      requestAnimationFrame(tick);
    };

    segs.forEach((seg, i) => seg.addEventListener('click', () => go(i, true)));
    pauseBtn?.addEventListener('click', () => {
      userPaused = !userPaused;
      pauseBtn.setAttribute('aria-pressed', String(userPaused));
      pauseBtn.setAttribute('aria-label', userPaused ? 'Play slideshow' : 'Pause slideshow');
    });
    if (reduce && pauseBtn) {
      pauseBtn.setAttribute('aria-pressed', 'true');
      pauseBtn.setAttribute('aria-label', 'Play slideshow');
    }
    hero.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { go(idx + 1, true); e.preventDefault(); }
      if (e.key === 'ArrowLeft') { go(idx - 1, true); e.preventDefault(); }
    });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([e]) => { inView = e.isIntersecting; }).observe(hero);
    }

    paint(0);
    const firstImg = slides[0].querySelector('img');
    const start = () => requestAnimationFrame(() => {
      hero.classList.add('is-ready');
      last = performance.now();
      requestAnimationFrame(tick);
    });
    if (firstImg && !firstImg.complete) {
      firstImg.addEventListener('load', start, { once: true });
      firstImg.addEventListener('error', start, { once: true });
      setTimeout(() => { if (!hero.classList.contains('is-ready')) start(); }, 2500);
    } else start();
  }

  /* ---------- Contact form (front-end demo: validation → confirm → thanks) ---------- */
  const form = d.querySelector('[data-form]');
  if (form) {
    const panels = {
      input: d.querySelector('[data-panel="input"]'),
      confirm: d.querySelector('[data-panel="confirm"]'),
      thanks: d.querySelector('[data-panel="thanks"]'),
    };
    const steps = [...d.querySelectorAll('.form-steps li')];
    const setStep = (name) => {
      const order = ['input', 'confirm', 'thanks'];
      const k = order.indexOf(name);
      Object.entries(panels).forEach(([key, el]) => { if (el) el.hidden = key !== name; });
      steps.forEach((li, i) => { li.classList.toggle('is-current', i === k); li.classList.toggle('is-done', i < k); });
      const target = d.getElementById('form-top');
      if (target) target.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    };

    const F = (n) => form.elements.namedItem(n);
    const rules = {
      type: (f) => !!f.querySelector('input[name="type"]:checked') || 'Select the type of inquiry.',
      name: (f) => F('name').value.trim() !== '' || 'Enter your name.',
      email: (f) => {
        const v = F('email').value.trim();
        if (!v) return 'Enter your email address.';
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) || 'Enter a valid email address.';
      },
      tel: (f) => {
        const v = F('tel').value.trim();
        if (!v) return 'Enter your phone number.';
        return /^[0-9０-９\-－ ()+]{10,16}$/.test(v) || 'Enter a valid phone number (e.g. 025-284-1157).';
      },
      agree: (f) => F('agree').checked || 'Accept the privacy policy to continue.',
    };

    const check = (key) => {
      const row = form.querySelector(`[data-field="${key}"]`);
      const res = rules[key](form);
      const ok = res === true;
      if (row) {
        row.classList.toggle('is-invalid', !ok);
        const err = row.querySelector('.form__error');
        if (err) err.textContent = ok ? '' : res;
        row.querySelectorAll('input, textarea').forEach((el) => el.setAttribute('aria-invalid', String(!ok)));
      }
      return ok;
    };

    Object.keys(rules).forEach((key) => {
      const row = form.querySelector(`[data-field="${key}"]`);
      row?.addEventListener('change', () => { if (row.classList.contains('is-invalid')) check(key); });
      row?.addEventListener('focusout', (e) => {
        if (e.target.matches('input[type="text"], input[type="email"], input[type="tel"]') && e.target.value) check(key);
      });
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const results = Object.keys(rules).map((k) => [k, check(k)]);
      const firstBad = results.find(([, ok]) => !ok);
      if (firstBad) {
        const el = form.querySelector(`[data-field="${firstBad[0]}"] input, [data-field="${firstBad[0]}"] textarea`);
        el?.focus();
        return;
      }
      const typeLabel = form.querySelector('input[name="type"]:checked').dataset.label;
      const map = {
        type: typeLabel,
        name: F('name').value.trim(),
        email: F('email').value.trim(),
        tel: F('tel').value.trim(),
        message: F('message').value.trim() || '(Not provided)',
      };
      Object.entries(map).forEach(([k, v]) => {
        const dd = d.querySelector(`[data-confirm="${k}"]`);
        if (dd) dd.textContent = v;
      });
      setStep('confirm');
    });
    d.querySelector('[data-back]')?.addEventListener('click', () => setStep('input'));
    d.querySelector('[data-send]')?.addEventListener('click', () => setStep('thanks'));
  }
})();
