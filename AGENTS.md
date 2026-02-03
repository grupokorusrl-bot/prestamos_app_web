# AGENTS.md

## Quick start
- `./start.sh` (macOS only; opens Terminal tabs via `osascript`) starts backend then frontend.

## Backend
- `./run_backend.sh` creates/activates `backend/venv`, installs `backend/requirements.txt`, copies `backend/.env.example` to `backend/.env` if missing, seeds the DB, and runs `uvicorn` on `http://localhost:8000` (docs at `/docs`).
- To reseed the DB manually: activate `backend/venv`, then run `python seed_db.py` inside `backend/`.

## Frontend
- `./run_frontend.sh` installs Node deps (if `node_modules` missing) and runs `npm run dev` on `http://localhost:5173`.
- Other scripts: `npm run build` for a production build, `npm run preview` to serve the build locally.

## Tests
- TODO: No test commands discovered yet.
