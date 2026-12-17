/* global process, console, document */
import { chromium } from "playwright-core";
import { preview } from "vite";
import assert from "node:assert/strict";
const server = await preview({ preview: { host: "127.0.0.1", port: 4173 } });
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "chrome",
});
try {
  const page = await browser.newPage({
    viewport: { width: 390, height: 844 },
    permissions: ["clipboard-read", "clipboard-write"],
  });
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto(server.resolvedUrls.local[0]);
  const click = (text) => page.getByText(text, { exact: true }).click();
  const visible = async (selector) => {
    const node = page.locator(selector).last();
    await node.waitFor();
    assert.ok(await node.isVisible());
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      390,
    );
  };
  await page.getByText("GRAP Stage II").waitFor();
  await page.evaluate(() => document.fonts.ready);
  const shot = (name) =>
    page.screenshot({ path: "dist/" + name + ".png", fullPage: true });
  
  for (const mode of ["rules", "rag", "declined"])
    await visible("[data-mode=" + mode + "] a");
  await visible("article[lang=hi] p");
  assert.match(
    await page.locator("article[lang=hi] p").first().innerText(),
    /[\u0900-\u097f]/,
  );
  console.log(
    "390px | Stage II | rules, rag, declined, Hindi and citations passed",
  );
  await shot("ask");await click("Check my vehicle");
  for (const verdict of ["allowed", "not_allowed", "check_exemptions"]) {
    await visible("[data-verdict=" + verdict + "] a");
  }
  await click("हिं");
  await visible("[data-verdict] h2");
  await shot("vehicle");
  assert.deepEqual(errors, []);
  console.log(
    "390px | allowed, not_allowed, check_exemptions and language toggle passed",
  );
} finally {
  await browser.close();
  await server.close();
}


