# Twiggy Genie — AI-Powered Food Ordering Platform

Twiggy Genie is a full-stack, AI-powered food ordering platform built with **FastAPI**, **PostgreSQL**, **React + Vite + TypeScript + Tailwind CSS**, **Google Gemini (`gemini-3.1-flash-lite`)**, and a **Streamable HTTP MCP Server** (`/mcp`). Users can discover restaurants, browse menus with matched photography, chat or speak with Genie in **English and Hinglish**, organize **group orders**, and place safe, confirmed orders with backend-enforced dietary and allergen guardrails.

---

## Key Features

- **Authentication & User Profiles (M1):** Signup, login, logout with JWT token revocation (`revoked_tokens`), Argon2 password hashing, strong 12+ character password policy, and per-user isolated profiles (name, address, city, diet: `veg` / `jain` / `eggetarian` / `nonveg`, allergens, default budget).
- **Commerce API & Discovery (M2):** 120 restaurants and 3,000 dishes across 6 Indian cities (Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune). Filters for city, cuisine, price band, rating, and open status. Haversine distance-based ETA, IST-aware opening hours (`Open Now` / `Closed Now`, including overnight hours), cart CRUD, `preview_order` / `place_order`, order lifecycle (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`), reorder, and a **15-minute cancellation window**.
- **Remote MCP Server (M3):** Streamable HTTP endpoint at `/mcp` with per-user Bearer token authentication and 8 typed tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- **Genie AI Agent (M4):** Powered by `gemini-3.1-flash-lite` (`google-genai`). Multi-turn PostgreSQL-persisted conversations, per-turn tool-call deduplication, Hinglish & English replies, explicit preview & confirmation before ordering.
- **Code-Level Guardrails (M5):** Enforced in `backend/app/guardrails.py` (never just prompts): diet compliance, allergen exclusion, closed-restaurant blocking (both `open_hours` in IST and `is_open` fallback), single-use expiring `confirmation_id`, extra confirmation above `₹2,000`, and prompt-injection sanitization for untrusted restaurant descriptions.
- **Evaluation Suite (M6):** Reproducible 40-intent runner (`backend/scripts/run_eval.py`) generating `EVALUATION_REPORT.md` and `eval_report.json`.
- **Bonus Features:**
  - **Voice Ordering (English + Hinglish):** Browser Web Speech API input with live interim transcript, editable final text, and Text-to-Speech mute/unmute toggle.
  - **Group Ordering (Shared Link):** Secure expiring invite links, participant token isolation, host-only lock into cart for explicit checkout.
  - **Smart Food Suggestions:** Time-of-day (IST) recommendations with optional 15-minute cached OpenWeather integration.

---

## Architecture

```mermaid
flowchart LR
    User["User (Browser / Voice)"] --> FE["React + Vite Frontend"]
    FE --> API["FastAPI Backend"]
    MCPClient["External MCP Clients (Inspector / Claude / Cursor)"] --> MCP["/mcp Streamable HTTP"]
    MCP --> Services["Shared Commerce & Guardrail Services"]
    API --> Services
    API --> Agent["Genie AI Agent"]
    Agent --> Gemini["Google Gemini (gemini-3.1-flash-lite)"]
    Agent --> Services
    Services --> PG["PostgreSQL (twiggy_genie)"]
    API --> Weather["Optional OpenWeather API (cached)"]
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 6, TypeScript, Tailwind CSS, React Router, Lucide Icons |
| Backend | Python 3.12+/3.13, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic |
| Database | PostgreSQL (`psycopg2` / `psycopg`), SQLite (isolated tests) |
| AI / MCP | Google Gemini API (`google-genai`, `gemini-3.1-flash-lite`), Streamable HTTP MCP (`/mcp`) |
| Auth & Security | Argon2 (`argon2-cffi`), JWT (`PyJWT`), token revocation |
| Voice | Browser Web Speech API (`SpeechRecognition` & `speechSynthesis`) |
| Testing | Pytest, FastAPI TestClient, httpx |

---

## Local Setup (Windows PowerShell)

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env with your PostgreSQL password, JWT secret, and GEMINI_API_KEY
python scripts\import_data.py
python scripts\validate_data.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend
```powershell
cd frontend
Copy-Item .env.example .env
# Set VITE_API_BASE_URL=http://127.0.0.1:8000 (or your active backend port)
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Swagger API docs: `http://127.0.0.1:8000/docs`.

---

## Environment Variables (`backend/.env.example`)

Never commit real secrets. Required placeholders:
- `DATABASE_URL` — PostgreSQL connection string (`postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/twiggy_genie`)
- `GEMINI_API_KEY` — Google Gemini API key (backend only)
- `GEMINI_MODEL` — `gemini-3.1-flash-lite`
- `JWT_SECRET_KEY` — Random secret string for signing JWTs
- `OPENWEATHER_API_KEY` — Optional weather API key for smart suggestions

---

## Key API Endpoints

- **Auth & Profile:** `POST /api/auth/signup`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET/PUT /api/auth/me`
- **Eval Token:** `POST /api/eval/token` (accepts `{"profile": {"diet": ..., "allergens": [...], "city": ..., "budget": 500}}` or flat JSON)
- **Catalogue:** `GET /api/restaurants`, `GET /api/restaurants/{id}`, `GET /api/restaurants/{id}/menu`, `GET /api/dishes`
- **Cart:** `GET /api/cart`, `POST /api/cart/items`, `PATCH /api/cart/items/{dish_id}`, `DELETE /api/cart/items/{dish_id}`, `DELETE /api/cart`
- **Orders:** `POST /api/orders/preview`, `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/advance`, `POST /api/orders/{id}/cancel`, `POST /api/orders/{id}/reorder`
- **Genie & Conversations:** `POST /api/agent/chat`, `GET/POST /api/agent/conversations`, `GET/PATCH/DELETE /api/agent/conversations/{id}`
- **Bonus:** `POST /api/groups`, `GET /api/groups/{token}`, `POST /api/groups/{token}/items`, `DELETE /api/groups/{token}/items/{item_id}`, `POST /api/groups/{token}/lock`, `GET /api/suggestions`
- **MCP Server:** `GET/POST /mcp` (Streamable HTTP, Bearer token auth)

---

## MCP Client Configuration

Mint a test Bearer token via `POST /api/eval/token` and connect MCP Inspector or any Streamable HTTP MCP client:
- **Transport:** `Streamable HTTP`
- **URL:** `http://127.0.0.1:8000/mcp`
- **Header:** `Authorization: Bearer <TOKEN>`

---

## Testing & Evaluation

```powershell
pytest backend/tests -v
python backend/scripts/run_eval.py
npm --prefix frontend run build
```

Verified results:
- **Backend tests:** `21 passed, 0 failed`
- **Frontend build:** `tsc -b && vite build` passed (`0` errors)
- **Evaluation (40/40 intents):** **100.0% pass rate**, `0` constraint violations, avg `4.7` tool calls, avg `37.45 ms` (see [EVALUATION_REPORT.md](EVALUATION_REPORT.md) and [eval_report.json](eval_report.json)).

---

## License

No license has been specified yet.
