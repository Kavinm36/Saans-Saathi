/* global console, process, document */
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { fileURLToPath, URL } from "node:url";
import { chromium } from "playwright-core";

const site =
  process.env.AMPLIFY_URL ?? "https://main.d2oi249xkrdm8y.amplifyapp.com";
const screenshots = new URL("../docs/screenshots/", import.meta.url);
await mkdir(screenshots, { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "chrome",
  headless: true,
});
try {
  for (const width of [390, 1280]) {
    const page = await browser.newPage({ viewport: { width, height: 844 } });
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on("console", (entry) => {
      if (entry.type() === "error")
        errors.push(entry.text().replace(/\?\S+/g, ""));
    });
    page.on("pageerror", (error) => errors.push(error.message));
    const response = (path, method = "POST") =>
      page.waitForResponse(
        (r) =>
          new URL(r.url()).pathname === path && r.request().method() === method,
      );
    const shot = (name) =>
      page.screenshot({
        path: fileURLToPath(new URL(name + ".png", screenshots)),
        animations: "disabled",
      });
    const statusCall = response("/status", "GET");
    await page.goto(site);
    const status = await statusCall;
    assert.equal(status.status(), 200);
    const { stage, aqi } = await status.json();
    assert.ok(aqi && Number.isFinite(aqi.value));
    await page
      .getByRole("heading", {
        name: "GRAP Stage " + ["", "I", "II", "III", "IV"][stage],
      })
      .waitFor();
    await page
      .locator(".reading")
      .getByText(String(aqi.value), { exact: true })
      .waitFor();
    // older than 2 h: the label gives the feed's own time, never a fresh-looking one
    const when = await page.locator(".when").innerText();
    const age = (Date.now() - Date.parse(aqi.updated_at)) / 60000;
    assert.match(
      when,
      age >= 121 ? /^Data from CPCB as of .+IST$/ : /^(Updated|Data from CPCB)/,
    );
    console.log(`${width}x844 | AQI updated_at ${aqi.updated_at} | "${when}"`);
    assert.equal(await page.getByText("Demo data", { exact: true }).count(), 0);
    await page.evaluate(() => document.fonts.ready);
    if (width === 390) await shot("home");
    else await shot("desktop");
    console.log(
      `${width}x844 | GET /status 200 | Stage ${stage}, AQI ${aqi.value} (${aqi.category}) | live data`,
    );

    const questions = [
      ["en", "Which classes go hybrid under Stage III?"],
      ["hi", "ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?"],
    ];
    for (const [lang, question] of questions) {
      const input = page.getByRole("textbox");
      await input.fill(question);
      const askCall = response("/ask");
      await input.press("Enter");
      const ask = await askCall;
      assert.equal(ask.status(), 200);
      const answer = await ask.json();
      assert.equal(answer.lang, lang);
      assert.notEqual(answer.mode, "declined");
      if (lang === "hi") assert.match(answer.answer, /[\u0900-\u097f]/);
      const citation = answer.citations[0];
      assert.ok(
        citation?.order_no && citation.date && citation.page && citation.url,
      );
      const reply = page.locator("[data-mode][lang=" + lang + "]").last();
      await reply.locator("a.source").first().waitFor();
      assert.match(
        await reply.locator("a.source").first().getAttribute("href"),
        /#page=\d+$/,
      );
      // an excerpt is the whole quoted span of the answer, never cut at a quote mark inside the clause
      const flat = (text) => text.replace(/\s+/g, " ").trim();
      const whole = flat(answer.answer).replace(/(["“]) /g, "$1");
      const excerpts = await reply.locator("blockquote").allInnerTexts();
      assert.ok(excerpts.length > 0);
      for (const text of excerpts) {
        const inner = flat(text).slice(1, -1);
        assert.ok(
          whole.includes('"' + inner + '"') ||
            whole.includes("“" + inner + "”"),
          "cut excerpt: " + inner,
        );
      }
      const pdf = await page.request.get(citation.url);
      assert.equal(pdf.status(), 200);
      assert.equal((await pdf.body()).subarray(0, 5).toString(), "%PDF-");
      if (width === 390) await shot("ask-" + lang);
      console.log(
        `${width}x844 | POST /ask 200 | ${lang}, ${answer.mode}, citation PDF 200`,
      );
      if (lang === "en") {
        const feedbackCall = response("/feedback");
        await reply
          .getByRole("button", { name: "Helpful", exact: true })
          .click();
        const feedback = await feedbackCall;
        assert.ok(feedback.ok());
        assert.deepEqual(feedback.request().postDataJSON(), {
          question,
          answer_id: answer.answer_id,
          helpful: true,
        });
        await reply.getByText("Thanks for your feedback").waitFor();
        console.log(
          `${width}x844 | POST /feedback ${feedback.status()} | acknowledgement visible`,
        );
      }
    }

    await page.getByRole("button", { name: "Check my vehicle" }).click();
    const vehicleCall = response("/vehicle-check");
    await page
      .getByRole("button", { name: "Check vehicle", exact: true })
      .click();
    const vehicle = await vehicleCall;
    assert.equal(vehicle.status(), 200);
    const result = await vehicle.json();
    assert.equal(result.verdict, "allowed");
    assert.ok(result.citation?.url && result.outlook.length);
    await page.locator("[data-verdict=allowed] h2").waitFor();
    await page.locator("[data-verdict=allowed] h2").scrollIntoViewIfNeeded();
    const reason = await page.locator("[data-verdict] .reason").innerText();
    assert.match(
      reason,
      /^Allowed today \(Stage I+\)\. Not allowed if Stage I[IV]+ is invoked\.$/,
    );
    console.log(`${width}x844 | vehicle slip: "${reason}"`);
    if (width === 390) await shot("vehicle-allowed");
    const outlook = page.locator("[data-outlook]").last();
    await outlook.waitFor();
    await page
      .locator("[data-verdict]")
      .evaluate((el) => el.scrollIntoView({ block: "end" }));
    if (width === 390) await shot("vehicle-outlook");
    console.log(
      `${width}x844 | POST /vehicle-check 200 | allowed, ${result.outlook.length} outlook rows`,
    );
    // every advisory bullet has text, in both languages
    await page.getByRole("button", { name: "Edit" }).click();
    for (const [name, value] of Object.entries({
      vehicle_type: "bus",
      fuel: "diesel",
      bs_norm: "BS-IV",
      district: "Delhi",
    }))
      await page.locator("select[name=" + name + "]").selectOption(value);
    await page
      .getByRole("button", { name: "Check vehicle", exact: true })
      .click();
    const fold = page.locator("[data-verdict] details.more").last();
    await fold.locator("summary").click();
    for (const lang of ["EN", "हिं"]) {
      await page.getByRole("button", { name: lang, exact: true }).click();
      const bullets = await fold.locator("li").allInnerTexts();
      const count = (await fold.locator("summary").innerText()).match(/\d+/)[0];
      assert.ok(bullets.length && bullets.every((text) => text.trim()));
      assert.equal(bullets.length, Number(count));
      console.log(
        `${width}x844 | bus advisories ${lang}: ${bullets.join(" | ")}`,
      );
    }
    assert.deepEqual(errors, []);
    console.log(`${width}x844 | 0 console or page errors`);
    await page.close();
  }
} finally {
  await browser.close();
}
