
# AI Context — Video Coding Monster API

## Project

- S1: Image coding, DCT, JPEG and wavelet transforms.
- P1: JPEG as a Service using FastAPI.
- S2: MPEG-4 video processing endpoints.
- P2: Codec conversion, Codec Wars, encoding ladder,
  adaptive streaming and AI pipelines.

## Architecture

One FastAPI application with two Docker containers.

- app/main.py: original P1 endpoints.
- app/s2.py: S2 router under /s2.
- app/p2.py: P2 router under /p2.
- services/: reusable image coding algorithms.
- ffmpeg/server.py: FFmpeg processing service.

The API container runs local FFmpeg commands for S2
and parts of P1. P2 delegates codec processing to the
FFmpeg container through HTTP requests.

The containers share /data. S2 media files are stored
in practice1/media/ and mounted at /s2-media.

## Development rules

- Preserve all existing endpoints and functionality.
- Reuse existing functions instead of duplicating code.
- Use Python, FastAPI and commented, readable code.
- Validate inputs and prevent path traversal.
- Use subprocess argument lists when calling FFmpeg.
- Never commit generated audio or video files.
- Keep real test results, logs and evidence.
- Never invent measurements or verification results.

## Verification

Run the application with:

    cd practice1
    docker compose up --build

Swagger UI: http://localhost:8000/docs

Run local regression tests with:

    cd practice1
    python -m pytest -q tests

## Current P2 priorities

- Verify all four video codecs.
- Implement real VMAF measurements.
- Validate the encoding ladder.
- Fix HLS packaging and adaptive playback.
- Add frontend, automated tests and agent evaluation.
