import { createPortal } from "react-dom";
import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Wind,
  FileText,
  School,
  HardHat,
  Languages,
  ChevronRight,
  MapPin,
  Copy,
  Pencil,
  Send,
  ThumbsUp,
  ThumbsDown,
  Car,
  MessageCircle,
  ArrowUpRight,
  TrendingUp,
  TrendingDown,
  MoveRight,
  CircleCheck,
  Ban,
  TriangleAlert,
} from "lucide-react";
import {
  status,
  ask,
  feedback,
  check,
  disclaimer,
  mock,
  type Status,
  type Lang,
  type Citation,
  type Answer,
  type Result,
  type Vehicle,
  type Outlook,
} from "./api";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-devanagari";
import "./style.css";

function date(value: string, hi: boolean) {
  return new Date(value + "T00:00:00").toLocaleDateString(
    hi ? "hi-IN" : "en-IN",
    { day: "numeric", month: "short", year: "numeric" },
  );
}

const categories: Record<string, string> = {
  Good: "अच्छा",
  Satisfactory: "संतोषजनक",
  Moderate: "मध्यम",
  Poor: "खराब",
  "Very Poor": "बहुत खराब",
  Severe: "गंभीर",
};
function Explainer({ hi }: { hi: boolean }) {
  const [first] = useState(() => {
    try {
      return !localStorage.getItem("grap-seen");
    } catch {
      return true;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem("grap-seen", "1");
    } catch {
      /* Storage may be disabled. */
    }
  }, []);
  if (!first) return null;
  return (
    <details open className="mb-3 text-sm">
      <summary className="cursor-pointer py-3 font-semibold">
        {hi ? "GRAP क्या है?" : "What is GRAP?"}
      </summary>
      {hi ? (
        <>
          <p>GRAP दिल्ली-एनसीआर में प्रदूषण घटाने की योजना है।</p>
          <p>लागू चरण CAQM के आदेश से तय होता है।</p>
          <p>हर चरण में पिछले चरणों के नियम भी लागू रहते हैं।</p>
        </>
      ) : (
        <>
          <p>GRAP is Delhi-NCR’s plan to cut air pollution.</p>
          <p>CAQM orders set the active stage.</p>
          <p>Each stage keeps the earlier rules in force.</p>
        </>
      )}
    </details>
  );
}
function Network({ hi }: { hi: boolean }) {
  const [online, set] = useState(navigator.onLine);
  const [slow, count] = useState(0);
  useEffect(() => {
    const update = () => set(navigator.onLine);
    const start = () => count((n) => n + 1);
    const stop = () => count((n) => Math.max(0, n - 1));
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    window.addEventListener("slow-start", start);
    window.addEventListener("slow-end", stop);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
      window.removeEventListener("slow-start", start);
      window.removeEventListener("slow-end", stop);
    };
  }, []);
  if (online && !slow) return null;
  return (
    <p
      role="status"
      className="fixed inset-x-0 top-0 z-10 bg-amber-100 p-2 text-center text-sm text-amber-950"
    >
      {online
        ? hi
          ? "कनेक्शन धीमा है। कृपया प्रतीक्षा करें।"
          : "Slow connection. Still waiting for a response."
        : hi
          ? "आप ऑफ़लाइन हैं। जानकारी पुरानी हो सकती है।"
          : "You’re offline. Information may be out of date."}
    </p>
  );
}
function Skyline() {
  return (
    <svg
      className="skyline"
      aria-hidden="true"
      viewBox="0 0 200 140"
      fill="currentColor"
    >
      <circle cx="119" cy="67" r="49" fill="#fff3cd" opacity=".84" />
      <path
        d="M10 127h12v-15h12V98h8v8h11V86h9v9h10v-9h18v21h32V77h15V67h9v12h14v17h15V83h12v13h13v44H10Z"
        opacity=".17"
      />
      <path
        d="M29 140v-14h9v-8h7v-9a16 16 0 0 1 13-16l3-9 3 9a16 16 0 0 1 13 16v9h9v22M154 140l7-66h-2v-3h2l2-19h-2v-3h3l2-16h-2v-3h2l2-19 2 19h2v3h-2l2 16h3v3h-2l2 19h2v3h-2l8 66"
        opacity=".47"
      />
      <path
        fillRule="evenodd"
        d="M73 140v-6h6v-6h4V69h-4v-5h6V52h7v-6h44v6h7v12h6v5h-4v59h4v6h6v6Zm27 0h28v-36a14 19 0 0 0-28 0ZM90 57h48v3H90Z"
      />
      <path
        stroke="#ffe7bc"
        opacity=".48"
        fill="none"
        d="M83 72h62m-62 52h17m28 0h17M89 83h5v34h-5zm45 0h5v34h-5z"
      />
      <path d="M0 140q22-6 31-5t31-4l24 2v7m54 0v-4q18-7 31-5t29-8v17" />
      <path
        d="M35 62q4-2 9 2 1-5 8-7m-2-13q5 0 8 4 4-6 9-6m-2 18q4-1 7 2 2-5 6-5"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  );
}
function Banner({ hi }: { hi: boolean }) {
  const [data, set] = useState<Status>();
  const [error, fail] = useState(false);
  const [now, tick] = useState(Date.now);
  useEffect(() => {
    status()
      .then(set)
      .catch(() => fail(true));
    const timer = setInterval(() => tick(Date.now()), 60000);
    return () => clearInterval(timer);
  }, []);

  if (error)
    return (
      <p role="alert">
        {hi ? "स्थिति उपलब्ध नहीं है" : "Status unavailable"}{" "}
        <button className="underline" onClick={() => location.reload()}>
          {hi ? "फिर कोशिश करें" : "Retry"}
        </button>
      </p>
    );
  if (!data)
    return (
      <section
        aria-busy="true"
        role="status"
        className="banner h-52 bg-slate-200 p-4"
      >
        <span className="sr-only">
          {hi ? "स्थिति लोड हो रही है" : "Loading status"}
        </span>
        {["w-1/3", "w-2/3", "w-1/2", "w-full"].map((w) => (
          <div key={w} className={w + " mb-5 h-6 rounded bg-white/70"} />
        ))}
      </section>
    );
  const { stage, since, order_no, order_url, aqi, trend } = data;
  const Trend = {
    rising: TrendingUp,
    falling: TrendingDown,
    steady: MoveRight,
  }[trend];
  const mins = Math.max(
    0,
    Math.floor((now - Date.parse(aqi.updated_at)) / 60000),
  );
  return (
    <section className={"banner stage" + stage}>
      <div className="scene">
        <Skyline />
        <div className="stage-copy">
          <p className="place">
            <MapPin />
            Delhi-NCR {mock && <span>{hi ? "नमूना डेटा" : "Demo data"}</span>}
          </p>
          <h1 className="font-semibold">
            GRAP {hi ? "चरण" : "Stage"} {["", "I", "II", "III", "IV"][stage]}
          </h1>
          <p className="text-sm">
            {hi
              ? date(since, hi) + " से लागू"
              : "In force since " + date(since, hi)}
          </p>
          <a href={order_url} target="_blank" rel="noreferrer">
            <FileText /> {hi ? "आदेश" : "Order"} {order_no} <ArrowUpRight />
          </a>
        </div>
      </div>
      <div className="reading">
        <strong className="flex items-center gap-1">
          AQI <b>{aqi.value}</b> <Trend aria-label={trend} />
          <span className="aqi" data-category={aqi.category}>
            {hi ? (categories[aqi.category] ?? aqi.category) : aqi.category}
          </span>
        </strong>
        <span>
          {hi ? mins + " मिनट पहले अपडेट" : "Updated " + mins + " min ago"}
        </span>
      </div>
    </section>
  );
}
function Source({ c, hi }: { c: Citation; hi: boolean }) {
  return (
    <a
      className="source"
      href={c.url + "#page=" + c.page}
      target="_blank"
      rel="noreferrer"
      title={c.title}
    >
      <FileText /> {c.order_no} · {date(c.date, hi)} · {hi ? "पृ." : "p."}{" "}
      {c.page}
      <ArrowUpRight />
    </a>
  );
}

