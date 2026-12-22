# Practice 1 – JPEG as a Service

A dockerized image-processing API built with FastAPI. It exposes endpoints for color conversion, image resizing, chroma subsampling, a custom mini-JPEG encoder and a JPEG vs JPEG2000 compression battle. The heavy codec work (chroma subsampling, JPEG, JPEG2000) is delegated to a dedicated FFmpeg container reachable over HTTP.

## Architecture

```mermaid
flowchart LR
    Client["Client<br/>curl / browser / /docs"]
    subgraph compose["docker-compose network: practice1_default"]
        API["jpeg-api (FastAPI, port 8000)<br/>/health<br/>/color/rgb-to-yuv<br/>/image/resize<br/>/image/chroma  →<br/>/jpeg/encode<br/>/battle         →"]
        FF["ffmpeg-service<br/>Python HTTP server :9000<br/>runs ffmpeg + opj_compress"]
        VOL[("/data<br/>shared volume")]
    end
    Client -- HTTP :8000 --> API
    API -- HTTP :9000 (JSON) --> FF
    API --- VOL
    FF --- VOL
```

- `/health`, `/color/rgb-to-yuv`, `/image/resize` and `/jpeg/encode` are handled entirely inside the API container (pure Python / numpy / PIL / the mini-JPEG class).
- `/image/chroma` and `/battle` delegate to the FFmpeg container through a small HTTP call. The image file itself travels through the shared `/data` volume so it doesn't have to go in the HTTP body.

## Requirements

- Docker Desktop (or Docker Engine) with `docker compose`.
- Nothing else. Everything runs inside containers.

## Clone and run

```bash
git clone <your-repo-url>
cd seminars-labs-video-coding/practice1
docker compose up --build
```

Wait until you see both lines in the terminal:

```
ffmpeg-service  | FFmpeg server listening on port 9000
jpeg-api        | Uvicorn running on http://0.0.0.0:8000
```

Then open **http://localhost:8000/docs** in your browser for Swagger UI, or use the curl examples below.

To stop: `Ctrl + C` in the terminal, then `docker compose down`.

## Endpoints (with working curl examples)

### 1. GET /health

```bash
curl -s http://localhost:8000/health
# {"status":"ok"}
```

### 2. POST /color/rgb-to-yuv

```bash
curl -s -X POST http://localhost:8000/color/rgb-to-yuv \
  -H "Content-Type: application/json" \
  -d '{"rgb":[255,0,0]}'
# {"yuv":[76.245,84.972,255.0]}
```

### 3. POST /image/resize

Accepts an image upload and a scale factor. Returns the resized image.

```bash
curl -s -X POST http://localhost:8000/image/resize \
  -F "file=@input.png" \
  -F "factor=2" \
  -o resized.png
```

### 4. POST /image/chroma

Converts an image to a given chroma subsampling format (`4:4:4`, `4:2:2`, `4:2:0`). This endpoint calls the FFmpeg container.

```bash
curl -s -X POST http://localhost:8000/image/chroma \
  -F "file=@input.png" \
  -F "chroma=4:2:0" \
  -o chroma_420.png
```

### 5. POST /jpeg/encode

Encodes an image with the custom mini-JPEG implementation at a given quality (1–100) and returns the compressed size and PSNR vs the original.

```bash
curl -s -X POST http://localhost:8000/jpeg/encode \
  -F "file=@input.png" \
  -F "quality=50"
# {"quality":50,"compressed_size":...,"psnr":...}
```

### 6. POST /battle

Encodes the image with JPEG and JPEG2000 trying to hit `target_size_kb` and returns size, PSNR and SSIM of each.

```bash
curl -s -X POST http://localhost:8000/battle \
  -F "file=@input.png" \
  -F "target_size_kb=50"
# {"target_size_kb":50,"jpeg":{...},"jpeg2000":{...}}
```

## Tests

Run the test suite with coverage inside the API container:

```bash
docker compose run --rm api pytest --cov=app --cov=services
```

## Project layout

```
practice1/
├── app/
│   └── main.py              # FastAPI app and endpoints
├── services/                # Reused S1 code (color, transforms, mini_jpeg, …)
├── tests/                   # Pytest tests for every endpoint
├── ffmpeg/
│   ├── Dockerfile           # Alpine + ffmpeg + python + openjpeg-tools
│   └── server.py            # Tiny HTTP server that runs ffmpeg / opj_compress
├── Dockerfile               # API container (python:3.12-slim + ffmpeg + app code)
├── docker-compose.yml       # Orchestrates both containers + shared volume
├── requirements.txt
├── PROMPTS.md               # All AI prompts used during development
└── README.md                # This file
```
