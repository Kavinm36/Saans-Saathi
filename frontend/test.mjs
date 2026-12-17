/* global process, console, document, navigator */
import { chromium } from "playwright-core";
import { preview } from "vite";
import assert from "node:assert/strict";
const url = process.env.AMPLIFY_URL;
const server = url
  ? null
  : await preview({ preview: { host: "127.0.0.1", port: 4173 } });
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
  await page.goto(url || server.resolvedUrls.local[0]);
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
    page.screenshot({
      path: ".screenshots/" + name + ".png",
      fullPage: false,
      animations: "disabled",
    });

  const checkFooter = async () => {
    const footer = await page.locator("footer").boundingBox();
    const dock = await page.locator("#dock").boundingBox();
    assert.ok(
      footer.y + footer.height <= dock.y,
      "Disclaimer overlaps composer",
    );
  };
  await checkFooter();
  await shot("explainer");
  assert.equal(await page.locator("details[open] p").count(), 3);
  await click("What is GRAP?");
  await click("हिं");
  await click("GRAP क्या है?");
  await checkFooter();
  console.log(
    "390px | English and Hindi first-visit disclaimers clear the composer",
  );
  await shot("explainer-hi");
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.locator(".banner[aria-busy=true]").waitFor();
  await page.getByText("GRAP Stage II").waitFor();
  assert.equal(await page.locator("details").count(), 0);
  await page.context().setOffline(true);
  await page.getByText(/You’re offline/).waitFor();
  await page.context().setOffline(false);
  await page.getByText(/You’re offline/).waitFor({ state: "hidden" });
  console.log("Bilingual first visit, reload and offline recovery passed");
  await shot("home");
  const ratios = await page.locator(".aqi").evaluate((el) => {
    const l = (rgb) =>
      rgb
        .match(/\d+/g)
        .map((n) => n / 255)
        .map((n) => (n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4))
        .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
    const old = el.dataset.category;
    const values = [
      "Good",
      "Satisfactory",
      "Moderate",
      "Poor",
      "Very Poor",
      "Severe",
    ].map((category) => {
      el.dataset.category = category;
      const style = document.defaultView.getComputedStyle(el);
      const a = l(style.color),
        b = l(style.backgroundColor);
      return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    });
    el.dataset.category = old;
    return values;
  });
  assert.ok(ratios.every((n) => n >= 4.5));
  console.log(
    "AQI contrast ratios:",
    ratios.map((n) => n.toFixed(2)).join(", "),
  );

  for (const [i, mode] of ["rules", "rag", "rag", "rag"].entries()) {
    if (i) {
      assert.equal(await page.locator(".suggestion").count(), 0);
      await click("Suggestions");
    }
    assert.equal(await page.locator(".suggestion").count(), 4);
    await page.locator(".suggestion").nth(i).click();

    await page.locator("[data-mode]").nth(i).waitFor();
    assert.equal(
      await page.locator("[data-mode]").nth(i).getAttribute("data-mode"),
      mode,
    );
  }
  const ids = await page
    .locator("[data-mode]")
    .evaluateAll((nodes) => nodes.map((n) => n.dataset.answerId));
  assert.equal(new Set(ids).size, 4);
  for (const id of ids)
    assert.match(
      id,
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,
    );
  console.log("Stage skeleton and four distinct mock answer UUIDs passed");
  await page
    .getByRole("button", { name: "Helpful", exact: true })
    .first()
    .click();
  await page.getByText("Thanks for your feedback").waitFor();
  const link = page.locator("[data-mode] a").first();
  assert.equal(await link.getAttribute("target"), "_blank");
  const pdf = await page.request.get(await link.getAttribute("href"));
  assert.ok(pdf.ok() && (await pdf.body()).toString("ascii", 0, 4) === "%PDF");
  await page.getByRole("textbox").fill("Does GRAP apply in Bengaluru?");
  await page.getByRole("button", { name: "Send" }).click();
  await visible("[data-mode=declined]");
  console.log(
    "Four suggestions, feedback, sample PDF and typed decline passed",
  );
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

  assert.equal(await page.locator("[data-mode]").count(), 5);
  await page.waitForFunction(
    () =>
      document.querySelector("[data-mode=declined]").getBoundingClientRect()
        .bottom <= document.querySelector("#dock").getBoundingClientRect().top,
  );
  const bottom = async () =>
    page
      .locator("#dock form")
      .evaluate((el) => el.getBoundingClientRect().bottom);
  const y = await bottom();
  assert.ok(y >= 832 && y <= 844);
  await shot("ask");
  await page.locator("#root").evaluate((el) => (el.scrollTop = 0));
  assert.equal(await bottom(), y);
  console.log(
    "390x844 | 5 answers, newest visible, composer bottom at " +
      y +
      "px before and after scrolling",
  );

  await click("Check my vehicle");

  await shot("form");
  for (const verdict of ["allowed", "not_allowed", "check_exemptions"]) {
    if (verdict !== "allowed") await click("Edit");
    if (verdict === "not_allowed") {
      for (const [name, value] of Object.entries({
        vehicle_type: "goods",
        bs_norm: "BS-III",
        district: "Delhi",
      }))
        await page.locator("select[name=" + name + "]").selectOption(value);
    }
    if (verdict === "check_exemptions") await page.getByRole("switch").check();
    await click("Check vehicle");
    await visible("[data-verdict=" + verdict + "] a");

    await visible("[data-verdict] blockquote");
    await shot(verdict);
    await click("Share");
    await page.getByText("Copied", { exact: true }).waitFor();
    const summary = await page.evaluate(() => navigator.clipboard.readText());
    assert.ok(
      summary.includes("Demo") &&
        summary.includes(verdict.replaceAll("_", " ").toUpperCase()) &&
        summary.includes("DEMO-02"),
    );
  }
  console.log(
    "Vehicle form, clause and clipboard summary passed for all verdicts",
  );
  await click("हिं");
  await page.getByText("छूट जाँचें", { exact: true }).waitFor();
  await visible("[data-verdict] h2");
  await shot("vehicle");

  await page.setViewportSize({ width: 1280, height: 844 });
  await click("EN");
  await click("Ask");
  await page.reload();
  await page.getByText("GRAP Stage II").waitFor();
  await page.evaluate(() => document.fonts.ready);
  const stage = await page.locator(".banner").boundingBox();
  const tabs = await page.locator("nav").boundingBox();
  const input = await page.locator("#dock form").boundingBox();
  assert.ok(stage.x + stage.width < tabs.x && Math.abs(tabs.x - input.x) < 2);
  await shot("desktop");
  console.log("1280px | separate stage panel and aligned composer passed");
  assert.deepEqual(errors, []);
  console.log(
    "390px | allowed, not_allowed, check_exemptions and language toggle passed",
  );
} finally {
  await browser.close();
  await server?.close();
}
