const { chromium } = require('playwright');
const fs = require('fs');
const vo = JSON.parse(fs.readFileSync('vo.json'));
const BASE = 'http://localhost:3100';
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

const CARD_CSS = `<style>*{margin:0;box-sizing:border-box}body{zoom:.75;background:#0b0b0c;color:#fafafa;font-family:"Helvetica Neue",Arial,sans-serif;height:133.4vh;display:flex;flex-direction:column;justify-content:center;padding:0 140px}
h1{font-family:"Arial Black",Impact,sans-serif;font-size:150px;line-height:.95;letter-spacing:-4px;text-transform:uppercase}
.y{color:#ffe14d}.sub{margin-top:36px;font-size:44px;color:#a1a1aa;max-width:1300px;line-height:1.3}.tag{display:inline-block;margin:28px 14px 0 0;padding:12px 26px;border:3px solid #ffe14d;border-radius:99px;color:#ffe14d;font-size:34px;font-weight:700}
@keyframes up{from{opacity:0;transform:translateY(40px)}to{opacity:1;transform:none}}h1,.sub,.tag{animation:up .7s ease both}.sub{animation-delay:.25s}</style>`;
const CARDS = {
  hook: `${CARD_CSS}<h1>I have<br><span class="y">nothing</span><br>to wear.</h1>`,
  logo: `${CARD_CSS}<h1>Drip<span class="y">check</span></h1><div class="sub">Your wardrobe, finally on your side.</div>`,
  end: `${CARD_CSS}<h1>Drip<span class="y">check</span></h1><div class="sub">Know what you're wearing. Design what's next.</div><div><span class="tag">Wardrobe</span><span class="tag">Feed</span><span class="tag">Drip Studio</span></div><div class="sub" style="font-size:32px">github.com/TinevimboMusingadi/fashion-assitance</div>`,
};

