# CutCanvas

**Transform Images Into Editable AI Layers**

CutCanvas is an AI-powered image segmentation platform that transforms uploaded images into editable PNG layers. Upload an image to automatically extract the main subject (transparent PNG), generate a background layer, preview results instantly, and download individual assets or a complete ZIP package.

## Features

- Premium dark-mode SaaS UI with glassmorphism and Framer Motion animations
- Drag-and-drop image upload (PNG, JPG, JPEG, WEBP)
- AI background removal via **BRIA RMBG 2.0** (Hugging Face Inference API)
- Subject PNG, background image, and ZIP export with metadata
- Fully responsive design (desktop, tablet, mobile)
- Production-ready deployment configs for Vercel + Render/Railway

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | React, Vite, Tailwind CSS, Framer Motion |
| Backend | Python, FastAPI, Pillow |
| AI | Hugging Face Inference API — `briaai/RMBG-2.0` |
| Storage | Local filesystem |

## Project Structure

```
CutCanvas/
├── app/
│   ├── main.py                    # FastAPI routes
│   ├── services/
│   │   └── huggingface_service.py # HF integration & background generation
│   ├── uploads/
│   └── outputs/
├── frontend/                      # React SPA
├── Dockerfile
├── requirements.txt
├── package.json
└── .env.example
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Hugging Face API token ([create one here](https://huggingface.co/settings/tokens))

### 1. Clone and configure

```bash
# macOS / Linux / Git Bash
cp .env.example .env

# Windows (Command Prompt or PowerShell)
copy .env.example .env
```

Edit `.env` and set `HF_TOKEN` or `HUGGINGFACE_API_TOKEN` (Hugging Face token with Inference Providers permission).

### 2. Backend setup

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

### Run both together (from project root)

```bash
npm install
npm run dev
```

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | Health check |
| GET | `/health/huggingface` | Hugging Face connection diagnostics |
| POST | `/upload` | Upload an image, returns job ID |
| POST | `/remove-background` | Process job with AI, returns layer URLs |
| GET | `/jobs/{id}` | Get job status and result URLs |
| DELETE | `/jobs/{id}` | Delete a job and its files |
| GET | `/download/{id}/{filename}` | Download a specific file |
| GET | `/download-zip/{id}` | Download ZIP (subject + background + metadata) |

## Deployment

### Frontend — Vercel

1. Import the `frontend/` directory as a Vercel project
2. Set environment variable: `VITE_API_URL=https://your-backend-url.com`
3. Update `frontend/vercel.json` — replace `YOUR_BACKEND_URL` in the rewrite rule
4. Deploy

### Backend — Render / Railway

**Render:**

1. Create a Web Service from this repo
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables from `.env.example`
5. Set `API_BASE_URL` to your Render service URL
6. Add `CORS_ORIGINS` with your Vercel frontend URL

**Docker:**

```bash
docker build -t cutcanvas .
docker run -p 8000:8000 --env-file .env cutcanvas
```

**Railway:**

1. Deploy from repo or Dockerfile
2. Set the same environment variables as Render
3. Railway auto-assigns `$PORT` — use `--port $PORT` in start command

## Environment Variables

See [`.env.example`](.env.example) for all configuration options.

| Variable | Required | Description |
|----------|----------|-------------|
| `HF_TOKEN` / `HUGGINGFACE_API_TOKEN` | Yes | Hugging Face API token (Inference Providers) |
| `HF_PROVIDER` | No | Inference provider (default: `fal-ai`) |
| `HF_PROVIDER_FALLBACK` | No | Fallback provider (default: `auto`) |
| `HF_MODEL_ID` | No | Model ID (default: `briaai/RMBG-2.0`) |
| `HF_REQUEST_TIMEOUT` | No | Request timeout in seconds (default: `120`) |
| `HF_MAX_RETRIES` | No | Max retry attempts (default: `3`) |
| `HF_RETRY_BASE_DELAY` | No | Retry backoff base delay in seconds (default: `2.0`) |
| `API_BASE_URL` | No | Public backend URL for download links |
| `CORS_ORIGINS` | No | Allowed frontend origins |
| `MAX_FILE_SIZE_MB` | No | Max upload size (default: `10`) |
| `HF_ENABLE_LOCAL_FALLBACK` | No | Use local rembg when cloud APIs fail (default: `true`) |
| `FAL_KEY` | No | Direct fal.ai API key (bypasses HF credit limits) |
| `VITE_API_URL` | No | Frontend API URL (set in Vercel for production builds) |

## Troubleshooting Hugging Face 502 / 402 Errors

Check backend logs and `GET /health/huggingface` for diagnostics.

| Error | Root Cause | Fix |
|-------|-----------|-----|
| **402 Payment Required** | HF Inference Provider credits exhausted | Add credits at [huggingface.co/settings/billing](https://huggingface.co/settings/billing), or set `FAL_KEY` for direct fal.ai access, or keep `HF_ENABLE_LOCAL_FALLBACK=true` |
| **502 Bad Gateway** | Generic wrapper for upstream failures | Check terminal logs — the real error is logged with status code and response body |
| **401 Unauthorized** | Invalid or missing token | Verify `HF_TOKEN` or `HUGGINGFACE_API_TOKEN` in `.env` and restart the backend |
| **503 Service Unavailable** | Token not loaded or model loading | Ensure `.env` is saved in project root (not just in editor), restart server |

### Provider fallback chain

1. Hugging Face Inference (`fal-ai` provider) → BRIA RMBG 2.0
2. Hugging Face router (`auto` provider)
3. Direct fal.ai API (if `FAL_KEY` is set)
4. Direct HF Inference API
5. Local rembg CPU fallback (if `HF_ENABLE_LOCAL_FALLBACK=true`)

## License Note

BRIA RMBG 2.0 is released under CC BY-NC 4.0 for non-commercial use. Commercial deployment requires a license from [BRIA AI](https://huggingface.co/briaai/RMBG-2.0).
