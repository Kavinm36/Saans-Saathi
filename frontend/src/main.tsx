import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Wind,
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
  check,
  disclaimer,
  mock,
  type Status,
  type Lang,
  type Citation,
  type Answer,
  type Result,
  type Vehicle,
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
  if (!data)
    return (
      <p role="status">
        {error ? (hi ? "स्थिति उपलब्ध नहीं है" : "Status unavailable") : "…"}
      </p>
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
      <div className="relative overflow-hidden p-4">
        <svg
          aria-hidden="true"
          viewBox="0 0 160 112"
          className="absolute bottom-0 right-0 w-36"
          fill="currentColor"
        >
          <circle cx="103" cy="44" r="32" fill="white" opacity=".52" />
          <path
            opacity=".17"
            d="M0 112V97h14V84h10v8h9V73h9v14h14V63h6v-7h2v7h6v20h52V72h14V61h8v19h16v32Z"
          />
          <path
            opacity=".67"
            fillRule="evenodd"
            d="M56 112v-6h10V65h-3v-5h5v-9h5v-6h41v6h5v9h5v5h-3v41h10v6Zm24-6h27V84a13.5 15 0 0 0-27 0Zm-7-51v2h41v-2Z"
          />
        </svg>
        <div className="relative">
          <p className="font-medium">
            Delhi-NCR · {hi ? "वायु गुणवत्ता" : "Air quality"}
          </p>
          <h1 className="text-[28px] font-semibold tracking-tight">
            GRAP {hi ? "चरण" : "Stage"} {["", "I", "II", "III", "IV"][stage]}
          </h1>
          <p className="text-sm">
            {hi
              ? date(since, hi) + " से लागू"
              : "In force since " + date(since, hi)}
          </p>
          <a href={order_url} target="_blank" rel="noreferrer">
            {hi ? "आदेश" : "Order"} {order_no} <ArrowUpRight />
          </a>
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-1 bg-white/55 px-4 py-3 text-sm">
        <strong className="flex items-center gap-1">
          AQI {aqi.value} <Trend aria-label={trend} /> ·{" "}
          {hi && aqi.category === "Very Poor" ? "बहुत खराब" : aqi.category}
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
      {c.order_no} · {date(c.date, hi)} · {hi ? "पृ." : "p."} {c.page}
      <ArrowUpRight />
    </a>
  );
}
function Reply({ a }: { a: Answer }) {
  const hi = a.lang === "hi";
  const labels = {
    rules: hi ? "सत्यापित नियम" : "Verified rule",
    rag: hi ? "आधिकारिक आदेश से" : "From official order",
    declined: hi ? "पक्का नहीं — आदेश पढ़ें" : "Not sure — read the order",
  };
  return (
    <article lang={a.lang} data-mode={a.mode}>
      <strong className={"badge " + a.mode}>{labels[a.mode]}</strong>
      <p className="mt-2">{a.citations.length ? a.answer : labels.declined}</p>
      {a.citations.map((c, i) => (
        <Source key={i} c={c} hi={hi} />
      ))}
    </article>
  );
}
function Verdict({ r, hi }: { r: Result; hi: boolean }) {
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
  return (
    <article data-verdict={r.verdict} className={r.verdict}>
      <h2 className="flex gap-2 items-center">
        <Icon />
        {label}
      </h2>
      <p>
        GRAP {hi ? "चरण" : "Stage"} {r.stage} · {r.rule_id}
      </p>
      <p className="mt-2">{hi ? r.explanation_hi : r.explanation}</p>
      <Source c={r.citation} hi={hi} />
    </article>
  );
}
const questions = [
  "Can I drive my BS-IV diesel car today?",
  "Are schools online?",
  "Is construction allowed?",
  "क्या आज निर्माण कार्य की अनुमति है?",
];
function Preview({ vehicle, hi }: { vehicle: boolean; hi: boolean }) {
  const [answers, show] = useState<Answer[]>([]);
  const [results, list] = useState<Result[]>([]);
  useEffect(() => {
    const v: Vehicle = {
      vehicle_type: "goods",
      fuel: "diesel",
      bs_norm: "BS-III",
      district: "Delhi",
      essential_goods: false,
    };
    Promise.all([...questions, "Does GRAP apply in Bengaluru?"].map(ask)).then(
      show,
    );
    Promise.all([
      check({ ...v, vehicle_type: "car" }),
      check(v),
      check({ ...v, essential_goods: true }),
    ]).then(list);
  }, []);
  return vehicle
    ? results.map((r) => <Verdict key={r.verdict} r={r} hi={hi} />)
    : answers.map((a, i) => <Reply a={a} key={i} />);
}
function App() {
  const [lang, set] = useState<Lang>("en");
  const hi = lang === "hi";
  const [vehicle, select] = useState(false);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  return (
    <main className="mx-auto max-w-xl px-4 pb-6">
      <header className="flex items-center justify-between py-4">
        <div className="flex gap-2 items-center">
          <Wind className="logo" />
          <div className="leading-tight">
            <strong className="text-xl">Saans Saathi</strong>
            <div className="text-sm" lang="hi">
              साँस साथी
            </div>
          </div>
        </div>
        <div className="flex gap-1">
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
      {mock && (
        <p className="mb-2 text-sm text-center">
          {hi ? "नमूना डेटा · वास्तविक आदेश नहीं" : "Demo data · Sample orders only"}
        </p>
      )}
      <Banner hi={hi} />
      <nav className="my-4 grid grid-cols-[2fr_3fr]">
        <button aria-pressed={!vehicle} onClick={() => select(false)}>
          <MessageCircle />
          {hi ? "पूछें" : "Ask"}
        </button>
        <button aria-pressed={vehicle} onClick={() => select(true)}>
          <Car />
          {hi ? "वाहन जाँचें" : "Check my vehicle"}
        </button>
      </nav>
      {mock && <Preview vehicle={vehicle} hi={hi} />}
      <footer className="mt-6 text-center text-xs">
        {hi ? "यह कानूनी सलाह नहीं है। आधिकारिक CAQM आदेश मान्य हैं।" : disclaimer}
      </footer>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
