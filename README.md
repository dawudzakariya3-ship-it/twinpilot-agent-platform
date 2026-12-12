# TwinPilot Agent Platform

A dependency-free implementation of the coding-agent and runtime-agent architecture.

## Local setup

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace the example username, password, and secret.

Start the server:

```powershell
python server.py
```

Open http://127.0.0.1:8000.

## Environment variables

| Variable | Purpose |
|---|---|
| `APP_USERNAME` | Username for the simple application login |
| `APP_PASSWORD` | Password for the simple application login |
| `APP_SECRET` | Secret used to sign login session cookies |
| `PORT` | HTTP port; hosting platforms usually set this automatically |
| `COOKIE_SECURE` | Set to `true` when served exclusively over HTTPS |

## Test

```powershell
python -m unittest -v
```

Health check:

```powershell
curl.exe http://127.0.0.1:8000/api/health
```

## Deploy to Render

1. Push this repository to GitHub.
2. In Render, create a **Web Service** from the repository.
3. Use `python server.py` as the start command.
4. Add `APP_USERNAME`, `APP_PASSWORD`, `APP_SECRET`, and `COOKIE_SECURE=true` in Environment.
5. Render supplies `PORT` automatically.
6. Deploy and open the generated HTTPS URL.

## Deploy to Azure App Service

1. Push this repository to GitHub.
2. Create a Linux App Service with Python 3.
3. Deploy the repository using GitHub Actions or ZIP deployment.
4. Set the startup command to:

```text
python server.py
```

5. Add `APP_USERNAME`, `APP_PASSWORD`, `APP_SECRET`, and `COOKIE_SECURE=true` in App Service configuration.
6. Enable HTTPS-only in the App Service networking settings.

## Included

- Build-time coding-agent pipeline: requirements, planning, coding, evaluation, and publish stages
- Runtime agent: channel routing, intent handling, tools, actions, and short-term/shared memory
- REST endpoints: health, tools, build, and chat
- Browser console matching the architecture's build-time and run-time layers
