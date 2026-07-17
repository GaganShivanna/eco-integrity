import React from "react";
import {
  BarChart,
  CountUp,
  DonutChart,
  EmbeddingScatter,
  LineChart,
  useInView,
} from "./charts.jsx";

const Icon = ({ path }) => (
  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    {path}
  </svg>
);

const ICONS = {
  shield: <><path d="M12 3l7 4v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V7z" /><path d="M9 12l2 2 4-4" /></>,
  vision: <><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>,
  text: <><path d="M4 6h16M4 12h16M4 18h10" /></>,
  wave: <><path d="M3 12h2l2-6 4 14 3-9 2 4h5" /></>,
  bolt: <><path d="M13 2L4 14h7l-1 8 9-12h-7z" /></>,
  link: <><path d="M9 12a3 3 0 013-3h3a3 3 0 010 6h-1" /><path d="M15 12a3 3 0 01-3 3H9a3 3 0 010-6h1" /></>,
};

const FEATURES = [
  {
    icon: "vision",
    title: "Visual tower (KerasCV)",
    text: "A pretrained convolutional/ViT backbone distills every product photo into a dense visual fingerprint.",
  },
  {
    icon: "text",
    title: "Language tower (DeBERTa-v3)",
    text: "KerasNLP's DeBERTa-v3 reads the title and description to capture the listing's true semantic intent.",
  },
  {
    icon: "link",
    title: "Shared embedding space",
    text: "Both signals are projected into one vector space, so a single cosine similarity exposes image/text disagreement.",
  },
  {
    icon: "shield",
    title: "Fraud verdict",
    text: "Low cross-modal agreement instantly flags listings where the picture and the words don't match.",
  },
  {
    icon: "wave",
    title: "Audio accessibility",
    text: "Legitimate items get a context-aware alt-text caption, voiced by a local, open-source TTS engine.",
  },
  {
    icon: "bolt",
    title: "Streamed in real time",
    text: "FastAPI streams synthesized speech in async chunks to the browser for low-latency voice assistance.",
  },
];

const STEPS = [
  { n: "01", t: "Ingest", d: "Image + listing text arrive at the FastAPI endpoint." },
  { n: "02", t: "Encode", d: "The two towers embed each modality independently." },
  { n: "03", t: "Cross-reference", d: "Cosine similarity scores image/text agreement." },
  { n: "04", t: "Caption & speak", d: "Alt-text is generated and streamed as audio." },
];

