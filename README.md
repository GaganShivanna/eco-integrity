# Eco-Integrity

**Multimodal E-Commerce Fraud Detection & Audio Accessibility System**

Eco-Integrity is an enterprise-grade platform-integrity and accessibility service for
e-commerce listings. It does two things at once:

1. **Fraud detection** — A multi-input, dual-tower neural network (built on the
   TensorFlow 3 / KerasHub ecosystem) extracts visual features from the product image
   (KerasCV backbone) and semantic features from the listing text
   (KerasNLP **DeBERTa-v3**). Both are projected into a **shared embedding space**; a low
   image↔text similarity flags a likely *mismatch / fraudulent* listing.
2. **Audio accessibility** — Each listing gets an **alt-text caption** (currently built
   from a template; the model's caption head is not wired up yet), which a local, open-source **Text-to-Speech**
   engine converts to speech. A **FastAPI** backend **streams** that audio to a **React**
   frontend in asynchronous chunks for low-latency, real-time voice assistance for
   visually impaired users.

## Architecture

```mermaid
flowchart TB
    U["Seller listing<br/>image + title + description"] --> UI["React client (Vite)"]
    UI -->|"POST /api/analyze"| API["FastAPI backend"]
    API --> INF["Inference service<br/>image and text embeddings"]
    subgraph ENG["One of two engines"]
        TT["Dual-tower model<br/>KerasCV + DeBERTa-v3<br/>needs TensorFlow and a trained checkpoint"]
        HE["Heuristic fallback<br/>no TensorFlow needed"]
    end
    INF --> TT
    INF --> HE
    TT --> SIM["Image-text similarity"]
    HE --> SIM
    SIM --> FR["Fraud verdict<br/>legitimate, suspicious or fraudulent"]
    SIM --> CAP["Alt-text caption"]
    CAP --> TTS["Local text-to-speech<br/>espeak, say or pyttsx3"]
    FR --> OUT["Verdict and spoken caption<br/>in the React client"]
    TTS -->|"streamed WAV chunks"| OUT

    classDef own fill:#dbeafe,stroke:#2563eb,color:#0f172a
    classDef other fill:#f1f5f9,stroke:#64748b,color:#0f172a
    class API,INF,TT,HE,SIM,FR,CAP,TTS own
    class U,OUT other
    class UI own
    style ENG fill:transparent,stroke:#2563eb
```

A listing is scored by how well its image and text agree. Low similarity means a likely
mismatch. If no trained checkpoint is present, the service uses the heuristic engine, so
the full path from upload to spoken caption still runs.

## Repository layout

```
eco-integrity/
├── backend/                 FastAPI service + ML + TTS
│   ├── app/
│   │   ├── main.py          API entrypoint (analyze + streaming TTS)
│   │   ├── config.py        Settings (pydantic-settings)
│   │   ├── schemas.py       Request/response models
│   │   ├── ml/
│   │   │   ├── model.py     Dual-tower KerasHub model builder
│   │   │   ├── preprocessing.py
│   │   │   └── inference.py Inference service (real model + graceful fallback)
│   │   └── services/
│   │       ├── fraud.py     Fraud verdict logic
│   │       ├── captioning.py
│   │       └── tts.py       Local offline TTS + async chunk streaming
│   ├── scripts/
│   │   ├── train.py         Training scaffold for the dual-tower model
│   │   └── download_data.py Dataset preparation scaffold
│   ├── tests/
│   └── requirements.txt
└── frontend/                Vite + React client
    └── src/
```

## Quick start

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # core API + TTS (runs without TF)
# Optional, on a Python<=3.12 / GPU box for the real model:
pip install -r requirements-ml.txt
uvicorn app.main:app --reload --port 8000
```

The service starts even **without** TensorFlow installed: the ML layer falls back to a
deterministic heuristic engine so the whole pipeline (fraud verdict → caption → streamed
audio) is demonstrable end-to-end. Install the ML extras on a supported Python/GPU
environment to activate the real DeBERTa-v3 dual-tower model.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
```

## API

| Method | Path                  | Description                                              |
|--------|-----------------------|----------------------------------------------------------|
| GET    | `/api/health`         | Liveness + which model backend is active                 |
| POST   | `/api/analyze`        | Multipart: `image` + `title` + `description` → verdict   |
| GET    | `/api/tts/stream`     | `?text=...` → `audio/wav` streamed in async chunks       |
| POST   | `/api/analyze/audio`  | Analyze, then stream the caption audio in one call       |

## Notes & decisions

- **Python 3.14 here, TF supports ≤3.12** → the model layer is lazy-loaded with a runtime
  fallback so nothing crashes if TF is absent. See `backend/app/ml/inference.py`.
- "KerasCV + KerasNLP" are now distributed as **KerasHub**; `model.py` uses `keras_hub`
  with a `keras_cv`/`keras_nlp` compatibility shim.
- TTS uses **pyttsx3** (offline, no network, cross-platform) by default.
