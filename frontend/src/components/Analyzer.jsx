import React, { useRef, useState } from "react";
import { analyzeListing, ttsStreamUrl } from "../api.js";

const VERDICT_META = {
  legitimate: { label: "Legitimate", className: "badge badge--ok" },
  suspicious: { label: "Suspicious", className: "badge badge--warn" },
  fraudulent: { label: "Fraudulent", className: "badge badge--bad" },
};

const SAMPLES = [
  {
    name: "Genuine match",
    title: "Red leather wallet",
    description: "A handcrafted red leather wallet with six card slots.",
  },
  {
    name: "Try a fraud",
    title: "Blue ceramic vase",
    description: "A glossy blue ceramic vase, perfect for fresh flowers.",
  },
];

export default function Analyzer() {
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState(null);
  const [title, setTitle] = useState("Red leather wallet");
  const [description, setDescription] = useState(
    "A handcrafted red leather wallet with six card slots."
  );
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const audioRef = useRef(null);

  function onPickImage(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setImage(file);
    setPreview(URL.createObjectURL(file));
    setResult(null);
  }

  async function onAnalyze(e) {
    e.preventDefault();
    if (!image) {
      setError("Please choose a product image first.");
      return;
    }
    setError(null);
    setLoading(true);
    setResult(null);
    try {
      setResult(await analyzeListing({ image, title, description }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function playCaption() {
    if (!result || !audioRef.current) return;
    audioRef.current.src = ttsStreamUrl(result.caption);
    audioRef.current.play().catch(() => {});
  }

  const verdict = result ? VERDICT_META[result.verdict] : null;

  return (
    <section className="analyzer" id="demo">
      <div className="analyzer__head">
        <h2>Live demo</h2>
        <p className="muted">
          Upload a product photo and its listing text. The dual-tower model cross-checks
          them, then narrates the accessibility caption aloud.
        </p>
      </div>

      <div className="grid">
        <form className="card" onSubmit={onAnalyze}>
          <h3>Product listing</h3>

          <label className="dropzone">
            {preview ? (
              <img src={preview} alt="product preview" className="preview" />
            ) : (
              <span>Click to choose a product image</span>
            )}
            <input type="file" accept="image/*" onChange={onPickImage} hidden />
          </label>

          <label className="field">
            <span>Title</span>
            <input value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>

          <label className="field">
            <span>Description</span>
            <textarea
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>

          <div className="sample-row">
            {SAMPLES.map((s) => (
              <button
                type="button"
                key={s.name}
                className="chip"
                onClick={() => {
                  setTitle(s.title);
                  setDescription(s.description);
                }}
              >
                {s.name}
              </button>
            ))}
          </div>

          <button className="primary" disabled={loading}>
            {loading ? "Analyzing…" : "Analyze listing"}
          </button>
          {error && <p className="error">{error}</p>}
        </form>

        <section className="card">
          <h3>Result</h3>
          {!result && <p className="muted">Run an analysis to see the verdict.</p>}

          {result && (
            <div className="result">
              <div className={verdict.className}>{verdict.label}</div>

              <div className="metrics">
                <Metric
                  label="Fraud score"
                  value={result.fraud_score.toFixed(2)}
                  danger={result.fraud_score > 0.5}
                />
                <Metric label="Img↔Text similarity" value={result.similarity.toFixed(2)} />
              </div>

              <p className="explanation">{result.explanation}</p>

              <div className="caption-block">
                <h4>Accessibility caption</h4>
                <p className="caption">{result.caption}</p>
                <button type="button" className="secondary" onClick={playCaption}>
                  ▶ Play audio description
                </button>
                <audio ref={audioRef} controls className="audio" />
              </div>
            </div>
          )}
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, danger }) {
  return (
    <div className="metric">
      <span className="metric__label">{label}</span>
      <span className={`metric__value ${danger ? "metric__value--danger" : ""}`}>
        {value}
      </span>
    </div>
  );
}
