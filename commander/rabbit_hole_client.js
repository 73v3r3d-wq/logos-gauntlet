/* LOGOS Rabbit Hole v2 — Shared Cross-Page Hidden Client (O Zone, zero-CDN, zero cookies) */
(() => {
  'use strict';
  if (window.__LOGOS_RH_CLIENT_V2) return;
  window.__LOGOS_RH_CLIENT_V2 = true;

  const MASTER_KEY = 'logos_ozone_master_ledger_v2';
  const PAGES = ['logos_os', 'aether_social', 'concierge', 'aether_glyph', 'century_lab'];
  const GLYPHS = ['◈', '◇', '△', '▽', '◎', '⬡', '⬢', '⟡', '⟐', '✦', '✧', '⏣'];
  const RELIC_NAMES = [
    'Obsidian Keycap', 'Amber Tape Reel', 'Quartz Oscillator', 'Zero-Trust Sigil',
    'Phantom Vinyl Disc', 'O Zone Compass', 'Sovereign Prism', 'Cipher Tuning Fork',
    'Merkle Monolith', 'Century Sundial', 'Boom Bap Metronome', 'Runic Checksum'
  ];

  function detectPage() {
    const p = String(location.pathname || '').toLowerCase();
    for (const slug of PAGES) {
      if (p.includes('/' + slug)) return slug;
    }
    return 'logos_os';
  }

  function hash(str) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function loadLedger() {
    try {
      const raw = localStorage.getItem(MASTER_KEY);
      if (raw) {
        const d = JSON.parse(raw);
        if (d && typeof d === 'object') {
          return {
            relics: Array.isArray(d.relics) ? d.relics : [],
            pages: Array.isArray(d.pages) ? d.pages : [],
            rewards: Array.isArray(d.rewards) ? d.rewards : [],
            solved: Array.isArray(d.solved) ? d.solved : [],
            opens: typeof d.opens === 'number' ? d.opens : 0
          };
        }
      }
    } catch (_) {}
    return { relics: [], pages: [], rewards: [], solved: [], opens: 0 };
  }

  function saveLedger(ledger) {
    try { localStorage.setItem(MASTER_KEY, JSON.stringify(ledger)); } catch (_) {}
  }

  function chime() {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      const ctx = new AC();
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
      const now = ctx.currentTime;
      [392.0, 523.25, 659.25].forEach((hz, i) => {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(hz, now + i * 0.06);
        g.gain.setValueAtTime(0.06, now + i * 0.06);
        g.gain.exponentialRampToValueAtTime(0.001, now + i * 0.06 + 0.28);
        osc.connect(g);
        g.connect(ctx.destination);
        osc.start(now + i * 0.06);
        osc.stop(now + i * 0.06 + 0.3);
      });
    } catch (_) {}
  }

  function showToast(msg) {
    let el = document.getElementById('rh-v2-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'rh-v2-toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      el.style.cssText = [
        'position:fixed', 'bottom:18px', 'right:18px', 'max-width:340px',
        'padding:10px 14px', 'border-radius:12px',
        'background:rgba(10,15,24,0.94)', 'color:#eef3fb',
        'border:1px solid rgba(110,231,200,0.45)',
        'font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace',
        'box-shadow:0 12px 28px rgba(0,0,0,0.5)', 'z-index:99999',
        'opacity:0', 'transition:opacity 0.2s ease', 'pointer-events:none'
      ].join(';');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.style.opacity = '1';
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => { el.style.opacity = '0'; }, 3600);
  }

  function recordRelic(slug, rid, name) {
    const ledger = loadLedger();
    const isNewRelic = !ledger.relics.includes(rid);
    if (isNewRelic) ledger.relics.push(rid);
    if (!ledger.pages.includes(slug)) ledger.pages.push(slug);
    let unlockedNow = false;
    if (ledger.pages.length >= 3 && !ledger.rewards.includes('deep_oracle_constellation')) {
      ledger.rewards.push('deep_oracle_constellation');
      unlockedNow = true;
    }
    saveLedger(ledger);
    chime();
    if (unlockedNow) {
      showToast(`Constellation Lock OPEN! 3+ pages (${ledger.pages.length}/5) — Deep Oracle unlocked.`);
    } else if (isNewRelic) {
      showToast(`O Zone Relic: ${name} (${slug}) · Constellation ${ledger.pages.length}/3 pages.`);
    } else {
      showToast(`Relic already logged: ${name} · Constellation ${ledger.pages.length}/3 pages.`);
    }
  }

  function placeRotatingSigil(slug) {
    const ledger = loadLedger();
    ledger.opens += 1;
    saveLedger(ledger);
    const h = hash(`rh-v2|${slug}|${ledger.opens}|${new Date().getHours()}`);
    const sym = GLYPHS[h % GLYPHS.length];
    const name = RELIC_NAMES[(h >>> 4) % RELIC_NAMES.length];
    const rid = `relic-${slug}-${(h & 0xffff).toString(16)}`;
    const spot = h % 4;
    const posCss = [
      'bottom:16px;left:16px;',
      'bottom:64px;right:16px;',
      'top:14px;right:14px;',
      'top:54px;left:14px;'
    ][spot];

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'rh-v2-sigil';
    btn.textContent = sym;
    btn.title = 'Hidden O Zone sigil';
    btn.setAttribute('aria-label', 'Hidden O Zone relic sigil');
    btn.style.cssText = [
      'position:fixed', posCss, 'width:26px', 'height:26px', 'padding:0',
      'border-radius:999px', 'border:1px dashed rgba(110,231,200,0.34)',
      'background:rgba(13,18,28,0.68)', 'color:#6ee7c8', 'font-size:13px',
      'line-height:1', 'cursor:pointer', 'opacity:0.42', 'z-index:9990',
      'display:grid', 'place-items:center', 'transition:opacity 0.16s,transform 0.16s'
    ].join(';');
    btn.addEventListener('mouseenter', () => { btn.style.opacity = '1'; btn.style.transform = 'scale(1.16)'; });
    btn.addEventListener('mouseleave', () => { btn.style.opacity = ledger.relics.includes(rid) ? '0.88' : '0.42'; btn.style.transform = 'scale(1)'; });
    btn.addEventListener('click', () => {
      btn.style.borderStyle = 'solid';
      btn.style.borderColor = '#4ade80';
      btn.style.color = '#4ade80';
      btn.style.opacity = '0.92';
      recordRelic(slug, rid, name);
    });
    document.body.appendChild(btn);

    const cluePayload = btoa(`page=${slug} | api=/api/rabbithole/clue | beacon=/.well-known/ozone-rabbit-hole | sigil=${rid}`);
    try {
      console.info(`%c[O Zone Rabbit Hole] ${sym} clue=${cluePayload}`, 'color:#6ee7c8;font-family:monospace;');
    } catch (_) {}
  }

  function wireKonami(slug) {
    const seq = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
    let pos = 0;
    window.addEventListener('keydown', (e) => {
      const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
      if (k === seq[pos]) {
        pos++;
        if (pos === seq.length) {
          pos = 0;
          const ledger = loadLedger();
          if (!ledger.rewards.includes('konami_master')) ledger.rewards.push('konami_master');
          saveLedger(ledger);
          chime();
          showToast(`Konami sequence verified on ${slug}! Try /api/rabbithole/clue.`);
        }
      } else {
        pos = (k === seq[0]) ? 1 : 0;
      }
    });
  }

  function checkHashTrigger(slug) {
    const h = String(location.hash || '');
    if (h.startsWith('#rabbit=')) {
      const val = decodeURIComponent(h.slice(8)).trim();
      if (val) showToast(`O Zone hash signal received on ${slug}: ${val.slice(0, 36)}`);
    }
  }

  function boot() {
    if (!document.body) return;
    const slug = detectPage();
    placeRotatingSigil(slug);
    wireKonami(slug);
    checkHashTrigger(slug);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
