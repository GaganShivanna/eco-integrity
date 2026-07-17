import React, { useEffect, useRef, useState } from "react";

// Reveal a node once it scrolls into view (used to trigger entrance animations).
export function useInView(options = { threshold: 0.25 }) {
  const ref = useRef(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setInView(true);
        obs.disconnect();
      }
    }, options);
    obs.observe(el);
    return () => obs.disconnect();
  }, []);
  return [ref, inView];
}

const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);

// Count a number up from 0 when it enters the viewport.
export function CountUp({ end, duration = 1600, decimals = 0, prefix = "", suffix = "" }) {
  const [ref, inView] = useInView();
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (!inView) return;
    let raf;
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      setValue(end * easeOutCubic(p));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, end, duration]);
  return (
    <span ref={ref}>
      {prefix}
      {value.toFixed(decimals)}
      {suffix}
    </span>
  );
}

// Animated horizontal bars.
export function BarChart({ data }) {
  const [ref, inView] = useInView();
  return (
    <div className="bars" ref={ref}>
      {data.map((d, i) => (
        <div className="bar-row" key={d.label}>
          <span className="bar-label">{d.label}</span>
          <div className="bar-track">
            <div
              className="bar-fill"
              style={{
                width: inView ? `${(d.value / d.max) * 100}%` : "0%",
                background: d.color,
                transitionDelay: `${i * 120}ms`,
              }}
            />
          </div>
          <span className="bar-val">{d.display ?? d.value}</span>
        </div>
      ))}
    </div>
  );
}

// SVG donut with animated arcs and a center label.
export function DonutChart({ segments, size = 200, stroke = 26, centerLabel, centerSub }) {
  const [ref, inView] = useInView();
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const total = segments.reduce((s, x) => s + x.value, 0) || 1;
  let acc = 0;
  return (
    <div className="donut-wrap">
      <svg ref={ref} width={size} height={size} className="donut">
        <g transform={`rotate(-90 ${size / 2} ${size / 2})`}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke="rgba(17,26,46,0.08)"
            strokeWidth={stroke}
          />
          {segments.map((s, i) => {
            const frac = s.value / total;
            const len = inView ? frac * c : 0;
            const dashoffset = -acc * c;
            acc += inView ? frac : 0;
            return (
              <circle
                key={i}
                cx={size / 2}
                cy={size / 2}
                r={r}
                fill="none"
                stroke={s.color}
                strokeWidth={stroke}
                strokeLinecap="round"
                strokeDasharray={`${len} ${c - len}`}
                strokeDashoffset={dashoffset}
                style={{ transition: "stroke-dasharray 1.1s cubic-bezier(.4,0,.2,1)" }}
              />
            );
          })}
        </g>
        {centerLabel && (
          <text x="50%" y="47%" textAnchor="middle" className="donut-center">
            {centerLabel}
          </text>
        )}
        {centerSub && (
          <text x="50%" y="60%" textAnchor="middle" className="donut-sub">
            {centerSub}
          </text>
        )}
      </svg>
      <ul className="legend">
        {segments.map((s) => (
          <li key={s.label}>
            <span className="dot" style={{ background: s.color }} />
            {s.label} <strong>{s.value}%</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}

// SVG area + line chart with a draw-on animation.
export function LineChart({ values, labels, height = 160, color = "#2f81f7" }) {
  const [ref, inView] = useInView();
  const w = 320;
  const max = Math.max(...values) * 1.15;
  const min = Math.min(...values) * 0.85;
  const step = w / (values.length - 1);
  const pts = values.map((v, i) => [
    i * step,
    height - ((v - min) / (max - min)) * (height - 24) - 12,
  ]);
  const line = pts.map((p) => p.join(",")).join(" ");
  const area = `0,${height} ${line} ${w},${height}`;
  const id = React.useId();
  return (
    <svg ref={ref} viewBox={`0 0 ${w} ${height + 22}`} className="linechart">
      <defs>
        <linearGradient id={`grad-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.45" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon
        points={area}
        fill={`url(#grad-${id})`}
        style={{ opacity: inView ? 1 : 0, transition: "opacity 1.2s ease 0.3s" }}
      />
      <polyline
        points={line}
        fill="none"
        stroke={color}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{
          strokeDasharray: 1000,
          strokeDashoffset: inView ? 0 : 1000,
          transition: "stroke-dashoffset 1.6s ease",
        }}
      />
      {pts.map((p, i) => (
        <circle
          key={i}
          cx={p[0]}
          cy={p[1]}
          r="3"
          fill="#0d1117"
          stroke={color}
          strokeWidth="2"
          style={{ opacity: inView ? 1 : 0, transition: `opacity .4s ease ${0.8 + i * 0.1}s` }}
        />
      ))}
      {labels &&
        labels.map((l, i) => (
          <text key={l} x={i * step} y={height + 16} className="axis-label" textAnchor="middle">
            {l}
          </text>
        ))}
    </svg>
  );
}

// Stylised view of the shared embedding space: matching image↔text pairs sit close
// together; a mismatched (fraudulent) pair is pushed far apart.
export function EmbeddingScatter() {
  const [ref, inView] = useInView();
  const pairs = [
    { img: [60, 70], txt: [78, 86], ok: true },
    { img: [120, 50], txt: [138, 66], ok: true },
    { img: [200, 110], txt: [216, 124], ok: true },
    { img: [250, 60], txt: [268, 78], ok: true },
    { img: [95, 150], txt: [110, 168], ok: true },
    { img: [70, 210], txt: [250, 200], ok: false }, // mismatch → far apart
  ];
  return (
    <svg ref={ref} viewBox="0 0 320 240" className={`scatter ${inView ? "in" : ""}`}>
      <rect x="0" y="0" width="320" height="240" fill="url(#scatterbg)" rx="14" />
      <defs>
        <radialGradient id="scatterbg" cx="50%" cy="40%" r="80%">
          <stop offset="0%" stopColor="rgba(47,129,247,0.10)" />
          <stop offset="100%" stopColor="rgba(0,0,0,0)" />
        </radialGradient>
      </defs>
      {pairs.map((p, i) => (
        <g key={i} className="pair" style={{ animationDelay: `${i * 0.15}s` }}>
          <line
            x1={p.img[0]}
            y1={p.img[1]}
            x2={p.txt[0]}
            y2={p.txt[1]}
            stroke={p.ok ? "rgba(46,160,67,0.8)" : "rgba(248,81,73,0.9)"}
            strokeWidth={p.ok ? 1.5 : 2}
            strokeDasharray={p.ok ? "0" : "4 3"}
          />
          <circle cx={p.img[0]} cy={p.img[1]} r="6" className="node node--img" />
          <circle cx={p.txt[0]} cy={p.txt[1]} r="6" className="node node--txt" />
          {!p.ok && (
            <text x={(p.img[0] + p.txt[0]) / 2} y={(p.img[1] + p.txt[1]) / 2 - 6} className="mismatch-tag">
              mismatch
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}
