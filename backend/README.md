# Backend (FastAPI + Supabase)

Production-style backend used by the SwiftUI client. It exposes social feed,
interest tracking, recommendations, invitations, and the reservation agent.

## Getting started
- Create a virtual environment (e.g., `python3 -m venv .venv && source .venv/bin/activate`).
- Install deps: `pip install -r requirements.txt`.
- Copy `.env.example` to `.env` and fill in Supabase + LLM keys.
- Run the server: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.

### Environment variables

| Name | Description |
| --- | --- |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Public anon key (used by default) |
| `SUPABASE_SERVICE_ROLE_KEY` | Optional elevated key for writes/agents |
| `OPENAI_API_KEY` | Optional if you swap in real embeddings/LLMs |
| `EMBEDDING_DIM` | Vector dimension (default 32 for mock embeddings) |

## Structure

```
backend/
├── app/
│   ├── agents/            # Reservation agent + prompts
│   ├── data/              # Sample fixtures/fallbacks
│   ├── models/            # Pydantic schemas
│   ├── routes/            # FastAPI routers (feed, places, etc.)
│   ├── services/          # Business logic + Supabase access
│   ├── utils/             # Logging, errors, geo, Supabase client
│   ├── config.py          # Pydantic settings
│   ├── main.py            # FastAPI app factory
│   └── router.py          # Registers routers
├── scripts/seed_data.py   # Seeds Supabase with starter content
├── tests/test_api.py      # High-level API tests
└── requirements.txt
```

## Key endpoints

- `GET /api/health` – health check
- `GET /api/feed` – TikTok-style feed for a user
- `GET /api/places/{id}` – place details + interested friends
- `GET /api/places/{id}/videos` – reusable Shorts/media for a place
- `POST /api/interests` – mark a place as interesting
- `POST /api/posts` – upload a new post + video asset and link it to a place
- `POST /api/recommend/places|people` – rec engine entrypoints
- `POST /api/invites` – send event invites
- `POST /api/agent/reservation` – AI concierge suggestions + persistence

Supabase is used for persistence (tables defined in `schema.sql` from the planning
doc). When Supabase is unreachable (e.g., running tests offline) the services
fall back to small sample datasets so the API still responds.

## Testing

```
pytest
```

The provided tests hit the real FastAPI application and exercise the most
important paths (feed, recommendations, reservation agent).
