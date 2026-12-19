import { createPortal } from "react-dom";
import { Fragment, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Copy,
  Pencil,
  Send,
  ThumbsUp,
  ThumbsDown,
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
  type Field,
} from "./api";
import "@fontsource/mukta/400.css";
import "@fontsource/mukta/600.css";
import "@fontsource/tiro-devanagari-hindi/400.css";
import "./style.css";

function date(value: string, hi: boolean) {
  return new Date(value + "T00:00:00")
    .toLocaleDateString(hi ? "hi-IN" : "en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    })
    .replaceAll(" ", "\u00a0"); // a date never breaks across lines
}

/** Delhi time on every device, so a stale reading cannot look fresh in another time zone. */
function clock(value: string, hi: boolean) {
  return (
    new Date(value).toLocaleString(hi ? "hi-IN" : "en-IN", {
      day: "numeric",
      month: "short",
      hour: "numeric",
      minute: "2-digit",
      timeZone: "Asia/Kolkata",
    }) + " IST"
  ).replace(/\s/g, "\u00a0");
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
  const title = hi ? "GRAP क्या है?" : "What is GRAP?";
  const body = hi ? (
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
  );
  // after the first visit the note stays on the desktop notice board only (hidden below 1024px in CSS)
  if (!first)
    return (
      <section className="about">
        <h2>{title}</h2>
        {body}
      </section>
    );
  return (
    <details open className="about">
      <summary>{title}</summary>
      {body}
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
    <p role="status" className="network">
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
/** "No.120017/27/GRAP/2021/CAQM-1675DT" -> "CAQM-1675 DT"; "Direction No. 104 (F. No. ...)" -> "Direction No. 104" */
const shortRef = (no: string) =>
  no
    .replace(/^.*\/(?=CAQM-\d)/, "")
    .replace(/^(CAQM-\d+)(?=[A-Z])/, "$1 ")
    .replace(/ \(.*\)$/, "");
function OrderRef({ no, url, hi }: { no: string; url: string; hi: boolean }) {
  const [open, toggle] = useState(false);
  return (
    <div className="order">
      <button
        className="ref"
        title={no}
        aria-expanded={open}
        onClick={() => toggle(!open)}
      >
        {shortRef(no)}
      </button>
      <a href={url} target="_blank" rel="noreferrer" title={no}>
        {hi ? "आदेश पढ़ें" : "Read order"} <ArrowUpRight />
      </a>
      {open && (
        <span className="full" role="status">
          {no}
        </span>
      )}
    </div>
  );
}
const STALE_MINUTES = 120;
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
      <section aria-busy="true" role="status" className="banner skeleton">
        <span className="sr-only">
          {hi ? "स्थिति लोड हो रही है" : "Loading status"}
        </span>
        <div />
        <div />
      </section>
    );
  const { stage, since, order_no, order_url, latest_order_date, aqi, trend } =
    data;
  const Trend = {
    rising: TrendingUp,
    falling: TrendingDown,
    steady: MoveRight,
  }[trend];
  const mins = Math.max(
    0,
    Math.floor((now - Date.parse(aqi?.updated_at ?? "")) / 60000),
  );
  return (
    <section className={"banner stage" + stage}>
      {/* signature: the page hazes over as AQI climbs, 0 at 100 and full at 400 */}
      {createPortal(
        <div
          className="haze"
          aria-hidden="true"
          style={{
            opacity:
              0.08 * Math.min(1, Math.max(0, ((aqi?.value ?? 0) - 100) / 300)),
          }}
        />,
        document.body,
      )}
      <div className="notice">
        <h1 className="stamp">
          <span>GRAP {hi ? "चरण" : "Stage"}</span> <b>{roman[stage]}</b>
        </h1>
        <div className="stage-copy">
          <p className="place">
            Delhi-NCR {mock && <span>{hi ? "नमूना डेटा" : "Demo data"}</span>}
          </p>
          <p>
            {hi
              ? date(since, hi) +
                " से लागू · नवीनतम आदेश " +
                date(latest_order_date, hi)
              : "In force since " +
                date(since, hi) +
                " · latest order " +
                date(latest_order_date, hi)}
          </p>
          <OrderRef no={order_no} url={order_url} hi={hi} />
        </div>
      </div>
      <ol className="ladder" aria-label={hi ? "GRAP के चरण" : "GRAP stages"}>
        {[1, 2, 3, 4].map((n) => (
          <li
            key={n}
            data-on={n <= stage}
            aria-current={n === stage ? "step" : undefined}
          >
            {roman[n]}
            {n === stage && <small>{hi ? "आज" : "Today"}</small>}
          </li>
        ))}
      </ol>
      {aqi ? (
        <div className="reading">
          <strong>
            AQI <b>{aqi.value}</b> <Trend aria-label={trend} />
          </strong>
          <span className="aqi" data-category={aqi.category}>
            {hi ? (categories[aqi.category] ?? aqi.category) : aqi.category}
          </span>
          <span className="when">
            {mins > STALE_MINUTES
              ? (hi ? "CPCB का डेटा: " : "Data from CPCB as of ") +
                clock(aqi.updated_at, hi)
              : hi
                ? mins + " मिनट पहले अपडेट"
                : "Updated " + mins + " min ago"}
          </span>
          <div className="scale" aria-hidden="true">
            {[50, 100, 200, 300, 400, 500].map((to) => (
              <span key={to} data-to={to} />
            ))}
            <i style={{ left: Math.min(aqi.value, 500) / 5 + "%" }} />
          </div>
        </div>
      ) : (
        <div className="reading">
          <span>
            {hi
              ? "AQI उपलब्ध नहीं — चरण CAQM के आदेश से तय होता है"
              : "AQI unavailable — the stage is set by the CAQM order"}
          </span>
        </div>
      )}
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
      title={c.order_no + " · " + c.title}
    >
      {shortRef(c.order_no)} · {date(c.date, hi)} · {hi ? "पृ." : "p."}
      {c.page} <ArrowUpRight />
    </a>
  );
}

const ruleText = /\s*(Rule text|नियम का मूल पाठ \(अंग्रेज़ी\)):\s*$/;
/**
 * The backend keeps a quote of 20+ characters only when it is word for word in the order
 * (backend/src/ask/postcheck.py), so those spans, and nothing else, are set as excerpts.
 */
function Excerpt({ a, hi }: { a: Answer; hi: boolean }) {
  const parts = a.answer
    // like pairs with like: a clause in "..." may hold its own “Hybrid”. Two groups, so every third part is prose.
    .split(/"([^"]{20,})"|“([^”]{20,})”/)
    .map((text = "", i) => ({
      text: text.replace(/\s*•\s*/g, "\n• ").trim(), // the order's bullets, one per line
      quote: i % 3 > 0,
    }))
    .filter((p) => /[\p{L}\p{N}]/u.test(p.text));
  // the citation is the footnote of the last quote; with no quote it closes the answer
  const last = parts.map((p) => p.quote).lastIndexOf(true);
  const sources = a.citations.map((c, i) => <Source key={i} c={c} hi={hi} />);
  return (
    <>
      {parts.map((p, i) => (
        <Fragment key={i}>
          {p.quote ? (
            <Clause text={p.text} hi={hi} />
          ) : (
            <p>{p.text.replace(ruleText, "")}</p>
          )}
          {i === last && sources}
        </Fragment>
      ))}
      {last < 0 && sources}
    </>
  );
}

