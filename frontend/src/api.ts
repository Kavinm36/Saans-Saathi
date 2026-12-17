export type Lang = "en" | "hi";
export type Stage = { stage: 1 | 2 | 3 | 4; since: string };
export type Status = Stage & {
  stage_name: string;
  order_no: string;
  order_url: string;
  aqi: {
    value: number;
    category: string;
    updated_at: string;
    station_count: number;
  };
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
  essential_goods: boolean;
};
export type Result = {
  verdict: "allowed" | "not_allowed" | "check_exemptions";
  stage: number;
  rule_id: string;
  explanation: string;
  explanation_hi: string;
  citation: Citation;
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
  if (!/bengaluru|mumbai|बेंगलुरु/i.test(question)) {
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
export const clauses: Record<string, string> = {
  "S2-A": "Other vehicles may operate with valid documents.",
  "S2-B": "BS-III diesel goods vehicles may not enter Delhi.",
  "S2-C": "Essential goods carriers must show proof of exemption.",
};
export async function check(v: Vehicle): Promise<Result> {
  if (!mock) return request("/vehicle-check", v);
  await delay();
  const result = (
    verdict: Result["verdict"],
    rule_id: string,
    explanation: string,
    explanation_hi: string,
  ): Result => ({
    verdict,
    stage: stage.stage,
    rule_id,
    explanation,
    explanation_hi,
    citation: { ...order, page: 2 },
  });
  if (v.vehicle_type === "goods" && v.essential_goods)
    return result(
      "check_exemptions",
      "S2-C",
      "Confirm that your cargo qualifies before travel.",
      "यात्रा से पहले छूट की पात्रता की पुष्टि करें।",
    );
  if (
    v.vehicle_type === "goods" &&
    v.fuel === "diesel" &&
    v.bs_norm === "BS-III" &&
    v.district === "Delhi"
  )
    return result(
      "not_allowed",
      "S2-B",
      "This diesel goods vehicle cannot enter Delhi.",
      "इस डीज़ल मालवाहक वाहन का दिल्ली में प्रवेश वर्जित है।",
    );
  return result(
    "allowed",
    "S2-A",
    "You can drive under this sample order. Keep your documents current.",
    "इस नमूना आदेश के तहत आप वाहन चला सकते हैं। अपने दस्तावेज़ वैध रखें।",
  );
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
