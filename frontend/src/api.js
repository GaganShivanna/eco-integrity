// Thin client for the Eco-Integrity backend.

export async function analyzeListing({ image, title, description }) {
  const form = new FormData();
  form.append("image", image);
  form.append("title", title);
  form.append("description", description);

  const res = await fetch("/api/analyze", { method: "POST", body: form });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail || `Analyze failed (${res.status})`);
  }
  return res.json();
}

// URL the <audio> element streams from. The backend sends async WAV chunks.
export function ttsStreamUrl(text) {
  return `/api/tts/stream?text=${encodeURIComponent(text)}`;
}

export async function fetchHealth() {
  const res = await fetch("/api/health");
  if (!res.ok) throw new Error("backend unavailable");
  return res.json();
}
