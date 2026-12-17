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
    page.screenshot({ path: ".screenshots/" + name + ".png", fullPage: true });

  await shot("home");
  for (const [i, mode] of ["rules", "rag", "rag", "rag"].entries()) {
    await page.locator(".suggestion").nth(i).click();

    await page.locator("[data-mode]").nth(i).waitFor();
    assert.equal(
      await page.locator("[data-mode]").nth(i).getAttribute("data-mode"),
      mode,
    );
  }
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
  await shot("ask");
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
  assert.deepEqual(errors, []);
  console.log(
    "390px | allowed, not_allowed, check_exemptions and language toggle passed",
  );
} finally {
  await browser.close();
  await server?.close();
}