(async () => {
  const browser = await chromium.launch();
  { const w = await browser.newContext({ viewport: { width: 1440, height: 810 } }); const wp = await w.newPage(); for (const u of ['/wardrobe','/feed','/studio']) { await wp.goto(BASE + u, { waitUntil: 'networkidle' }); await wp.waitForSelector('img, textarea', { timeout: 30000 }).catch(()=>{}); } await w.close(); }
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, recordVideo: { dir: 'rec', size: { width: 1440, height: 810 } } });
  await ctx.addInitScript(() => {
    window.addEventListener('DOMContentLoaded', () => {
      const c = document.createElement('div');
      c.style.cssText = 'position:fixed;z-index:99999;width:26px;height:26px;border-radius:50%;background:rgba(255,225,77,.9);border:3px solid #000;pointer-events:none;transform:translate(-50%,-50%);left:-50px;top:-50px;transition:transform .12s';
      document.body.appendChild(c);
      addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
      addEventListener('mousedown', () => c.style.transform = 'translate(-50%,-50%) scale(.6)');
      addEventListener('mouseup', () => c.style.transform = 'translate(-50%,-50%) scale(1)');
    });
  });
  const page = await ctx.newPage();
  const t0 = Date.now(); const now = () => (Date.now() - t0) / 1000;
  const starts = {}; const cuts = [];
  async function nav(u, sel) { const a = now(); await page.goto(BASE + u, { waitUntil: 'networkidle' }); await page.waitForSelector(sel, { timeout: 30000 }); await sleep(500); const b = now(); if (b - a > 0.6) cuts.push([a + 0.2, b - 0.3]); }
  const say = (id) => { starts[id] = now(); return vo[id].dur; };
  let mx = 960, my = 540;
  async function moveTo(sel, opts = {}) {
    const el = typeof sel === 'string' ? page.locator(sel).first() : sel;
    await el.scrollIntoViewIfNeeded();
    const b = await el.boundingBox();
    const x = b.x + b.width * (opts.fx ?? .5), y = b.y + b.height * (opts.fy ?? .5);
    await page.mouse.move(x, y, { steps: 28 }); mx = x; my = y;
  }
  async function smoothScroll(px, secs) {
    const n = Math.round(secs * 20); for (let i = 0; i < n; i++) { await page.mouse.wheel(0, px / n); await sleep(50); }
  }
  // wait so that scene lasts at least `secs` since `since`
  const until = async (since, secs) => { const rest = secs - (now() - since); if (rest > 0) await sleep(rest * 1000); };

  // S1
  await page.setContent(CARDS.hook);
  let s = now(); let d = say('s1a'); await until(s, d + 0.5);
  await page.setContent(CARDS.logo);
  s = now(); d = say('s1b'); await until(s, d + 0.6);

  // S2 wardrobe
  await nav('/wardrobe', 'img');
  s = now(); d = say('s2');
  await page.mouse.move(900, 300, { steps: 20 });
  await sleep(1500); await smoothScroll(900, 5); await sleep(600); await smoothScroll(-900, 2.5);
  await until(s, d + 0.5);

  // S3 feed
  await nav('/feed', 'main img');
  s = now(); d = say('s3');
  await smoothScroll(1100, 3.2); await sleep(300); await smoothScroll(-1100, 1.6);
  await moveTo('button:has-text("top")'); await page.click('button:has-text("top")'); await sleep(900);
  await moveTo('button:has-text("all")'); await page.click('button:has-text("all")');
  await until(s, d + 0.4);

  // S4 tag + style
  await page.evaluate(() => window.scrollTo(0, 0)); await sleep(400);
  s = now(); d = say('s4a');
  await moveTo('main .columns-2 > button:first-child img', { fy: .4 }); await sleep(500);
  await page.click('main .columns-2 > button:first-child');
  await sleep(1200);
  await moveTo('button:has-text("#street")'); await page.click('button:has-text("#street")'); await sleep(500);
  await moveTo('button:has-text("#weekend")'); await page.click('button:has-text("#weekend")');
  await until(s, d + 0.3);
  s = now(); d = say('s4b');
  await moveTo('button:has-text("Style me in this")'); await sleep(400);
  await page.click('button:has-text("Style me in this")');
  await page.waitForFunction(() => [...document.querySelectorAll('img')].some(i => i.src.includes('generated')), null, { timeout: 90000 });
  await sleep(2500); await until(s, d + 0.4);
  await sleep(1500);

  // S5 studio
  await nav('/studio', 'textarea');
  s = now(); d = say('s5a');
  await moveTo('textarea'); await page.click('textarea'); await sleep(500);
  await page.keyboard.type('Oversized linen shirt in sage green with a mandarin collar, two patch pockets', { delay: 38 });
  await sleep(1200);
  await moveTo('button:has-text("Generate design")'); await page.click('button:has-text("Generate design")');
  await until(s, d + 0.3);
  s = now(); d = say('s5b');
  await page.waitForFunction(() => [...document.querySelectorAll('main img')].some(i => i.src.includes('generated')), null, { timeout: 90000 });
  await sleep(1800);
  await moveTo('button:has-text("Tech sketch")'); await page.click('button:has-text("Tech sketch")'); await sleep(600);
  await moveTo('button:has-text("Generate design")'); await page.click('button:has-text("Generate design")');
  await sleep(1500);
  await page.waitForFunction(() => document.querySelectorAll('main img[src*="studio-techpack"]').length > 0, null, { timeout: 90000 });
  await sleep(2500); await until(s, d + 0.4);

  // S6 + S7 cards
  await page.setContent(CARDS.end);
  s = now(); d = say('s6'); await until(s, d + 0.4);
  s = now(); d = say('s7'); await until(s, d + 1.2);

  starts.__total = now(); starts.__cuts = cuts;
  fs.writeFileSync('starts.json', JSON.stringify(starts, null, 1));
  const vid = page.video(); await ctx.close(); console.log('video', await vid.path(), JSON.stringify(starts));
  await browser.close();
})().catch(e => { console.error('FAIL', e); process.exit(1); });
