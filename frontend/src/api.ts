export type Lang = "en" | "hi";
export type Stage = { stage: 1 | 2 | 3 | 4; since: string };
export type Status = Stage & {
  stage_name: string;
  order_no: string;
  order_url: string;
  latest_order_no: string;
  latest_order_date: string;
  aqi: {
    value: number;
    category: string;
    updated_at: string;
    station_count: number;
  } | null;
  trend: "rising" | "falling" | "steady";
};
export type Citation = {
  order_no: string;
  date: string;
  title: string;
  page: number;
  url: string;
};
export type Answer = {
  answer_id: string;
  answer: string;
  lang: Lang;
  mode: "rules" | "rag" | "declined";
  citations: Citation[];
  stage: Stage;
  disclaimer: string;
};
export type Vehicle = {
  vehicle_type: "car" | "two_wheeler" | "goods" | "bus" | "taxi";
  fuel: "petrol" | "diesel" | "cng" | "electric";
  bs_norm: "BS-III" | "BS-IV" | "BS-VI";
  district:
    | "Delhi"
    | "Gurugram"
    | "Faridabad"
    | "Ghaziabad"
    | "Gautam Budh Nagar"
    | "Sonipat"
    | "other";
  goods_class?: "LGV" | "MGV" | "HGV";
  registered_in?: "delhi" | "outside";
  interstate_bus?: boolean;
};
export type Verdict = "allowed" | "not_allowed" | "check_exemptions";
export type Outlook = {
  stage: number;
  verdict: Verdict;
  rule_id: string;
  citation: Citation;
};
export type Advisory = {
  text_en: string;
  text_hi: string;
  rule_id: string;
  page: number;
};
export type Field = "goods_class" | "registered_in" | "interstate_bus";
export type Result = {
  verdict: Verdict;
  stage: number;
  rule_id: string;
  explanation: string;
  explanation_hi: string;
  citation: Citation;
  advisories: Advisory[];
  missing_fields: Field[];
  outlook: Outlook[];
};
export const mock = import.meta.env.VITE_MOCK === "true";
export const disclaimer = "Not legal advice. Official CAQM orders prevail.";
const stage: Stage = { stage: 2, since: "2026-11-02" };
const order = {
  order_no: "DEMO-02",
  date: stage.since,
  title: "Stage II sample order",
  url: new URL("/sample.pdf", location.href).href,
};
const citation = { ...order, page: 1 };
async function request<T>(path: string, body?: object): Promise<T> {
  const base = import.meta.env.VITE_API_URL?.replace(/\/$/, "");
  if (!base) throw Error("Missing API URL");
  let delayed = false;
  const slow = setTimeout(() => {
    delayed = true;
    window.dispatchEvent(new Event("slow-start"));
  }, 3000);
  try {
    const response = await fetch(
      base + path,
      body
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
        : {},
    );
    if (!response.ok) throw Error(String(response.status));
    return path === "/feedback" ? (undefined as T) : await response.json();
  } finally {
    clearTimeout(slow);
    if (delayed) window.dispatchEvent(new Event("slow-end"));
  }
}
const delay = () => new Promise((resolve) => setTimeout(resolve, 400));
export async function status(): Promise<Status> {
  if (!mock) return request("/status");
  await delay();
  return {
    ...stage,
    stage_name: "Very Poor",
    order_no: order.order_no,
    order_url: order.url,
    latest_order_no: "DEMO-03",
    latest_order_date: "2026-11-17",
    aqi: {
      value: 342,
      category: "Very Poor",
      updated_at: new Date(Date.now() - 12 * 60000).toISOString(),
      station_count: 38,
    },
    trend: "rising",
  };
}
// Phones on a LAN over HTTP may only expose getRandomValues.
function mockAnswerId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  return Array.from(
    bytes,
    (b, i) =>
      ([4, 6, 8, 10].includes(i) ? "-" : "") + b.toString(16).padStart(2, "0"),
  ).join("");
}
export async function ask(question: string): Promise<Answer> {
  if (!mock) return request("/ask", { question, lang: "auto" });
  await delay();
  // test-only, like __vehicleFixture: test.mjs sets an answer with a long clause
  const fixture = (window as { __answerFixture?: string }).__answerFixture;
  const hi = /[\u0900-\u097f]/.test(question);
  const reply = (mode: Answer["mode"], en: string, hindi: string): Answer => ({
    mode,
    answer_id: mockAnswerId(),
    answer: hi ? hindi : en,
    lang: hi ? "hi" : "en",
    citations: [citation],
    stage,
    disclaimer,
  });
  if (fixture) return reply("rag", fixture, fixture);
  if (/bengaluru|बेंगलुरु/i.test(question))
    return {
      ...reply(
        "declined",
        "GRAP applies only to Delhi-NCR, so it doesn’t cover Bengaluru.",
        "GRAP केवल दिल्ली-एनसीआर में लागू होता है, इसलिए यह बेंगलुरु में लागू नहीं है।",
      ),
      citations: [],
    };
  if (!/mumbai/i.test(question)) {
    if (/construction|निर्माण/i.test(question))
      return reply(
        "rag",
        "Construction can continue with dust controls. Cover loose material and sprinkle water at the site.",
        "धूल रोकने के उपायों के साथ निर्माण जारी रह सकता है। सामग्री ढकें और साइट पर पानी का छिड़काव करें।",
      );
    if (/school|स्कूल/i.test(question))
      return reply(
        "rag",
        "Stage II does not require all schools to move online. Check your school’s notice for class timings.",
        "चरण 2 में सभी स्कूलों के लिए ऑनलाइन कक्षाएँ अनिवार्य नहीं हैं। समय के लिए स्कूल की सूचना देखें।",
      );
    if (/BS-IV.*diesel car|बीएस.*डीज़ल कार/i.test(question))
      return reply(
        "rules",
        "Yes, a BS-IV diesel car can run under this sample Stage II order. Keep your pollution certificate current.",
        "हाँ, इस उदाहरण में चरण 2 के दौरान बीएस-IV डीज़ल कार चला सकते हैं। प्रदूषण प्रमाणपत्र वैध रखें।",
      );
  }
  return reply(
    "declined",
    "Not sure — please read order DEMO-02. This example covers Delhi-NCR only.",
    "पक्का नहीं है। कृपया आदेश DEMO-02 पढ़ें। यह उदाहरण केवल दिल्ली-एनसीआर के लिए है।",
  );
}
// Mock verdicts copy the backend's /vehicle-check output for Stage II (Bedrock rewording off).
const schedule = {
  order_no: "Direction No. 104 (F. No. A-110018/01/2021-CAQM)",
  date: "2026-09-29",
  title: "Revised Schedule of GRAP for NCR",
  url: order.url,
};
const at = (page: number) => ({ ...schedule, page });
const clause = {
  car: "NCR State Govts. / GNCTD to impose strict restrictions on plying of BS III petrol and BS IV diesel or below standard Light Motor Vehicles (LMVs) (4 wheelers) in Delhi and in the High Vehicle Density (HVD) districts of Gurugram, Faridabad, Sonipat, Ghaziabad and Gautam Budha Nagar.",
  truck:
    "Stop entry of trucks i.e. Heavy Goods Vehicles (HGVs) into Delhi. All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi.",
  bus: "Do not permit inter-city/ inter-state buses from any city/ town of the states of Haryana, Uttar Pradesh, Rajasthan and also from the adjoining states of Punjab, Himachal Pradesh, Madhya Pradesh, Uttarakhand and J&K, other than EV / CNG / BS-VI Diesel, to ply in Delhi- NCR.",
};
// [rule_id, page, English, Hindi]: the advisory rules' notes from data/rules/grap_rules.json
const advice: [string, number, string, string][] = [
  [
    "S1-VEH-01",
    14,
    "Keep a valid PUC certificate; visibly polluting vehicles can be impounded.",
    "वैध PUC प्रमाणपत्र रखें; साफ़ धुआँ छोड़ते वाहन ज़ब्त हो सकते हैं।",
  ],
  [
    "S1-VEH-02",
    14,
    "Trucks not destined for Delhi must go via the Eastern/Western Peripheral Expressways.",
    "जिन ट्रकों की मंज़िल दिल्ली नहीं है, उन्हें पेरिफेरल एक्सप्रेसवे से जाना होगा।",
  ],
  [
    "S1-VEH-03",
    15,
    "Overaged diesel/petrol vehicles are banned under NGT/Supreme Court orders.",
    "NGT/सुप्रीम कोर्ट के आदेशों के तहत पुराने (अवधि पार) डीज़ल/पेट्रोल वाहन प्रतिबंधित हैं।",
  ],
  [
    "S1-VEH-06",
    13,
    "Construction material and debris must be carried only in covered vehicles.",
    "निर्माण सामग्री और मलबा केवल ढके हुए वाहनों में ले जाएँ।",
  ],
  ["S2-VEH-01", 21, "Parking fees may be higher.", "पार्किंग शुल्क बढ़ सकता है।"],
];
function mockResult(v: Vehicle): Result {
  const old = v.bs_norm !== "BS-VI";
  const dirty =
    v.fuel === "petrol"
      ? !["car", "taxi"].includes(v.vehicle_type) || v.bs_norm === "BS-III"
      : v.fuel === "diesel" && old;
  const goods = v.vehicle_type === "goods";
  const applies: Record<string, boolean> = {
    "S1-VEH-01": true,
    "S1-VEH-02": goods,
    "S1-VEH-03": v.fuel === "petrol" || v.fuel === "diesel",
    "S1-VEH-06": goods,
    "S2-VEH-01": ["car", "two_wheeler"].includes(v.vehicle_type),
  };
  const advisories = advice
    .filter(([id]) => applies[id])
    .map(([rule_id, page, text_en, text_hi]) => ({
      text_en,
      text_hi,
      rule_id,
      page,
    }));
  const notes = (en: string, hi: string) => en + "\u0000" + hi;
  const result = (
    verdict: Verdict,
    rule_id: string,
    page: number,
    text: string,
    outlook: [Verdict, string, number][],
  ): Result => {
    const [explanation, explanation_hi] = text.split("\u0000");
    return {
      verdict,
      stage: stage.stage,
      rule_id,
      citation: at(page),
      explanation,
      explanation_hi,
      advisories,
      missing_fields: [],
      outlook: outlook.map(([verdict, rule_id, page], i) => ({
        stage: stage.stage + 1 + i,
        verdict,
        rule_id,
        citation: at(page),
      })),
    };
  };
  const later = (n: number, quote: string, exemption: string[]) =>
    notes(
      `Allowed today (Stage ${stage.stage}). If Stage ${n} is invoked: “${quote}” Exemption: ${exemption[0]}`,
      `आज अनुमति है (चरण ${stage.stage})। यदि चरण ${n} लागू होता है: “${quote}” ${exemption[1]}`,
    );
  const hvd = v.district !== "other";
  if (v.vehicle_type === "bus" && v.interstate_bus && dirty)
    return result(
      "not_allowed",
      "S1-VEH-04",
      17,
      `Not allowed under Stage ${stage.stage}. Rule text: “${clause.bus}” Applies only to inter-city/inter-state buses coming from Haryana, Uttar Pradesh, Rajasthan, Punjab, Himachal Pradesh, Madhya Pradesh, Uttarakhand or J&K.\u0000चरण ${stage.stage} के तहत अनुमति नहीं है। नियम का मूल पाठ (अंग्रेज़ी): “${clause.bus}” केवल हरियाणा, उत्तर प्रदेश, राजस्थान, पंजाब, हिमाचल, मध्य प्रदेश, उत्तराखंड या जम्मू-कश्मीर से आने वाली अंतर-शहर/अंतर-राज्य बसों पर लागू।`,
      [
        ["not_allowed", "S1-VEH-04", 17],
        ["not_allowed", "S1-VEH-04", 17],
      ],
    );
  if (["car", "taxi"].includes(v.vehicle_type) && hvd && dirty)
    return result(
      "allowed",
      "S3-VEH-02",
      24,
      later(3, clause.car, [
        "Persons with Disabilities shall be permitted to ply BS – III Petrol / BS – IV Diesel LMVs, provided that these are specifically adopted for them and are run only for their personal use.",
        "छूट: दिव्यांग व्यक्तियों के लिए विशेष रूप से अनुकूलित और केवल उनके निजी उपयोग वाले BS-III पेट्रोल / BS-IV डीज़ल वाहन चल सकते हैं।",
      ]),
      [
        ["not_allowed", "S3-VEH-02", 24],
        ["not_allowed", "S3-VEH-02", 24],
      ],
    );
  if (
    v.vehicle_type === "goods" &&
    v.district === "Delhi" &&
    dirty &&
    v.goods_class === "HGV"
  )
    return result(
      "allowed",
      "S4-VEH-01A",
      27,
      later(4, clause.truck, [
        "All LNG/ CNG / Electric/ BS-VI diesel trucks shall, however, be permitted to enter Delhi.",
        "छूट: LNG / CNG / इलेक्ट्रिक / BS-VI डीज़ल ट्रक दिल्ली में प्रवेश कर सकते हैं।",
      ]),
      [
        ["allowed", "S1-VEH-01", 14],
        ["not_allowed", "S4-VEH-01A", 27],
      ],
    );
  if (
    !dirty ||
    v.vehicle_type === "two_wheeler" ||
    !hvd ||
    v.vehicle_type === "bus"
  )
    return result(
      "allowed",
      "NONE",
      24,
      notes(
        "No GRAP restriction applies to this vehicle at any stage (revised schedule, 29.09.2026).",
        "संशोधित अनुसूची (29.09.2026) के तहत किसी भी चरण में इस वाहन पर GRAP की कोई पाबंदी नहीं है।",
      ),
      [
        ["allowed", "S1-VEH-01", 14],
        ["allowed", "S1-VEH-01", 14],
      ],
    );
  // other goods vehicles: the demo does not model them, so it only says what is known today
  return result(
    "allowed",
    "S1-VEH-01",
    14,
    notes(
      `Allowed: no rule up to Stage ${stage.stage} restricts this vehicle.`,
      `अनुमति है: चरण ${stage.stage} तक कोई नियम इस वाहन पर रोक नहीं लगाता।`,
    ),
    [
      ["check_exemptions", "S3-VEH-03", 24],
      ["check_exemptions", "S4-VEH-01A", 27],
    ],
  );
}
export async function check(v: Vehicle): Promise<Result> {
  if (!mock) return request("/vehicle-check", v);
  await delay();
  // test-only: test.mjs sets this to render a case the Stage II demo cannot reach
  const fixture = (window as { __vehicleFixture?: Result }).__vehicleFixture;
  return fixture ?? mockResult(v);
}
export async function feedback(
  question: string,
  answer_id: string,
  helpful: boolean,
) {
  if (!mock)
    return request<void>("/feedback", { question, answer_id, helpful });
  await delay();
}