/** A clause over 6 lines is clamped in CSS only: the full text is always in the page. */
function Clause({ text, hi }: { text: string; hi: boolean }) {
  const ref = useRef<HTMLQuoteElement>(null);
  const [long, setLong] = useState(false);
  const [open, toggle] = useState(false);
  useEffect(() => {
    if (open) return;
    const el = ref.current!;
    // also fires when a hidden tab is shown or the window is resized
    const observer = new ResizeObserver(() =>
      setLong(el.scrollHeight > el.clientHeight + 1),
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [open]);
  return (
    <>
      <blockquote ref={ref} lang="en" className={open ? "" : "clamp"}>
        “{text}”
      </blockquote>
      {long && (
        <button
          className="toggle unfold"
          aria-expanded={open}
          onClick={() => toggle(!open)}
        >
          {open
            ? hi
              ? "कम दिखाएँ"
              : "Show less"
            : hi
              ? "पूरा खंड देखें"
              : "Show full clause"}
        </button>
      )}
    </>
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
    declined: a.citations.length
      ? hi
        ? "पक्का नहीं — आदेश पढ़ें"
        : "Not sure — read the order"
      : hi
        ? "आदेशों में जवाब नहीं"
        : "Not in the orders",
  };
  return (
    <article lang={a.lang} data-mode={a.mode} data-answer-id={a.answer_id}>
      <strong className="badge">{labels[a.mode]}</strong>
      <Excerpt a={a} hi={hi} />
      <div className="feedback">
        <span role="status">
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
  const { reason, quote, tail } = layout(r, hi);
  const advisories = r.advisories
    .map((a) => (hi ? a.text_hi : a.text_en)?.trim())
    .filter(Boolean); // never an empty bullet, and the count matches the list
  const explanation = romanize(hi ? r.explanation_hi : r.explanation);
  const from = roman[Number(r.rule_id.match(/^S([1-4])/)?.[1])];
  const rule = from && (
    <details className="more">
      <summary>{hi ? "नियम विवरण" : "Rule details"}</summary>
      <p>
        {hi
          ? `नियम ${r.rule_id} · चरण ${from} से लागू`
          : `Rule ${r.rule_id} · applies from Stage ${from}`}
      </p>
    </details>
  );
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
      <p className="issued">
        GRAP {hi ? "चरण" : "Stage"} {roman[r.stage]}
      </p>
      <h2>
        <Icon />
        {r.verdict === "check_exemptions" ? (hi ? "जाँचें" : "CHECK") : label}
      </h2>
      <p className="reason">{reason}</p>
      {quote ? (
        <details className="more">
          <summary>{hi ? "नियम पढ़ें" : "Read the rule"}</summary>
          <blockquote lang="en">“{quote}”</blockquote>
          {tail.map((s, n) => (
            <p key={n}>{s}</p>
          ))}
          {rule}
        </details>
      ) : (
        rule
      )}
      {r.outlook.length > 0 && <Rises r={r} hi={hi} />}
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
      <button onClick={share} className="share">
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
/**
 * Split an explanation into a one-line reason, the quoted clause and the clause's own sentences.
 * Backend order (backend/src/vehicle/app.py): "<verdict>. [rewording] [Exemption: ...] Rule text: “clause” [conditions]"
 * or, for a later stage, "<verdict>. If Stage N is invoked: “clause” [rewording] [Exemption: ...]".
 */
function layout(r: Result, hi: boolean) {
  const [lead, quote = "", rest = ""] = (
    hi ? r.explanation_hi : r.explanation
  ).split(/“([^”]+)”/);
  if (!quote) return { reason: romanize(lead.trim()), quote, tail: [] };
  const intro = lead.replace(ruleText, "").trim();
  const later = intro.endsWith(":");
  // `later` is only ever a ban, so the lead-in to the folded clause becomes a whole sentence
  const reason = later
    ? intro
        .replace(/If (Stage \d) is invoked:$/, "Not allowed if $1 is invoked.")
        .replace(/यदि (चरण \d) लागू होता है:$/, "$1 लागू होने पर अनुमति नहीं होगी।")
    : (intro.match(/^.+?[.।](?=\s|$)/)?.[0] ?? intro);
  // the English rewording only repeats the English quote; the Hindi one translates it, so it stays
  const before = intro.slice(reason.length);
  const from = (text: string) => {
    const at = text.indexOf("Exemption:");
    return at < 0 ? "" : text.slice(at);
  };
  const notes = hi
    ? before + " " + rest
    : from(before) + " " + ((later && from(rest)) || rest);
  // the clause is English in both languages, so decide repetition from the English exemption
  const exemption = r.explanation.match(/Exemption: (.+?\.)(?=\s|$)/)?.[1];
  const repeated = !!exemption && quote.includes(exemption);
  return {
    reason: romanize(reason),
    quote,
    tail: notes
      .split(/(?<=[.।])\s+/)
      .map((s) => s.trim())
      .filter((s) => s && !(repeated && /^(Exemption:|छूट:)/.test(s)))
      .map(romanize),
  };
}
const verdictIcon = {
  allowed: CircleCheck,
  not_allowed: Ban,
  check_exemptions: TriangleAlert,
};
function Rises({ r, hi }: { r: Result; hi: boolean }) {
  const word = {
    allowed: hi ? "अनुमति" : "Allowed",
    not_allowed: hi ? "अनुमति नहीं" : "Not allowed",
    check_exemptions: hi ? "जाँचें" : "Check",
  };
  const step = (stage: number, verdict: Result["verdict"]) => {
    const Icon = verdictIcon[verdict];
    return (
      <>
        <span>
          {hi ? "चरण" : "Stage"} {roman[stage]}
        </span>
        <b>
          <Icon /> {word[verdict]}
        </b>
      </>
    );
  };
  return (
    <div className={"rises stage" + r.stage}>
      <h3>{hi ? "GRAP बढ़ने पर" : "If GRAP rises"}</h3>
      <ul className="ladder">
        <li data-on="true" aria-current="step">
          <span className="chip">
            {step(r.stage, r.verdict)}
            <small>{hi ? "आज" : "Today"}</small>
          </span>
        </li>
        {r.outlook.map((o) => {
          const body = step(o.stage, o.verdict);
          // only a restriction needs its page; "allowed" has no clause to point at
          return (
            <li key={o.stage}>
              {o.verdict === "not_allowed" ? (
                <a
                  className="chip"
                  data-outlook={o.verdict}
                  data-page={o.citation.page}
                  href={o.citation.url + "#page=" + o.citation.page}
                  target="_blank"
                  rel="noreferrer"
                  title={o.citation.order_no}
                >
                  {body}
                  <small>
                    {hi ? "पृ." : "p."}
                    {o.citation.page} <ArrowUpRight />
                  </small>
                </a>
              ) : (
                <span className="chip" data-outlook={o.verdict}>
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
    <ol className="questions">
      {questions.map((q, i) => (
        <li key={q}>
          <button
            className="suggestion"
            lang={i === 3 ? "hi" : "en"}
            disabled={!!pending}
            onClick={() => send(q)}
          >
            <span aria-hidden="true">{"0" + (i + 1)}</span>
            {q}
          </button>
        </li>
      ))}
    </ol>
  );
  const placeholder = hi ? "GRAP के बारे में पूछें" : "Ask about GRAP rules";
  return (
    <>
      {!started && (
        <>
          <h2>{hi ? "आज क्या अनुमति है?" : "What’s allowed today?"}</h2>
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
            <article role="status" className="pending">
              {hi ? "आदेश देख रहे हैं…" : "Checking the order…"}
              <div />
              <div />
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
                  className="toggle"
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
              onSubmit={(e) => {
                e.preventDefault();
                send(input.trim());
              }}
            >
              <input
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
const fieldLabels: Record<Field, string[]> = {
  goods_class: ["Truck size", "ट्रक का आकार"],
  registered_in: ["Registered in", "पंजीकरण"],
  interstate_bus: ["Inter-city / inter-state bus", "अंतर-शहर / अंतर-राज्य बस"],
};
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
  const [missing, setMissing] = useState<Field[]>([]);
  const [busy, wait] = useState(false);
  const [error, fail] = useState(false);
  const i = hi ? 1 : 0;
  async function submit() {
    wait(true);
    fail(false);
    try {
      const r = await check(request(v));
      if (!r.citation?.url) throw Error("Missing citation");
      setMissing(r.missing_fields);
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
        <div className="holder">
          <p>{summary}</p>
          <button onClick={() => show(undefined)}>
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
              k === "vehicle_type" || k === "district" ? "col-span-2" : ""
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
            <label key={k}>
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
              missing.map((f) => fieldLabels[f][i]).join(hi ? " और " : " and ")}
          </p>
        )}
        <button className="primary col-span-2 min-h-12">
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
      <header>
        <div className="masthead">
          <strong>Saans Saathi</strong>
          <span lang="hi">साँस साथी</span>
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
        <Explainer hi={hi} />
      </aside>
      <div className="workspace">
        <nav>
          <button aria-pressed={!vehicle} onClick={() => select(false)}>
            {hi ? "पूछें" : "Ask"}
          </button>
          <button aria-pressed={vehicle} onClick={() => select(true)}>
            {hi ? "वाहन जाँचें" : "Check my vehicle"}
          </button>
        </nav>
        <div hidden={vehicle}>
          <Chat hi={hi} active={!vehicle} />
        </div>
        <div hidden={!vehicle}>
          <VehicleCheck hi={hi} />
        </div>
        <footer>
          {hi ? "यह कानूनी सलाह नहीं है। आधिकारिक CAQM आदेश मान्य हैं।" : disclaimer}
        </footer>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
