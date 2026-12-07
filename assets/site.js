{
  // Sticky bar slides in once the top header (or cover) is out of view
  const sticky = document.getElementById('sticky');
  const watch = document.querySelector('.cover') || document.querySelector('.hdr');
  if (sticky && watch) {
    const io = new IntersectionObserver(([e]) => {
      sticky.classList.toggle('on', !e.isIntersecting);
      sticky.toggleAttribute('inert', e.isIntersecting);
    }, { rootMargin: '-100px 0px 0px 0px' });
    io.observe(watch);
  }

  // Phone menu
  const drawer = document.getElementById('drawer'), shade = document.getElementById('shade');
  const setDrawer = on => { drawer.classList.toggle('on', on); shade.classList.toggle('on', on); };
  document.querySelectorAll('[data-open]').forEach(b => b.addEventListener('click', () => setDrawer(true)));
  document.querySelectorAll('[data-close]').forEach(b => b.addEventListener('click', () => setDrawer(false)));
  shade && shade.addEventListener('click', () => setDrawer(false));
  addEventListener('keydown', e => { if (e.key === 'Escape') setDrawer(false); });

  // "3 days ago" style dates, computed in the reader's browser so they never go stale
  const rtf = new Intl.RelativeTimeFormat('en', { numeric: 'always' });
  const units = [['year', 31536e6], ['month', 2592e6], ['week', 6048e5], ['day', 864e5], ['hour', 36e5], ['minute', 6e4]];
  document.querySelectorAll('time[data-rel]').forEach(t => {
    const diff = new Date(t.dateTime) - Date.now();
    for (const [u, ms] of units) {
      if (Math.abs(diff) >= ms || u === 'minute') { t.textContent = rtf.format(Math.round(diff / ms), u); break; }
    }
  });

  // Home counters count up when they scroll into view
  const nums = document.querySelectorAll('.nums b[data-to]');
  if (nums.length && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const co = new IntersectionObserver(entries => entries.forEach(en => {
      if (!en.isIntersecting) return;
      const el = en.target, to = +el.dataset.to, suf = el.dataset.suffix || '';
      co.unobserve(el);
      const t0 = performance.now();
      const step = t => { const k = Math.min(1, (t - t0) / 1400); el.textContent = Math.round(to * (1 - (1 - k) ** 3)) + suf; if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    }), { threshold: .6 });
    nums.forEach(n => co.observe(n));
  }

  // Table of contents starts closed on phones
  const toc = document.querySelector('.toc');
  if (toc && matchMedia('(max-width: 1024px)').matches) toc.open = false;

  // Elementor tabs on the older Elementor-built pages
  document.querySelectorAll('.e-n-tabs').forEach(tabs => {
    const btns = tabs.querySelectorAll('.e-n-tab-title');
    btns.forEach(b => b.addEventListener('click', () => {
      btns.forEach(x => { const on = x === b; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1;
        const panel = document.getElementById(x.getAttribute('aria-controls')); if (panel) { panel.classList.toggle('e-active', on); panel.style.display = on ? 'flex' : 'none'; } });
    }));
  });

  // Elementor video with a cover picture: click the picture to play
  document.querySelectorAll('.elementor-custom-embed-image-overlay').forEach(ov => {
    const play = () => { const v = ov.parentElement.querySelector('video'); ov.remove(); if (v) v.play().catch(() => {}); };
    ov.addEventListener('click', play);
    ov.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); play(); } });
  });
}
