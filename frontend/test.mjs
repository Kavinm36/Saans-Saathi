/* global process, console, document, navigator, window, getComputedStyle */
import { chromium } from "playwright-core";
import { preview } from "vite";
import assert from "node:assert/strict";
// Backend /vehicle-check output at Stage III for a diesel BS-IV goods vehicle in Delhi, truck size not given.
const FIXTURE = {
  verdict: "check_exemptions",
  stage: 3,
  rule_id: "S3-VEH-03",
  citation: {
    order_no: "Direction No. 104 (F. No. A-110018/01/2021-CAQM)",
    date: "2026-09-29",
    title: "Revised Schedule of GRAP for NCR",
    page: 24,
    url: "/sample.pdf",
  },
  explanation:
    "Check before driving: a Stage 3 restriction may apply. Rule text: “GNCTD to impose strict restrictions on plying of Delhi - registered diesel operated BS-IV and below standard Medium Goods Vehicles (MGVs), in Delhi.” Applies to Delhi-registered Medium Goods Vehicles (MGVs). Applies to MGVs registered outside Delhi that enter Delhi. Applies to LGVs registered outside Delhi that enter Delhi.",
  explanation_hi:
    "चलाने से पहले जाँचें: चरण 3 की एक पाबंदी लागू हो सकती है। नियम का मूल पाठ (अंग्रेज़ी): “GNCTD to impose strict restrictions on plying of Delhi - registered diesel operated BS-IV and below standard Medium Goods Vehicles (MGVs), in Delhi.” दिल्ली में पंजीकृत मध्यम मालवाहक वाहनों (MGV) पर लागू। दिल्ली के बाहर पंजीकृत MGV के दिल्ली में प्रवेश पर लागू। दिल्ली के बाहर पंजीकृत LGV के दिल्ली में प्रवेश पर लागू।",
  advisories: [
    {
      text_en:
        "Keep a valid PUC certificate; visibly polluting vehicles can be impounded.",
      text_hi: "वैध PUC प्रमाणपत्र रखें; साफ़ धुआँ छोड़ते वाहन ज़ब्त हो सकते हैं।",
      rule_id: "S1-VEH-01",
      page: 14,
    },
    {
      text_en:
        "Trucks not destined for Delhi must go via the Eastern/Western Peripheral Expressways.",
      text_hi: "जिन ट्रकों की मंज़िल दिल्ली नहीं है, उन्हें पेरिफेरल एक्सप्रेसवे से जाना होगा।",
      rule_id: "S1-VEH-02",
      page: 14,
    },
    {
      text_en:
        "Overaged diesel/petrol vehicles are banned under NGT/Supreme Court orders.",
      text_hi:
        "NGT/सुप्रीम कोर्ट के आदेशों के तहत पुराने (अवधि पार) डीज़ल/पेट्रोल वाहन प्रतिबंधित हैं।",
      rule_id: "S1-VEH-03",
      page: 15,
    },
    {
      text_en:
        "Construction material and debris must be carried only in covered vehicles.",
      text_hi: "निर्माण सामग्री और मलबा केवल ढके हुए वाहनों में ले जाएँ।",
      rule_id: "S1-VEH-06",
      page: 13,
    },
    {
      text_en:
        "Carrying construction material or debris on unpaved roads is restricted.",
      text_hi: "कच्ची सड़कों पर निर्माण सामग्री या मलबा ढोना प्रतिबंधित है।",
      rule_id: "S3-VEH-06",
      page: 23,
    },
  ],
  missing_fields: ["goods_class", "registered_in"],
  outlook: [
    {
      stage: 4,
      verdict: "check_exemptions",
      rule_id: "S4-VEH-01A",
      citation: {
        order_no: "Direction No. 104 (F. No. A-110018/01/2021-CAQM)",
        date: "2026-09-29",
        title: "Revised Schedule of GRAP for NCR",
        page: 27,
        url: "/sample.pdf",
      },
    },
  ],
};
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
  // a specific decline shows its reason and no citation line; the last one below cites an order
  const reason = async (question, text) => {
    await page.getByRole("textbox").fill(question);
    await page.getByRole("button", { name: "Send" }).click();
    const card = page.locator("[data-mode=declined]").filter({ hasText: text });
    await card.waitFor();
    assert.equal(await card.locator("a").count(), 0, "citation on a decline");
    assert.doesNotMatch(await card.innerText(), /read the order|आदेश पढ़ें/i);
  };
  await reason("Does GRAP apply in Bengaluru?", "it doesn’t cover Bengaluru.");
  await reason("क्या बेंगलुरु में GRAP लागू है?", "बेंगलुरु में लागू नहीं है।");
  console.log("Declines without a citation show their reason, en and hi");
  await page.getByRole("textbox").fill("Does GRAP apply in Mumbai?");
  await page.getByRole("button", { name: "Send" }).click();
  await page.locator("[data-mode]").nth(6).waitFor();
  await visible("[data-mode=declined]");
  console.log(
    "Four suggestions, feedback, sample PDF and typed decline passed",
  );
  assert.equal(
    await page.locator("[data-mode=declined]").last().locator("a").count(),
    1,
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

  assert.equal(await page.locator("[data-mode]").count(), 7);
  await page.waitForFunction(
    () =>
      [...document.querySelectorAll("[data-mode=declined]")]
        .at(-1)
        .getBoundingClientRect().bottom <=
      document.querySelector("#dock").getBoundingClientRect().top,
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
    "390x844 | 7 answers, newest visible, composer bottom at " +
      y +
      "px before and after scrolling",
  );

  await click("Check my vehicle");
  assert.equal(
    await page.getByRole("switch").count(),
    0,
    "no essential-goods toggle",
  );
  await shot("form");
  const choose = async (fields) => {
    for (const [name, value] of Object.entries(fields))
      await page.locator("select[name=" + name + "]").selectOption(value);
  };
  // allowed / check chips have no link; not_allowed chips carry their page
  const chips = () =>
    page
      .locator("[data-outlook]")
      .evaluateAll((nodes) =>
        nodes.map(
          (n) =>
            n.dataset.outlook + (n.dataset.page ? "@" + n.dataset.page : ""),
        ),
      );
  const card = () => page.locator("[data-verdict]").innerText();
  // the clause, exemption and rule details are folded: open them before checking what is (not) there
  const openRule = async () => {
    await page.locator("[data-verdict]").waitFor();
    const fold = page.getByText("Read the rule", { exact: true });
    if (await fold.count()) await fold.click();
  };
  const run = async (fields, verdict, outlook, text, rule, name) => {
    await choose(fields);
    await click("Check vehicle");
    await visible("[data-verdict=" + verdict + "] a");
    assert.deepEqual(await chips(), outlook);
    await openRule();
    assert.ok((await card()).includes(text), "missing: " + text);
    assert.doesNotMatch(
      await card(),
      /S[1-4]-VEH|Stage [1-4]\b/,
      "rule id or digit stage on card",
    );
    if (rule) {
      await click("Rule details");
      assert.ok((await card()).includes(rule), "missing: " + rule);
      await click("Rule details");
    } else assert.equal(await page.getByText("Rule details").count(), 0);
    if (name === "vehicle-outlook")
      await page
        .locator(".rises")
        .evaluate((el) => el.scrollIntoView({ block: "end" }));
    if (name) await shot(name);
    await click("Share");
    await page.getByText("Copied", { exact: true }).waitFor();
    const summary = await page.evaluate(() => navigator.clipboard.readText());
    assert.ok(
      summary.includes("Demo") &&
        summary.includes(verdict.replaceAll("_", " ").toUpperCase()) &&
        summary.includes("Direction No. 104"),
    );
    await click("Edit");
  };
  // a) BS-IV diesel car in Delhi: allowed at Stage II, not allowed from Stage III (p24)
  await run(
    {
      vehicle_type: "car",
      fuel: "diesel",
      bs_norm: "BS-IV",
      district: "Delhi",
    },
    "allowed",
    ["not_allowed@24", "not_allowed@24"],
    "Allowed today (Stage II). Not allowed if Stage III is invoked.",
    "Rule S3-VEH-02 · applies from Stage III",
    null,
  );
  await click("Check vehicle");
  await openRule();
  await visible("[data-verdict] blockquote");
  assert.equal(await page.locator("[data-verdict] blockquote").count(), 1);
  assert.ok((await card()).includes("Exemption: Persons with Disabilities"));
  assert.ok((await card()).includes("Other advisories (3)"));
  assert.ok(
    !(await card()).includes("Keep a valid PUC"),
    "advisories start collapsed",
  );
  await shot("allowed");
  await click("हिं");
  assert.equal(
    await page.locator("[data-verdict] .reason").innerText(),
    "आज अनुमति है (चरण II)। चरण III लागू होने पर अनुमति नहीं होगी।",
  );
  await click("EN");
  await click("Edit");
  // b) BS-VI diesel car: allowed at every stage, no rule to show
  await run(
    { bs_norm: "BS-VI" },
    "allowed",
    ["allowed", "allowed"],
    "No GRAP restriction applies to this vehicle at any stage",
    null,
    null,
  );
  // goods vehicle: truck fields appear, no bus toggle; unknown size leaves Stage III/IV undecided
  await choose({ vehicle_type: "goods", bs_norm: "BS-IV" });
  for (const name of ["goods_class", "registered_in"])
    await visible("select[name=" + name + "]");
  assert.equal(await page.getByRole("switch").count(), 0);
  await run(
    {},
    "allowed",
    ["check_exemptions", "check_exemptions"],
    "If GRAP rises",
    "Rule S1-VEH-01 · applies from Stage I",
    null,
  );
  // at Stage II nothing is missing yet (missing_fields is empty), so no hint
  assert.equal(await page.locator(".hint").count(), 0);
  // c) outside-registered BS-IV diesel HGV entering Delhi: allowed until Stage IV (p27);
  // the exemption is part of the quoted clause, so it is not repeated
  await run(
    { goods_class: "HGV", registered_in: "outside" },
    "allowed",
    ["allowed", "not_allowed@27"],
    "Allowed today (Stage II). Not allowed if Stage IV is invoked.",
    "Rule S4-VEH-01A · applies from Stage IV",
    "vehicle-outlook",
  );
  assert.equal(await page.locator(".hint").count(), 0);
  await click("Check vehicle");
  await openRule();
  assert.ok(!(await card()).includes("Exemption:"), "exemption repeated");
  assert.ok((await card()).includes("Other advisories (4)"));
  await click("Edit");
  // d) inter-state BS-IV diesel bus: not allowed (p17)
  await choose({ vehicle_type: "bus" });
  assert.equal(await page.locator("select[name=goods_class]").count(), 0);
  await page
    .getByRole("switch", { name: "Inter-city / inter-state bus" })
    .check();
  await run(
    {},
    "not_allowed",
    ["not_allowed@17", "not_allowed@17"],
    "Do not permit inter-city/ inter-state buses",
    "Rule S1-VEH-04 · applies from Stage I",
    "not_allowed",
  );
  console.log(
    "Mocks a-d: verdicts, Roman stages, rule details, outlook chips and clipboard passed",
  );
  await click("Check vehicle");
  await click("हिं");
  await page.getByText("अनुमति नहीं है", { exact: true }).waitFor();
  await page.getByText("GRAP बढ़ने पर", { exact: true }).waitFor();
  await visible("[data-verdict] .rises a");
  assert.match(
    await page.locator("[data-outlook]").first().innerText(),
    /चरण IV|चरण III/,
  );
  assert.match(await card(), /चरण II के तहत/);
  await shot("vehicle");
  console.log("390px | Hindi verdict card and outlook chips passed");

  // check_exemptions: test-only fixture (backend output at Stage III, truck size not given)
  await click("EN");
  await click("Edit");
  await page.evaluate(
    (fixture) => (window.__vehicleFixture = fixture),
    FIXTURE,
  );
  await choose({ vehicle_type: "goods" });
  await run(
    { goods_class: "", registered_in: "" },
    "check_exemptions",
    ["check_exemptions"],
    "Check before driving: a Stage III restriction may apply.",
    "Rule S3-VEH-03 · applies from Stage III",
    "check_exemptions",
  );
  await visible(".hint");
  const hint = await page.locator(".hint").innerText();
  assert.equal(
    hint,
    "For a definite answer, choose Truck size and Registered in",
  );
  await click("Check vehicle");
  await openRule();
  assert.doesNotMatch(await card(), /goods_class|registered_in|PUC/);
  assert.ok((await card()).includes("Other advisories (5)"));
  console.log("missing_fields hint: " + hint);
  // live backend order: verdict, LLM rewording, exemption, clause, condition. Only the rewording is dropped.
  await click("Edit");
  await page.evaluate((fixture) => (window.__vehicleFixture = fixture), {
    ...FIXTURE,
    verdict: "not_allowed",
    explanation:
      "Not allowed under Stage 3. Governments must limit old cars. Exemption: Persons with Disabilities may ply them. Rule text: “Impose strict restrictions on BS III petrol LMVs.” Applies only in Delhi.",
  });
  await click("Check vehicle");
  await openRule();
  const live = await card();
  for (const text of [
    "Not allowed under Stage III.",
    "Exemption: Persons with Disabilities may ply them.",
    "“Impose strict restrictions on BS III petrol LMVs.”",
    "Applies only in Delhi.",
  ])
    assert.ok(live.includes(text), "missing: " + text);
  assert.doesNotMatch(live, /Governments must limit|Rule text:/);
  // a blank advisory is never rendered or counted
  await click("Edit");
  await page.evaluate((fixture) => (window.__vehicleFixture = fixture), {
    ...FIXTURE,
    advisories: [
      { text_en: "", text_hi: "", rule_id: "X", page: 1 },
      { text_en: "  ", text_hi: "  ", rule_id: "Y", page: 1 },
      FIXTURE.advisories[0],
    ],
  });
  await click("Check vehicle");
  await click("Other advisories (1)");
  assert.deepEqual(
    await page.locator("[data-verdict] details.more li").allInnerTexts(),
    [FIXTURE.advisories[0].text_en],
  );
  await page.evaluate(() => delete window.__vehicleFixture);
  console.log(
    "390px | check_exemptions fixture: Stage III card, chip and hint passed",
  );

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
  for (const row of await page.locator(".suggestion").all()) {
    const { height } = await row.boundingBox();
    assert.ok(height >= 60 && height <= 68, "question row " + height);
  }
  const gap = async () => {
    const footer = await page.locator("footer").boundingBox();
    const form = await page.locator("#dock form").boundingBox();
    assert.ok(form.y + form.height <= 844, "composer off screen");
    return form.y - footer.y - footer.height;
  };
  const space = await gap();
  assert.ok(space >= 0 && space <= 40, "gap above composer " + space);
  console.log(
    "1280px | 64px question rows, composer " + space + "px below content",
  );

  // a long clause is clamped to 6 lines with its full text in the page; a short one has no toggle
  const long = "Stop entry of trucks into Delhi. ".repeat(30).trim();
  const askFixture = async (text, question) => {
    await page.evaluate((t) => (window.__answerFixture = t), text);
    await page.getByRole("textbox").fill(question);
    await page.getByRole("textbox").press("Enter");
    await page.locator("[data-mode]").last().locator("blockquote").waitFor();
    await page.waitForTimeout(600);
    return page.locator("[data-mode]").last();
  };
  for (const [width, question, show, less] of [
    [1280, "trucks?", "Show full clause", "Show less"],
    [390, "ट्रक?", "पूरा खंड देखें", "कम दिखाएँ"],
  ]) {
    await page.setViewportSize({ width, height: 844 });
    const reply = await askFixture(`Rule: “${long}”`, question);
    const quote = reply.locator("blockquote");
    const height = async () => (await quote.boundingBox()).height;
    const lines = await quote.evaluate(
      (el) => el.clientHeight / parseFloat(getComputedStyle(el).lineHeight),
    );
    assert.equal(Math.round(lines), 6);
    assert.equal(await quote.innerText(), "“" + long + "”");
    const clamped = await height();
    await reply.getByRole("button", { name: show }).click();
    assert.ok((await height()) > clamped);
    await reply.getByRole("button", { name: less }).click();
    assert.equal(await height(), clamped);
    await shot("clause-" + width);
    await gap();
  }
  const short = await askFixture(
    "Rule: “Parking fees may be higher.”",
    "fees?",
  );
  assert.equal(await short.locator(".unfold").count(), 0);
  console.log(
    "1280px, 390px | long clause: 6 lines, toggle (en, hi), full text in page",
  );

  // a reading older than 2 h shows the CPCB time in IST, whatever the device's time zone
  const abroad = await browser.newPage({
    viewport: { width: 390, height: 844 },
    timezoneId: "America/New_York",
  });
  await abroad.clock.install({ time: new Date("2026-12-19T02:12:00+05:30") });
  await abroad.goto(url || server.resolvedUrls.local[0]);
  await abroad.clock.runFor(1000);
  const when = abroad.locator(".when");
  assert.match(await when.innerText(), /^Updated 1[12] min ago$/);
  await abroad.clock.fastForward("03:00:00");
  await abroad.getByText("Data from CPCB as of").waitFor();
  const stale = [await when.innerText()];
  await abroad.getByText("हिं", { exact: true }).click();
  stale.push(await when.innerText());
  assert.match(stale[0], /^Data from CPCB as of 19\sDec,\s2:00\sam\sIST$/);
  assert.match(stale[1], /^CPCB का डेटा: 19\sदिस.*2:00.*IST$/);
  await abroad.screenshot({ path: ".screenshots/stale-aqi.png" });
  await abroad.close();
  console.log("Stale AQI label: " + stale.join(" | "));
  assert.deepEqual(errors, []);
  console.log(
    "390px | no console errors across chat, vehicle and desktop views",
  );
} finally {
  await browser.close();
  await server?.close();
}