type Turn = { a: Answer; question: string };
function Reply({ a, question }: Turn) {
  const [vote, setVote] = useState<boolean>();
  const [saving, save] = useState(false);
  const [failed, fail] = useState(false);
  async function rate(helpful: boolean) {
    save(true);
    fail(false);
    try {
      await feedback(question, a.answer_id, helpful);
      setVote(helpful);
    } catch {
      fail(true);
    } finally {
      save(false);
    }
  }

  const hi = a.lang === "hi";
  const labels = {
    rules: hi ? "सत्यापित नियम" : "Verified rule",
    rag: hi ? "आधिकारिक आदेश से" : "From official order",
    declined: hi ? "पक्का नहीं — आदेश पढ़ें" : "Not sure — read the order",
  };
  return (
    <article lang={a.lang} data-mode={a.mode} data-answer-id={a.answer_id}>
      <strong className={"badge " + a.mode}>{labels[a.mode]}</strong>
      <p className="mt-2">{a.citations.length ? a.answer : labels.declined}</p>
      {a.citations.map((c, i) => (
        <Source key={i} c={c} hi={hi} />
      ))}

      <div className="feedback flex items-center gap-1 text-sm">
        <span className="mr-auto" role="status">
          {failed
            ? hi
              ? "फिर कोशिश करें"
              : "Try again"
            : vote !== undefined
              ? hi
                ? "धन्यवाद"
                : "Thanks for your feedback"
              : hi
                ? "मदद मिली?"
                : "Was this helpful?"}
        </span>
        {[true, false].map((yes) => (
          <button
            key={String(yes)}
            disabled={saving || vote !== undefined}
            aria-label={
              yes ? (hi ? "हाँ" : "Helpful") : hi ? "नहीं" : "Not helpful"
            }
            aria-pressed={vote === yes}
            onClick={() => rate(yes)}
          >
            {yes ? <ThumbsUp /> : <ThumbsDown />}
          </button>
        ))}
      </div>
    </article>
  );
}

