"""
P2 – Codec Wars & the Monster API.

Endpoints:
    POST /p2/convert         – convert a video to VP8 / VP9 / H265 / AV1
    POST /p2/battle          – encode BBB with 4 codecs, measure time/size/PSNR/SSIM
    POST /p2/ladder          – build an encoding ladder (1080/720/480/360)
    POST /p2/hls             – package a ladder as HLS; serves master.m3u8
    GET  /p2/stream/{file}   – serve an HLS artifact
    GET  /p2/player          – basic hls.js player
"""

import os
import time
import shutil
import requests
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse

router = APIRouter(prefix="/p2", tags=["P2 - Codec Wars"])

FFMPEG_URL = "http://ffmpeg:9000"

CODEC_INFO = {
    "vp8":  {"ext": "webm"},
    "vp9":  {"ext": "webm"},
    "h265": {"ext": "mp4"},
    "av1":  {"ext": "mp4"},
}


def _save_upload(file: UploadFile, dest_dir: str = "/data") -> str:
    path = f"{dest_dir}/{os.path.basename(file.filename)}"
    with open(path, "wb") as f:
        f.write(file.file.read())
    return path


def _call_ffmpeg(payload: dict, timeout: int = 600):
    r = requests.post(FFMPEG_URL, json=payload, timeout=timeout)
    if r.status_code != 200:
        raise RuntimeError(f"ffmpeg returned {r.status_code}: {r.text}")
    try:
        return r.json()
    except Exception:
        return {"status": r.text}


# ---------------------------------------------------------------------------
# Exercise 2: codec converter
# ---------------------------------------------------------------------------

@router.post("/convert")
async def convert(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    codec: str = Form("vp9"),
    bitrate_k: int = Form(1000),
):
    codec = codec.lower()
    if codec not in CODEC_INFO:
        raise HTTPException(400, f"codec must be one of {list(CODEC_INFO)}")

    ext = CODEC_INFO[codec]["ext"]
    input_path = _save_upload(file)
    base = os.path.splitext(os.path.basename(file.filename))[0]
    output_path = f"/data/{base}_{codec}.{ext}"

    try:
        _call_ffmpeg({
            "mode": "convert",
            "codec": codec,
            "input": input_path,
            "output": output_path,
            "bitrate_k": bitrate_k,
        })

        background_tasks.add_task(os.remove, input_path)
        background_tasks.add_task(os.remove, output_path)
        return FileResponse(output_path, filename=f"{base}_{codec}.{ext}",
                            background=background_tasks)

    except Exception as e:
        for p in (input_path, output_path):
            if os.path.exists(p):
                os.remove(p)
        raise HTTPException(500, str(e))


# ---------------------------------------------------------------------------
# Exercise 3: Codec Wars — encode with 4 codecs and measure
# ---------------------------------------------------------------------------

@router.post("/battle")
async def codec_battle(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    bitrate_k: int = Form(1000),
):
    input_path = _save_upload(file)
    base = os.path.splitext(os.path.basename(file.filename))[0]
    results = {}

    try:
        for codec, info in CODEC_INFO.items():
            output_path = f"/data/{base}_{codec}.{info['ext']}"
            start = time.time()

            _call_ffmpeg({
                "mode": "convert",
                "codec": codec,
                "input": input_path,
                "output": output_path,
                "bitrate_k": bitrate_k,
            })

            elapsed = time.time() - start
            size_bytes = os.path.getsize(output_path)

            metrics = _call_ffmpeg({
                "mode": "vmaf",
                "reference": input_path,
                "distorted": output_path,
            })

            results[codec] = {
                "size_bytes": size_bytes,
                "encoding_time_s": round(elapsed, 2),
                "psnr": metrics.get("psnr"),
                "ssim": metrics.get("ssim"),
            }
            background_tasks.add_task(os.remove, output_path)

        background_tasks.add_task(os.remove, input_path)
        return JSONResponse({"bitrate_k": bitrate_k, "results": results},
                            background=background_tasks)

    except Exception as e:
        if os.path.exists(input_path):
            os.remove(input_path)
        raise HTTPException(500, str(e))


# ---------------------------------------------------------------------------
# Exercise 4: encoding ladder
# ---------------------------------------------------------------------------

DEFAULT_LADDER = [
    {"height": 1080, "bitrate_k": 5000},
    {"height": 720,  "bitrate_k": 3000},
    {"height": 480,  "bitrate_k": 1500},
    {"height": 360,  "bitrate_k": 800},
]


@router.post("/ladder")
async def ladder(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    codec: str = Form("h265"),
):
    codec = codec.lower()
    if codec not in CODEC_INFO:
        raise HTTPException(400, f"codec must be one of {list(CODEC_INFO)}")

    input_path = _save_upload(file)
    base = os.path.splitext(os.path.basename(file.filename))[0]
    rungs = []

    try:
        for rung in DEFAULT_LADDER:
            out = f"/data/{base}_{rung['height']}p.{CODEC_INFO[codec]['ext']}"
            _call_ffmpeg({
                "mode": "convert",
                "codec": codec,
                "input": input_path,
                "output": out,
                "bitrate_k": rung["bitrate_k"],
                "height": rung["height"],
            })
            rungs.append({
                "height": rung["height"],
                "bitrate_k": rung["bitrate_k"],
                "path": out,
                "size_bytes": os.path.getsize(out),
            })
            background_tasks.add_task(os.remove, out)

        background_tasks.add_task(os.remove, input_path)
        return {"codec": codec, "ladder": rungs}

    except Exception as e:
        if os.path.exists(input_path):
            os.remove(input_path)
        raise HTTPException(500, str(e))


# ---------------------------------------------------------------------------
# Exercise 5: HLS packaging
# ---------------------------------------------------------------------------

HLS_DIR = "/data/hls"


@router.post("/hls")
async def hls(file: UploadFile = File(...)):
    input_path = _save_upload(file)

    if os.path.isdir(HLS_DIR):
        shutil.rmtree(HLS_DIR)
    os.makedirs(HLS_DIR, exist_ok=True)

    try:
        _call_ffmpeg({
            "mode": "hls",
            "input": input_path,
            "output_dir": HLS_DIR,
        }, timeout=1800)
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        if os.path.exists(input_path):
            os.remove(input_path)

    return {
        "master": "/p2/stream/master.m3u8",
        "player": "/p2/player",
    }


@router.get("/stream/{filepath:path}")
def stream(filepath: str):
    full = os.path.join(HLS_DIR, filepath)
    if not os.path.exists(full) or os.path.commonpath([full, HLS_DIR]) != HLS_DIR:
        raise HTTPException(404, "Not found")
    media_type = "application/vnd.apple.mpegurl" if filepath.endswith(".m3u8") else "video/MP2T"
    return FileResponse(full, media_type=media_type)


@router.get("/player")
def player():
    html = """<!doctype html><html><head><meta charset="utf-8"><title>P2 Player</title>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1"></script></head>
<body style="background:#111;color:#eee;font-family:sans-serif;text-align:center;padding:20px">
<h2>P2 HLS player</h2>
<video id="v" controls style="max-width:90%;background:#000"></video>
<script>
const url = "/p2/stream/master.m3u8";
const v = document.getElementById("v");
if (Hls.isSupported()) { const hls = new Hls(); hls.loadSource(url); hls.attachMedia(v); }
else if (v.canPlayType("application/vnd.apple.mpegurl")) { v.src = url; }
</script>
</body></html>"""
    return HTMLResponse(html)