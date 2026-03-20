# Backend (FastAPI)

## Quick start
1. Install dependencies.
2. Copy env template to `.env`.

Development profile:

```bash
cp .env.dev.example .env
```

Production-like profile:

```bash
cp .env.prod.example .env
```
3. Start backend directly:

```bash
python main.py
```

Run migration manually (local):

```bash
python scripts/migrate_db.py
```

Alternative (docker, optional later):

```bash
docker compose up -d --build
```

4. Run seed script (optional demo data):

```bash
python scripts/seed_demo_data_sql.py
```

## Step-4 scope (data layer)
- MySQL model fields aligned with `../database/mysql_schema.sql`.
- Alembic scaffold added under `alembic/`.
- Neo4j relation API added for photo-memory graph operations.

## API endpoints
- `GET /api/v1/health`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me` (Bearer token)
- `GET /api/v1/media?patient_user_id=1&page=1&page_size=20`
- `POST /api/v1/media` (caregiver or patient-self)
- `POST /api/v1/media/upload` (multipart file upload)
- `GET /api/v1/dashboard/overview`
- `GET /api/v1/dashboard/trend?patient_user_id=1&granularity=day|week`
- `POST /api/v1/graph/relations`
- `GET /api/v1/graph/relations/{photo_id}`
- `POST /api/v1/projector/tasks`
- `GET /api/v1/projector/tasks/{task_id}`
- `POST /api/v1/projector/tasks/{task_id}/status`
- `POST /api/v1/projector/callback` (external AIGC callback)
- `POST /api/v1/mailbox/sessions`
- `POST /api/v1/mailbox/sessions/{session_id}/messages`
- `POST /api/v1/mailbox/sessions/{session_id}/complete`
- `GET /api/v1/mailbox/sessions/{session_id}`
- `GET /api/v1/system/llm`
- `POST /api/v1/system/llm`
- `POST /api/v1/system/llm/test`
- `GET /api/v1/system/tts`
- `POST /api/v1/system/tts`
- `POST /api/v1/system/tts/test`
- `GET /api/v1/system/health-check`

## Auth and role
- Login returns `access_token`, `user_id`, `role`.
- Use header: `Authorization: Bearer <access_token>`.
- Caregiver-only endpoints: dashboard overview, graph upsert.

Update:
- Patients can now upload/list their own media assets and create/query/execute their own projector tasks for memory video intervention.
- Patient access is restricted to self-owned `patient_user_id` and task ownership checks.

## Projector callback mode
- `PROJECTOR_MODE=mock` (default): create task then backend async worker auto-completes.
- `PROJECTOR_MODE=callback`: task stays `RUNNING` until external callback posts result.
- Optional callback auth: set `PROJECTOR_CALLBACK_TOKEN`, then callback request must include header `X-Callback-Token`.

## Projector video generation (Qwen)
- Recommended env setup for Qwen video:
  - `PROJECTOR_PROVIDER=qwen`
  - `PROJECTOR_API_BASE=https://dashscope.aliyuncs.com`
  - `PROJECTOR_API_KEY=<your-key>`
  - `PROJECTOR_MODEL=wanx2.1-i2v-plus`
  - `PROJECTOR_SUBMIT_PATH=/api/v1/services/aigc/video-generation/video-synthesis`
  - `PROJECTOR_STATUS_PATH=/api/v1/tasks/{task_id}`
  - `PROJECTOR_PUBLIC_BASE_URL=http://127.0.0.1:8000` (or your deployed backend domain)
- Projector photo tasks now generate `mp4` under `/generated/projector/task_<task_id>.mp4`.
- Ensure uploaded image path can be accessed from `PROJECTOR_PUBLIC_BASE_URL` by the video provider.

## Mailbox clinical scoring
- Mailbox completion first tries LLM-based structured scoring (memory/orientation/language) via current Qwen chat endpoint.
- If model output is unavailable or malformed, service falls back to deterministic rule-based scoring.
- `LLM_EVAL_TIMEOUT_SEC` controls scoring request timeout.

## TTS output for projector
- Projector success path now supports TTS output generation under `/generated/tts/task_<task_id>.wav`.
- Static serving path: `GET /generated/...`.
- Runtime dir configurable via `GENERATED_LOCAL_DIR`.

## Test
```bash
pytest -q
```

Current baseline: 15 passed.

## Error contract and logs
- Unified error format: `{code, message, request_id, details}`.
- Every response includes `X-Request-Id` header.
- Access logs are JSON lines with request path/status/duration.
- Trace by request id:

```bash
docker compose logs backend | findstr <request_id>
```