function Verdict({
  r,
  hi,
  summary,
}: {
  r: Result;
  hi: boolean;
  summary: string;
}) {
  const [copied, setCopied] = useState<"ok" | "failed">();

  const Icon = {
    allowed: CircleCheck,
    not_allowed: Ban,
    check_exemptions: TriangleAlert,
  }[r.verdict];
  const label = {
    allowed: hi ? "अनुमति है" : "ALLOWED",
    not_allowed: hi ? "अनुमति नहीं है" : "NOT ALLOWED",
    check_exemptions: hi ? "छूट जाँचें" : "CHECK EXEMPTIONS",
  }[r.verdict];

  const c = r.citation;
  const { head, quote, tail, advisories } = layout(r, hi);
  const explanation = romanize(hi ? r.explanation_hi : r.explanation);
  const from = roman[Number(r.rule_id.match(/^S([1-4])/)?.[1])];
  async function share() {
    const prefix = mock ? (hi ? "नमूना · " : "Demo · ") : "";
    const text = [
      prefix + "Saans Saathi · GRAP " + roman[r.stage] + " · " + label,
      summary,
      explanation,
      c.order_no + " · " + c.date + " · " + (hi ? "पृ. " : "p. ") + c.page,
      c.url + "#page=" + c.page,
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopied("ok");
    } catch {
      setCopied("failed");
    }
  }
  return (
    <article data-verdict={r.verdict} className={r.verdict + " result"}>
      <h2 className="flex gap-2 items-center">
        <Icon />
        {label}
      </h2>
      <p>
        GRAP {hi ? "चरण" : "Stage"} {roman[r.stage]}
      </p>
      <div className="explanation">
        {head.map((s, n) => (
          <p key={"h" + n}>{s}</p>
        ))}
        {quote && <blockquote lang="en">“{quote}”</blockquote>}
        {tail.map((s, n) => (
          <p key={"t" + n}>{s}</p>
        ))}
      </div>
      {advisories.length > 0 && (
        <details className="more">
          <summary>
            {hi ? "अन्य सलाह" : "Other advisories"} ({advisories.length})
          </summary>
          <ul>
            {advisories.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </details>
      )}
      <Source c={r.citation} hi={hi} />
      {from && (
        <details className="more">
          <summary>{hi ? "नियम विवरण" : "Rule details"}</summary>
          <p>
            {hi
              ? `नियम ${r.rule_id} · चरण ${from} से लागू`
              : `Rule ${r.rule_id} · applies from Stage ${from}`}
          </p>
        </details>
      )}
      {r.outlook.length > 0 && <Rises outlook={r.outlook} hi={hi} />}
      <button onClick={share} className="mt-2 w-full bg-white">
        <Copy />
        {copied === "ok"
          ? hi
            ? "कॉपी हो गया"
            : "Copied"
          : hi
            ? "साझा करें"
            : "Share"}
      </button>
      {copied === "failed" && (
        <p role="alert">
          {hi
            ? "कॉपी नहीं हुआ। क्लिपबोर्ड की अनुमति दें।"
            : "Couldn’t copy. Allow clipboard access and try again."}
        </p>
      )}
    </article>
  );
}
const roman = ["", "I", "II", "III", "IV"];
const romanize = (text: string) =>
  text.replace(
    /(Stage|चरण) ([1-4])(?!\d)/g,
    (_, word, n) => word + " " + roman[n],
  );
// shortcut: advisory notes are recognised by the opening words of their condition text in
// data/rules/grap_rules.json; update this list when those notes change
const advisoryStarts = [
  "Keep a valid PUC",
  "Trucks not destined",
  "Overaged diesel",
  "Construction material and debris",
  "Carrying construction material",
  "Parking fees",
  "The state government may introduce",
  "वैध PUC",
  "जिन ट्रकों",
  "NGT/सुप्रीम",
  "निर्माण सामग्री और मलबा",
  "कच्ची सड़कों",
  "पार्किंग शुल्क",
  "राज्य सरकार ऑड-ईवन",
];
/** Split an explanation into lead, quoted clause, rule-specific sentences and general advisories. */
function layout(r: Result, hi: boolean) {
  const [lead, quote = "", rest = ""] = (
    hi ? r.explanation_hi : r.explanation
  ).split(/“([^”]+)”/);
  // the clause is English in both languages, so decide repetition from the English exemption
  const exemption = r.explanation.match(/Exemption: (.+?\.)(?=\s|$)/)?.[1];
  const repeated = !!exemption && quote.includes(exemption);
  const sentences = (quote ? rest : lead)
    .split(/(?<=[.।])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const advisory = (s: string) => advisoryStarts.some((a) => s.startsWith(a));
  return {
    head: quote ? [romanize(lead.trim())] : [],
    quote,
    tail: sentences
      .filter((s) => !advisory(s) && !(repeated && /^(Exemption:|छूट:)/.test(s)))
      .map(romanize),
    advisories: sentences.filter(advisory),
  };
}
const verdictIcon = {
  allowed: CircleCheck,
  not_allowed: Ban,
  check_exemptions: TriangleAlert,
};
function Rises({ outlook, hi }: { outlook: Outlook[]; hi: boolean }) {
  const word = {
    allowed: hi ? "अनुमति" : "Allowed",
    not_allowed: hi ? "अनुमति नहीं" : "Not allowed",
    check_exemptions: hi ? "जाँचें" : "Check",
  };
  return (
    <div className="rises">
      <h3>{hi ? "GRAP बढ़ने पर" : "If GRAP rises"}</h3>
      <ul>
        {outlook.map((o) => {
          const Icon = verdictIcon[o.verdict];
          const body = (
            <>
              <Icon />
              <span>
                {hi ? "चरण" : "Stage"} {roman[o.stage]}
              </span>
              <b>{word[o.verdict]}</b>
            </>
          );
          // only a restriction needs its page; "allowed" has no clause to point at
          return (
            <li key={o.stage}>
              {o.verdict === "not_allowed" ? (
                <a
                  className={"chip " + o.verdict}
                  data-outlook={o.verdict}
                  data-page={o.citation.page}
                  href={o.citation.url + "#page=" + o.citation.page}
                  target="_blank"
                  rel="noreferrer"
                  title={o.citation.order_no}
                >
                  {body}
                  <small>
                    {hi ? "पृ." : "p."} {o.citation.page}
                  </small>
                </a>
              ) : (
                <span className={"chip " + o.verdict} data-outlook={o.verdict}>
                  {body}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
const topics = [Car, School, HardHat, Languages];
const questions = [
  "Can I drive my BS-IV diesel car today?",
  "Are schools online?",
  "Is construction allowed?",
  "क्या आज निर्माण कार्य की अनुमति है?",
];
function Chat({ hi, active }: { hi: boolean; active: boolean }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const [expanded, expand] = useState(false);
  const started = !!(turns.length || pending || error);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (active && started) end.current?.scrollIntoView({ block: "end" });
  }, [pending, turns, error, active, started]);
  async function send(question: string) {
    if (!question || pending) return;
    expand(false);
    setPending(question);
    setInput("");
    setError("");
    try {
      const a = await ask(question);
      if (!a.citations?.length && a.mode !== "declined")
        throw Error("No citation");
      setTurns((old) => [...old, { question, a }]);
    } catch {
      setError(question);
    } finally {
      setPending("");
    }
  }
  const chips = (
    <div className="questions">
      {questions.map((q, i) => {
        const Topic = topics[i];
        return (
          <button
            className="suggestion"
            lang={i === 3 ? "hi" : "en"}
            key={q}
            disabled={!!pending}
            onClick={() => send(q)}
          >
            <Topic />
            <span>{q}</span>
            <ChevronRight />
          </button>
        );
      })}
    </div>
  );
  const placeholder = hi ? "GRAP के बारे में पूछें" : "Ask about GRAP rules";
  return (
    <>
      {!started && (
        <>
          <h2 className="my-3">
            {hi ? "आज क्या अनुमति है?" : "What’s allowed today?"}
          </h2>
          {chips}
        </>
      )}{" "}
      <div aria-live="polite">
        {turns.map((t) => (
          <div key={t.a.answer_id}>
            <p className="bubble" lang={t.a.lang}>
              {t.question}
            </p>
            <Reply {...t} />
          </div>
        ))}
        {pending && (
          <>
            <p className="bubble">{pending}</p>
            <article role="status">
              {hi ? "आदेश देख रहे हैं…" : "Checking the order…"}
              <div className="mt-3 h-3 rounded bg-slate-100" />
              <div className="mt-2 h-3 w-2/3 rounded bg-slate-100" />
            </article>
          </>
        )}
        {error && (
          <div role="alert">
            <p className="bubble">{error}</p>
            {hi ? "जवाब नहीं मिला।" : "Couldn’t load the answer."}{" "}
            <button className="underline" onClick={() => send(error)}>
              {hi ? "फिर कोशिश करें" : "Retry"}
            </button>
          </div>
        )}
      </div>
      <div ref={end} className="h-3" />
      {active &&
        createPortal(
          <div className="composer">
            {started && (
              <>
                <button
                  className="text-sm text-[#075e55]"
                  aria-expanded={expanded}
                  onClick={() => expand(!expanded)}
                >
                  {hi ? "सुझाव" : "Suggestions"}
                </button>
                {expanded && (
                  <div className="max-h-[30dvh] overflow-auto pb-2">
                    {chips}
                  </div>
                )}
              </>
            )}
            <form
              className="flex gap-2 rounded-2xl border border-[#adc4c2] bg-white p-1"
              onSubmit={(e) => {
                e.preventDefault();
                send(input.trim());
              }}
            >
              <input
                className="min-w-0 flex-1 rounded-xl px-3"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                aria-label={placeholder}
                placeholder={placeholder}
              />
              <button
                className="primary"
                aria-label={hi ? "भेजें" : "Send"}
                disabled={!!pending || !input.trim()}
              >
                <Send />
              </button>
            </form>
          </div>,
          document.getElementById("dock")!,
        )}
    </>
  );
}

const fields = {
  vehicle_type: {
    label: ["Vehicle type", "वाहन का प्रकार"],
    options: {
      car: ["Car", "कार"],
      taxi: ["Taxi", "टैक्सी"],
      two_wheeler: ["Two-wheeler", "दोपहिया"],
      goods: ["Goods vehicle", "मालवाहक"],
      bus: ["Bus", "बस"],
    },
  },
  fuel: {
    label: ["Fuel", "ईंधन"],
    options: {
      diesel: ["Diesel", "डीज़ल"],
      petrol: ["Petrol", "पेट्रोल"],
      electric: ["Electric", "इलेक्ट्रिक"],
      cng: ["CNG", "सीएनजी"],
    },
  },
  bs_norm: {
    label: ["BS norm", "बीएस मानक"],
    options: {
      "BS-III": ["BS-III", "BS-III"],
      "BS-IV": ["BS-IV", "BS-IV"],
      "BS-VI": ["BS-VI", "BS-VI"],
    },
  },
  district: {
    label: ["District", "ज़िला"],
    options: {
      Delhi: ["Delhi", "दिल्ली"],
      Gurugram: ["Gurugram", "गुरुग्राम"],
      Faridabad: ["Faridabad", "फ़रीदाबाद"],
      Ghaziabad: ["Ghaziabad", "गाज़ियाबाद"],
      "Gautam Budh Nagar": [
        "Noida (Gautam Budh Nagar)",
        "नोएडा (गौतम बुद्ध नगर)",
      ],
      Sonipat: ["Sonipat", "सोनीपत"],
      other: ["Other", "अन्य"],
    },
  },
} satisfies {
  [K in "vehicle_type" | "fuel" | "bs_norm" | "district"]: {
    label: string[];
    options: Record<Vehicle[K], string[]>;
  };
};
const keys = Object.keys(fields) as (keyof typeof fields)[];
// Shown only for goods vehicles; "" = not sure, so the field is left out of the request.
const truck = {
  goods_class: {
    label: ["Truck size", "ट्रक का आकार"],
    options: {
      "": ["Not sure", "पता नहीं"],
      LGV: ["Light (LGV)", "हल्का (LGV)"],
      MGV: ["Medium (MGV)", "मध्यम (MGV)"],
      HGV: ["Heavy (HGV)", "भारी (HGV)"],
    },
  },
  registered_in: {
    label: ["Registered in", "पंजीकरण"],
    options: {
      "": ["Not sure", "पता नहीं"],
      delhi: ["Delhi", "दिल्ली"],
      outside: ["Outside Delhi", "दिल्ली के बाहर"],
    },
  },
} satisfies {
  [K in "goods_class" | "registered_in"]: {
    label: string[];
    options: Record<"" | NonNullable<Vehicle[K]>, string[]>;
  };
};
const truckKeys = Object.keys(truck) as (keyof typeof truck)[];
const interstate = ["Inter-city / inter-state bus", "अंतर-शहर / अंतर-राज्य बस"];
/** Optional fields that would decide the verdict: named in the explanation, or unknown while a higher stage says "check". */
function undecided(r: Result, v: Vehicle) {
  const named = (
    ["goods_class", "registered_in", "interstate_bus"] as const
  ).filter((f) => r.explanation.includes(f));
  const ahead =
    v.vehicle_type === "goods" &&
    r.outlook.some((o) => o.verdict === "check_exemptions")
      ? truckKeys.filter((f) => !v[f])
      : [];
  return [...new Set([...named, ...ahead])];
}
function request(v: Vehicle): Vehicle {
  const { goods_class, registered_in, interstate_bus, ...base } = v;
  if (v.vehicle_type === "goods")
    return {
      ...base,
      ...(goods_class && { goods_class }),
      ...(registered_in && { registered_in }),
    };
  if (v.vehicle_type === "bus")
    return { ...base, interstate_bus: !!interstate_bus };
  return base;
}
function VehicleCheck({ hi }: { hi: boolean }) {
  const [v, set] = useState<Vehicle>({
    vehicle_type: "taxi",
    fuel: "diesel",
    bs_norm: "BS-IV",
    district: "Gautam Budh Nagar",
  });
  const [result, show] = useState<Result>();
  const [missing, setMissing] = useState<string[]>([]);
  const [busy, wait] = useState(false);
  const [error, fail] = useState(false);
  const i = hi ? 1 : 0;
  async function submit() {
    wait(true);
    fail(false);
    try {
      const r = await check(request(v));
      if (!r.citation?.url) throw Error("Missing citation");
      setMissing(undecided(r, v));
      show(r);
    } catch {
      fail(true);
    } finally {
      wait(false);
    }
  }
  if (result) {
    const details = keys.map((k) => {
      const options: Record<string, string[]> = fields[k].options;
      return options[v[k]][i];
    });
    if (v.vehicle_type === "goods")
      for (const k of truckKeys) {
        const options: Record<string, string[]> = truck[k].options;
        if (v[k]) details.push(options[v[k]!][i]);
      }
    if (v.vehicle_type === "bus" && v.interstate_bus)
      details.push(interstate[i]);
    const summary = details.join(" · ");
    return (
      <section aria-live="polite">
        <div className="flex items-center gap-3">
          <p className="flex-1 font-medium">{summary}</p>
          <button className="text-[#075e55]" onClick={() => show(undefined)}>
            <Pencil />
            {hi ? "बदलें" : "Edit"}
          </button>
        </div>
        <Verdict r={result} hi={hi} summary={summary} />
      </section>
    );
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <fieldset disabled={busy} className="grid grid-cols-2 gap-x-4 gap-y-3">
        {keys.map((k) => (
          <label
            key={k}
            className={
              "text-sm font-medium " +
              (k === "vehicle_type" || k === "district" ? "col-span-2" : "")
            }
          >
            {fields[k].label[i]}
            <select
              name={k}
              value={v[k]}
              onChange={(e) =>
                set({
                  ...v,
                  [k]: e.target.value,
                })
              }
            >
              {Object.entries(fields[k].options).map(([value, names]) => (
                <option key={value} value={value}>
                  {names[i]}
                </option>
              ))}
            </select>
          </label>
        ))}
        {v.vehicle_type === "goods" &&
          truckKeys.map((k) => (
            <label key={k} className="text-sm font-medium">
              {truck[k].label[i]}
              <select
                name={k}
                value={v[k] ?? ""}
                aria-invalid={missing.includes(k) && !v[k]}
                onChange={(e) =>
                  set({ ...v, [k]: e.target.value || undefined })
                }
              >
                {Object.entries(truck[k].options).map(([value, names]) => (
                  <option key={value} value={value}>
                    {names[i]}
                  </option>
                ))}
              </select>
            </label>
          ))}
        {v.vehicle_type === "bus" && (
          <label className="col-span-2 flex min-h-12 items-center justify-between gap-2">
            {interstate[i]}
            <input
              type="checkbox"
              role="switch"
              name="interstate_bus"
              checked={!!v.interstate_bus}
              onChange={(e) => set({ ...v, interstate_bus: e.target.checked })}
            />
          </label>
        )}
        {missing.length > 0 && (
          <p className="hint col-span-2" role="note">
            <TriangleAlert />
            {(hi ? "पक्के जवाब के लिए चुनें: " : "For a definite answer, choose ") +
              missing
                .map((f) =>
                  f === "interstate_bus"
                    ? interstate[i]
                    : truck[f as keyof typeof truck].label[i],
                )
                .join(hi ? " और " : " and ")}
          </p>
        )}
        <button className="primary col-span-2 min-h-12">
          <Car />
          {busy
            ? hi
              ? "जाँच जारी है…"
              : "Checking…"
            : hi
              ? "वाहन की जाँच करें"
              : "Check vehicle"}
        </button>
      </fieldset>
      {error && (
        <p role="alert">
          {hi
            ? "जाँच नहीं हो सकी। फिर कोशिश करें।"
            : "Couldn’t check this vehicle. Please try again."}
        </p>
      )}
    </form>
  );
}
function App() {
  const [lang, set] = useState<Lang>("en");
  const hi = lang === "hi";
  const [vehicle, select] = useState(false);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  return (
    <main className="shell">
      <header className="flex items-center justify-between py-3">
        <div className="flex gap-2 items-center">
          <Wind className="logo" />
          <div className="leading-tight">
            <strong className="text-xl">Saans Saathi</strong>
            <div className="text-sm" lang="hi">
              साँस साथी
            </div>
          </div>
        </div>
        <div className="languages">
          {(["en", "hi"] as const).map((l) => (
            <button
              lang={l}
              key={l}
              aria-pressed={l === lang}
              onClick={() => set(l)}
            >
              {l === "en" ? "EN" : "हिं"}
            </button>
          ))}
        </div>
      </header>
      <Network hi={hi} />
      <aside>
        <Banner hi={hi} />
      </aside>
      <div className="workspace">
        <nav className="grid grid-cols-[2fr_3fr]">
          <button aria-pressed={!vehicle} onClick={() => select(false)}>
            <MessageCircle />
            {hi ? "पूछें" : "Ask"}
          </button>
          <button aria-pressed={vehicle} onClick={() => select(true)}>
            <Car />
            {hi ? "वाहन जाँचें" : "Check my vehicle"}
          </button>
        </nav>
        <div hidden={vehicle}>
          <Explainer hi={hi} />
          <Chat hi={hi} active={!vehicle} />
        </div>
        <div hidden={!vehicle}>
          <VehicleCheck hi={hi} />
        </div>
        <footer className="text-center text-xs">
          {hi ? "यह कानूनी सलाह नहीं है। आधिकारिक CAQM आदेश मान्य हैं।" : disclaimer}
        </footer>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