function Reveal({ children, className = "", delay = 0 }) {
  const [ref, inView] = useInView({ threshold: 0.15 });
  return (
    <div
      ref={ref}
      className={`reveal ${inView ? "reveal--in" : ""} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}

// Small e-commerce product glyphs that rain down behind the hero.
const ITEM_ICONS = {
  bag: <><path d="M6 8h12l-1 11a1 1 0 01-1 1H8a1 1 0 01-1-1L6 8z" /><path d="M9 8V6a3 3 0 016 0v2" /></>,
  cart: <><circle cx="9" cy="20" r="1.4" /><circle cx="17" cy="20" r="1.4" /><path d="M3 4h2l2.5 12h10L20 8H6" /></>,
  wallet: <><rect x="3" y="6" width="18" height="13" rx="2" /><path d="M16 12h5" /><circle cx="16.5" cy="12.5" r="1" /></>,
  headphones: <><path d="M4 14v-1a8 8 0 0116 0v1" /><path d="M4 14h3v6H6a2 2 0 01-2-2v-4z" /><path d="M20 14h-3v6h1a2 2 0 002-2v-4z" /></>,
  camera: <><path d="M3 8h3l2-2h8l2 2h3v11H3z" /><circle cx="12" cy="13" r="3.2" /></>,
  shirt: <><path d="M8 4L4 7l2 3 2-1v10h8V9l2 1 2-3-4-3-2 2a2.5 2.5 0 01-4 0z" /></>,
  watch: <><rect x="8" y="8" width="8" height="8" rx="2" /><path d="M10.5 8l.5-3h2l.5 3M10.5 16l.5 3h2l.5-3" /></>,
  gift: <><rect x="4" y="10" width="16" height="10" rx="1" /><path d="M3 10h18M12 10v10" /><path d="M12 10S10 4 8 5s1 5 4 5zM12 10s2-6 4-5-1 5-4 5z" /></>,
  box: <><path d="M12 3l8 4v10l-8 4-8-4V7z" /><path d="M4 7l8 4 8-4M12 11v10" /></>,
  tag: <><path d="M20 13l-7 7-9-9V4h7z" /><circle cx="8" cy="8" r="1.3" /></>,
};
const ICON_KEYS = Object.keys(ITEM_ICONS);
const ICON_COLORS = [
  "#ff6b6b", "#ff922b", "#fcc419", "#51cf66", "#22b8cf",
  "#4dabf7", "#7c5cff", "#f06595", "#20c997", "#ffa94d",
];

function FallingObjects() {
  const items = React.useMemo(() => {
    const arr = [];
    for (let i = 0; i < 26; i++) {
      arr.push({
        key: ICON_KEYS[i % ICON_KEYS.length],
        color: ICON_COLORS[(i * 3) % ICON_COLORS.length],
        left: (i * 37 + 6) % 100,
        size: 22 + ((i * 13) % 26),
        dur: 10 + ((i * 7) % 13),
        delay: -((i * 5) % 22),
        opacity: 0.55 + ((i * 17) % 40) / 100,
        rot: (i % 2 ? 1 : -1) * (140 + ((i * 40) % 220)),
        drift: (i % 2 ? 1 : -1) * (12 + ((i * 9) % 34)),
        pulse: 2.4 + ((i * 7) % 5) * 0.5,
      });
    }
    return arr;
  }, []);

  return (
    <div className="falling" aria-hidden>
      {items.map((it, i) => (
        <span
          key={i}
          className="fall-item"
          style={{
            left: `${it.left}%`,
            opacity: it.opacity,
            animationDuration: `${it.dur}s`,
            animationDelay: `${it.delay}s`,
            filter: `drop-shadow(0 3px 6px ${it.color}55)`,
            "--rot": `${it.rot}deg`,
            "--drift": `${it.drift}px`,
          }}
        >
          <span className="fall-inner" style={{ animationDuration: `${it.pulse}s` }}>
            <svg
              viewBox="0 0 24 24"
              width={it.size}
              height={it.size}
              fill={`${it.color}26`}
              stroke={it.color}
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              {ITEM_ICONS[it.key]}
            </svg>
          </span>
        </span>
      ))}
    </div>
  );
}

// A live inspector that cycles between a verified listing and a caught fraud,
// animating the similarity gauge + verdict — the product idea, in motion.
const SCENES = [
  {
    label: "Red leather wallet",
    desc: "Handcrafted · six card slots",
    img: "linear-gradient(135deg,#e0483b,#7a1a14)",
    sim: 0.92,
    ok: true,
  },
  {
    label: "“Blue ceramic vase”",
    desc: "Listing text contradicts the photo",
    img: "linear-gradient(135deg,#e0483b,#7a1a14)",
    sim: 0.11,
    ok: false,
  },
];

function HeroScanner() {
  const [i, setI] = React.useState(0);
  React.useEffect(() => {
    const id = setInterval(() => setI((p) => (p + 1) % SCENES.length), 3800);
    return () => clearInterval(id);
  }, []);
  const s = SCENES[i];
  const size = 128;
  const stroke = 9;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const arc = s.sim * c;
  const color = s.ok ? "#3fb950" : "#ff7b72";

  return (
    <div className="scanner" aria-hidden>
      <span className="scanner__glow" />
      <div className={`scan-card ${s.ok ? "is-ok" : "is-bad"}`}>
        <div className="scan-card__img" style={{ background: s.img }}>
          <span className="scan-line" />
          <span className="chip-float chip-float--img">
            <Icon path={ICONS.vision} /> vision tower
          </span>
        </div>
        <div className="scan-card__meta">
          <div className="scan-card__title">{s.label}</div>
          <div className="scan-card__desc">{s.desc}</div>
          <span className="chip-float chip-float--txt">
            <Icon path={ICONS.text} /> language tower
          </span>
        </div>
      </div>

      <div className="gauge">
        <svg width={size} height={size}>
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,0.09)" strokeWidth={stroke} />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={color}
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={`${arc} ${c - arc}`}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
            style={{ transition: "stroke-dasharray .9s cubic-bezier(.4,0,.2,1), stroke .4s" }}
          />
        </svg>
        <div className="gauge__center">
          <div className="gauge__val" style={{ color }}>
            {s.sim.toFixed(2)}
          </div>
          <div className="gauge__lbl">similarity</div>
        </div>
      </div>

      <div className={`verdict ${s.ok ? "verdict--ok" : "verdict--bad"}`}>
        {s.ok ? "Match · listing verified" : "Mismatch · fraud flagged"}
      </div>
    </div>
  );
}

export default function Landing({ onLaunch, health }) {
  return (
    <div className="landing">
      {/* HERO */}
      <section className="hero">
        <div className="hero__bg" aria-hidden>
          <span className="aurora" />
          <FallingObjects />
        </div>

        <div className="hero__grid">
        <div className="hero__inner">
          <span className="eyebrow">Multimodal platform integrity</span>
          <h1 className="hero__title">
            Spot the listing
            <br />
            that's <span className="grad-text">lying</span><span className="caret" />
          </h1>
          <p className="hero__sub">
            Eco-Integrity reads a product's <em>photo</em> and its <em>words</em> with two neural
            towers, then flags listings where they don't agree — and voices honest ones aloud as
            audio descriptions for shoppers who can't see them.
          </p>
          <div className="hero__cta">
            <button className="btn btn--primary" onClick={onLaunch}>
              Launch live demo
            </button>
            <a className="btn btn--ghost" href="#how">
              See how it works →
            </a>
          </div>
          <div className="hero__meta">
            <span className="tech">TensorFlow&nbsp;3</span>
            <span className="tech">KerasCV</span>
            <span className="tech">DeBERTa-v3</span>
            <span className="tech">FastAPI</span>
            {health && (
              <span className="hero__status">
                <span className="dot dot--live" /> backend online · <code>{health.model_backend}</code>
              </span>
            )}
          </div>
        </div>

        <Reveal className="hero__viz" delay={120}>
          <HeroScanner />
        </Reveal>
        </div>
      </section>

      {/* STAT STRIP */}
      <section className="stats">
        {[
          { v: 96.4, s: "%", l: "Detection precision", d: 1 },
          { v: 280, s: "ms", l: "End-to-end latency", pre: "<" },
          { v: 2, s: "", l: "Modalities fused" },
          { v: 100, s: "%", l: "Local & offline TTS" },
        ].map((x) => (
          <div className="stat" key={x.l}>
            <div className="stat__v">
              {x.pre || ""}
              <CountUp end={x.v} decimals={x.d || 0} suffix={x.s} />
            </div>
            <div className="stat__l">{x.l}</div>
          </div>
        ))}
      </section>

      {/* FEATURES */}
      <section className="section" id="features">
        <Reveal>
          <h2 className="section__title">One model, two missions</h2>
          <p className="section__sub">
            Platform integrity and accessibility, powered by the same shared representation.
          </p>
        </Reveal>
        <div className="feature-grid">
          {FEATURES.map((f, i) => (
            <Reveal key={f.title} delay={i * 80} className="feature">
              <div className="feature__icon">
                <Icon path={ICONS[f.icon]} />
              </div>
              <h3>{f.title}</h3>
              <p>{f.text}</p>
            </Reveal>
          ))}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="section section--alt" id="how">
        <Reveal>
          <h2 className="section__title">How the dual-tower works</h2>
          <p className="section__sub">
            Matching pairs land close together in the shared space; mismatches drift apart.
          </p>
        </Reveal>
        <div className="how-grid">
          <Reveal className="how-steps">
            {STEPS.map((s) => (
              <div className="step" key={s.n}>
                <span className="step__n">{s.n}</span>
                <div>
                  <h4>{s.t}</h4>
                  <p>{s.d}</p>
                </div>
              </div>
            ))}
          </Reveal>
          <Reveal className="glass how-viz" delay={150}>
            <h4 className="how-viz__title">Shared embedding space</h4>
            <EmbeddingScatter />
            <p className="how-viz__cap">
              Green links = consistent listing · red dashed = flagged mismatch
            </p>
          </Reveal>
        </div>
      </section>

      {/* METRICS DASHBOARD */}
      <section className="section" id="metrics">
        <Reveal>
          <h2 className="section__title">Benchmark dashboard</h2>
          <p className="section__sub">Illustrative targets for the production model.</p>
        </Reveal>
        <div className="dash-grid">
          <Reveal className="glass dash-card">
            <h4>Detection quality</h4>
            <BarChart
              data={[
                { label: "Precision", value: 96.4, max: 100, display: "96.4%", color: "linear-gradient(90deg,#2f81f7,#56a3ff)" },
                { label: "Recall", value: 94.1, max: 100, display: "94.1%", color: "linear-gradient(90deg,#7c5cff,#a78bfa)" },
                { label: "F1 score", value: 95.2, max: 100, display: "95.2%", color: "linear-gradient(90deg,#2ea043,#3fb950)" },
                { label: "ROC AUC", value: 98.0, max: 100, display: "0.98", color: "linear-gradient(90deg,#1f9b8e,#2dd4bf)" },
              ]}
            />
          </Reveal>

          <Reveal className="glass dash-card" delay={120}>
            <h4>Verdict distribution</h4>
            <DonutChart
              centerLabel="100k"
              centerSub="listings"
              segments={[
                { label: "Legitimate", value: 82, color: "#2ea043" },
                { label: "Suspicious", value: 11, color: "#d29922" },
                { label: "Fraudulent", value: 7, color: "#f85149" },
              ]}
            />
          </Reveal>

          <Reveal className="glass dash-card" delay={240}>
            <h4>Streaming latency (ms)</h4>
            <LineChart
              values={[420, 360, 310, 295, 285, 280, 276]}
              labels={["1", "5", "10", "25", "50", "75", "100"]}
              color="#7c5cff"
            />
            <p className="dash-card__cap">First-audio latency vs. concurrent requests</p>
          </Reveal>
        </div>
      </section>

      {/* EXAMPLES */}
      <section className="section section--alt" id="examples">
        <Reveal>
          <h2 className="section__title">See it in action</h2>
          <p className="section__sub">
            The same photo, two captions — only one matches the picture.
          </p>
        </Reveal>
        <div className="examples">
          <Reveal className="example">
            <div className="example__img" style={{ background: "linear-gradient(135deg,#b3261e,#7a1a14)" }}>
              <span>red wallet</span>
            </div>
            <div className="example__body">
              <p className="example__listing">“Red leather wallet with six card slots”</p>
              <div className="badge badge--ok">Legitimate · 0.90 similarity</div>
              <p className="example__cap">
                🔊 “A red product: red leather wallet. The photo has a dark, vivid appearance…”
              </p>
            </div>
          </Reveal>

          <Reveal className="example" delay={140}>
            <div className="example__img" style={{ background: "linear-gradient(135deg,#b3261e,#7a1a14)" }}>
              <span>red wallet</span>
            </div>
            <div className="example__body">
              <p className="example__listing">“Blue ceramic vase, perfect for flowers”</p>
              <div className="badge badge--bad">Fraudulent · 0.10 similarity</div>
              <p className="example__cap">
                ⚠ Image is red, text claims blue vase — image/text mismatch detected.
              </p>
            </div>
          </Reveal>
        </div>
      </section>

      {/* ACCESSIBILITY */}
      <section className="section accessibility">
        <Reveal className="acc-grid">
          <div>
            <h2 className="section__title section__title--left">Accessibility, streamed live</h2>
            <p className="acc-text">
              Every legitimate listing becomes an audio description. A local, open-source TTS
              engine renders the caption sentence-by-sentence, and FastAPI streams the audio
              to the browser in asynchronous chunks — so visually impaired shoppers hear the
              product almost instantly, with no cloud dependency.
            </p>
            <ul className="acc-list">
              <li><Icon path={ICONS.wave} /> Sentence-level progressive synthesis</li>
              <li><Icon path={ICONS.bolt} /> Chunked <code>audio/wav</code> over HTTP</li>
              <li><Icon path={ICONS.shield} /> 100% offline — espeak / say / pyttsx3</li>
            </ul>
          </div>
          <div className="glass waveform">
            {Array.from({ length: 40 }).map((_, i) => (
              <span key={i} style={{ animationDelay: `${i * 60}ms` }} />
            ))}
          </div>
        </Reveal>
      </section>

      {/* CTA */}
      <section className="cta-band">
        <Reveal className="glass cta-inner">
          <h2>Ready to inspect a listing?</h2>
          <p>Run the full pipeline — fraud verdict, caption and streamed audio — in your browser.</p>
          <button className="btn btn--primary btn--lg" onClick={onLaunch}>
            Launch live demo
          </button>
        </Reveal>
      </section>

      <footer className="landing-footer">
        <div>
          <strong>Eco-Integrity</strong> · Multimodal fraud detection & audio accessibility
        </div>
        <div className="muted">
          TensorFlow 3 · KerasCV · KerasNLP (DeBERTa-v3) · FastAPI · React. Dashboard figures
          are illustrative.
        </div>
      </footer>
    </div>
  );
}
