# AGENTS.md

This repository is a monorepo containing two independent products:

1. **Root (`handson-ml2`)** — Aurélien Géron's *Hands-On Machine Learning, 2nd ed.* Jupyter notebooks (Korean translation). Educational notebooks with heavy ML deps (TensorFlow, scikit-learn, etc.). Setup via `environment.yml` (conda), `requirements.txt` (pip), or `docker/`. See `INSTALL.md`. This is not a running service.
2. **`transformer-route-planner/`** — a standalone full-stack web app (FastAPI backend + React/Vite/Leaflet frontend) that plans overland transport routes for heavy power transformers from a North American port to an install site. **This is the primary end-to-end testable product.**

## Cursor Cloud specific instructions

The environment is set up for the **`transformer-route-planner`** app. The root Jupyter notebooks are not set up by default (heavy ML deps; separate product).

### Services (transformer-route-planner)

| Service | Dir | Dev command | Port |
|---|---|---|---|
| Backend (FastAPI/Uvicorn) | `transformer-route-planner/backend` | `. .venv/bin/activate && PYTHONPATH=. uvicorn app.main:app --reload --port 8000` | 8000 |
| Frontend (React/Vite) | `transformer-route-planner/frontend` | `npm run dev` | 5173 |

The frontend Vite dev server proxies `/api` and `/health` to the backend at `127.0.0.1:8000` (see `frontend/vite.config.ts`), so start both. Open the app at `http://localhost:5173`.

### Non-obvious notes

- **Backend runs in a Python venv** at `transformer-route-planner/backend/.venv` (gitignored). Always activate it (or use `.venv/bin/uvicorn`). `PYTHONPATH=.` is required because `app` is imported as a package from the `backend/` dir.
- **`python3.12-venv` is a required system package** (installed via apt during environment setup). Without it, `python3 -m venv` fails on this Debian/Ubuntu base.
- **Outbound internet is required at request time**, not startup. The `/api/routes/plan` endpoint calls public geodata APIs (OSRM router, ArcGIS NBI/NTI bridge/tunnel + NARN rail FeatureServers, Overpass). The clients swallow HTTP errors and return empty results, so the app boots and degrades gracefully if an API is unreachable, but road/rail results need these reachable.
- **Route planning is slow**: `/api/routes/plan` can take up to ~90s because it iterates (up to 8 times) calling external routing/obstacle APIs. `mode: "road"` is faster than `"both"`/`"rail"`. This is expected — do not assume a hang.
- **No database, cache, queue, or auth.** Port catalog data is bundled in `backend/app/data/`.
- **Lint/typecheck/build for the frontend** is `npm run build` (runs `tsc` then `vite build`). There is no separate ESLint config. There is no automated test suite in either the backend or frontend.
- Quick backend smoke checks: `curl http://127.0.0.1:8000/health` and `curl http://127.0.0.1:8000/api/ports`.
