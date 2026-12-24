// Retakes the product pictures of /welcome (English and French, 2x, WebP). Needs playwright
// and ImageMagick. Run it when the interface changes:
//   export PEPITE_HOME=/tmp/shots && pepite pack download --country FR
//   python tools/welcome_shots/seed.py && pepite serve --port 8201 &
//   node tools/welcome_shots/shoot.cjs http://127.0.0.1:8201
const { execFileSync } = require("child_process");
const os = require("os");
const path = require("path");
const { chromium } = require("playwright");

const base = process.argv[2] || "http://127.0.0.1:8201";
const out = path.join(__dirname, "../../src/pepite/web/static/img");
// name, page, viewport, part of the page kept [x, y, right, bottom], width of the file
const SHOTS = [
  ["search", () => "/companies?city=Marseille&industry=I&keyword=restaurant&keyword=restauration+traditionnelle&size=11-50", [1440, 760], [0, 0, 1440, 760], 2000],
  ["people", () => "/people?country=FR&country=NO", [1440, 640], [382, 177, 1218, 576], 1600],
  ["sequence", (id) => `/sequences/${id}`, [1130, 900], [86, 232, 1112, 700], 1600],
];

(async () => {
  const browser = await chromium.launch();
  for (const [lang, locale, sequence] of [["en", "en-US", "First clients"], ["fr", "fr-FR", "Premiers clients"]]) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, locale });
    await ctx.addInitScript(() => {
      localStorage.setItem("lc-theme", "dark");
      localStorage.setItem("lc-nav", "collapsed");
    });
    const page = await ctx.newPage();
    await page.goto(base + "/sequences");
    const href = await page.locator("a", { hasText: sequence }).first().getAttribute("href");
    for (const [name, url, [w, h], [x, y, right, bottom], width] of SHOTS) {
      await page.setViewportSize({ width: w, height: h });
      await page.goto(base + url(href.split("/").pop()));
      await page.waitForTimeout(1200);
      await page.addStyleTag({ content: ".help-fab{display:none!important}" });
      const png = path.join(os.tmpdir(), `pepite-${name}-${lang}.png`);
      await page.screenshot({ path: png, clip: { x, y, width: right - x, height: bottom - y } });
      execFileSync("convert", [png, "-resize", `${width}x`, "-quality", "82", "-define", "webp:method=6", path.join(out, `${name}-${lang}.webp`)]);
    }
    await ctx.close();
  }
  await browser.close();
})();
