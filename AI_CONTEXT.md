# AI Context — Video Coding Monster API

## Project

Dockerized FastAPI image/video processing API built across three practices:
- **P1 (practice1/)** – JPEG as a Service.
- **S2 extension** – video endpoints mounted at `app/s2.py` (prefix `/s2`).
- **P2 extension** – codec converter, Codec Wars, encoding ladder, HLS streaming, mounted at `app/p2.py` (prefix `/p2`).

One FastAPI app, two Docker containers.

## Architecture

- **jpeg-api**: Python 3.12 slim + ffmpeg + FastAPI, port 8000.
- **ffmpeg-service**: Alpine + ffmpeg + openjpeg-tools + a tiny Python HTTP server on port 9000.
- **Shared volume** `/data` for file exchange, compose network for the HTTP control plane.

## Conventions

- One module per practice (`app/main.py`, `app/s2.py`, `app/p2.py`), mounted as routers.
- Any ffmpeg work goes through a JSON POST to `http://ffmpeg:9000` with a `mode` field.
- Uploads land in `/data/<name>`, outputs in `/data/<prefix>_<name>`. Cleanup with BackgroundTasks.
- Validate inputs with `HTTPException(400, ...)` before touching disk.
- snake_case for Python, kebab-case for endpoint paths.

## How to run

```bash
cd practice1
docker compose up --build
# http://localhost:8000/docs
```

Tests: `docker compose run --rm api pytest --cov=app --cov=services`.

## How to add a new endpoint

1. If it needs ffmpeg, add a new `mode` to `ffmpeg/server.py` and a helper near `encode()` or `convert_video()`.
2. Add the endpoint in the right router. Save upload, POST to ffmpeg, register cleanup, return.
3. Add a pytest with a Pillow-generated fixture.
4. Save the prompt in `PROMPTS.md`.

## Rules for the agent

- Never remove existing endpoints without being told.
- Never commit videos (`.mp4`, `.webm`, `.ts`, …) — gitignore covers it.
- Extend `ffmpeg/Dockerfile` instead of installing codecs in the API image.
- After each change, briefly list which files changed and why.
