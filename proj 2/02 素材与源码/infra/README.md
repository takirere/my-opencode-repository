# Infra

Run all core services:

```bash
docker compose up -d --build
```

Services:
- MySQL: `localhost:3306`
- Neo4j Browser: `http://localhost:7474`
- Backend API: `http://localhost:8000/api/v1/health`
- Admin Web: `http://localhost:5173`

PowerShell one-click scripts (recommended on Windows):

```powershell
pwsh ../scripts/check_env.ps1
pwsh ../scripts/start_all.ps1
pwsh ../scripts/stop_all.ps1
```

Demo account:
- username: `caregiver_demo`
- password: `12345678`

Note:
- Mirror images are used by default for faster pull in mainland network environments.
- Backend container runs `alembic upgrade head` automatically on startup.
