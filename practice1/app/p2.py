"""P2 routes: video encoding, Codec Wars, adaptive streaming and GUI jobs."""
import json
import os
from pathlib import Path
import shutil
import uuid

import requests
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

router = APIRouter(prefix="/p2", tags=["P2 - Codec Wars"])

FFMPEG_URL = os.environ.get("P2_FFMPEG_URL", "http://ffmpeg:9000")
DATA_DIR = Path(os.environ.get("P2_DATA_DIR", "/data/p2"))
CODEC_INFO = {"vp8": "webm", "vp9": "webm", "h265": "mp4", "av1": "mp4"}
DEFAULT_LADDER = [
    {"height": 1080, "bitrate_k": 5000},
    {"height": 720, "bitrate_k": 3000},
    {"height": 480, "bitrate_k": 1500},
    {"height": 360, "bitrate_k": 800},
]
PUBLIC_EXTENSIONS = {".webm", ".mp4", ".m3u8", ".ts"}


class WorkerError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def call_ffmpeg(mode, **payload):
    response = requests.post(FFMPEG_URL, json={"mode": mode, **payload}, timeout=1800)
    if response.status_code != 200:
        raise WorkerError(response.status_code, response.text[-1000:])
    return response.json()


def validate_codec(codec, bitrate_k):
    codec = codec.lower()
    if codec not in CODEC_INFO:
        raise HTTPException(400, "Choose vp8, vp9, h265 or av1")
    if not 50 <= bitrate_k <= 25000:
        raise HTTPException(400, "Bitrate must be between 50 and 25000 kbps")
    return codec


def make_job(file):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    job = DATA_DIR / uuid.uuid4().hex
    job.mkdir()
    try:
        # Keep the name fixed, so uploads with the same filename cannot collide.
        with (job / "source").open("wb") as target:
            shutil.copyfileobj(file.file, target)
        if not (job / "source").stat().st_size:
            raise HTTPException(400, "Empty video")
        return job
    except Exception:
        shutil.rmtree(job, ignore_errors=True)
        raise


def public_url(job, name):
    return f"/p2/stream/{job.name}/{name}"


def update(job, state, done, total, message, result=None):
    data = {"job_id": job.name, "state": state, "completed": done,
            "total": total, "message": message, "result": result}
    temp = job / "status.tmp"
    temp.write_text(json.dumps(data))
    temp.replace(job / "status.json")


def convert_result(job, codec, bitrate_k):
    ext = CODEC_INFO[codec]
    target = job / f"result.{ext}"
    response = call_ffmpeg("convert", input=str(job / "source"), output=str(target),
                           codec=codec, bitrate_k=bitrate_k)
    return {"codec": codec, "bitrate_k": bitrate_k,
            "size_bytes": target.stat().st_size,
            "encoding_time_s": response["encoding_time_s"],
            "url": public_url(job, target.name), "filename": target.name}


def make_ladder(job, codec, hls=False, progress=None):
    ext = "mp4" if codec == "h264" else CODEC_INFO[codec]
    rungs = []
    for index, rung in enumerate(DEFAULT_LADDER):
        target = job / f"rung_{rung['height']}.{ext}"
        response = call_ffmpeg("convert", input=str(job / "source"), output=str(target),
                               codec=codec, bitrate_k=rung["bitrate_k"],
                               height=rung["height"], segment_seconds=4 if hls else None)
        rungs.append({**rung, "size_bytes": target.stat().st_size,
                      "encoding_time_s": response["encoding_time_s"],
                      "filename": target.name, "url": public_url(job, target.name)})
        if progress:
            progress(index + 1, f"Encoded {rung['height']}p")
    return rungs


def make_hls(job, progress=None):
    # Encode the shared ladder once and package those actual files without re-encoding.
    ladder = make_ladder(job, "h264", hls=True, progress=progress)
    master = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-INDEPENDENT-SEGMENTS"]
    for index, rung in enumerate(ladder):
        info = call_ffmpeg("package", input=str(job / rung["filename"]),
                           output_dir=str(job), index=index)
        # BANDWIDTH is peak-ish target video + audio allowance, not a measured peak.
        bandwidth = int((rung["bitrate_k"] + (128 if info["audio"] else 0)) * 1100)
        master += [f"#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},RESOLUTION={info['width']}x{info['height']}",
                   info["playlist"]]
        rung.update(info)
        if progress:
            progress(5 + index, f"Packaged {rung['height']}p")
    (job / "master.m3u8").write_text("\n".join(master) + "\n")
    return {"codec": "h264", "ladder": ladder,
            "master": public_url(job, "master.m3u8"), "player": f"/p2/player?job={job.name}"}


def execute_action(job, action, codec, bitrate_k=1000, progress=None):
    """Single execution path used by synchronous routes and queued GUI jobs."""
    if action == "convert":
        return convert_result(job, codec, bitrate_k)
    if action == "ladder":
        return {"codec": codec, "ladder": make_ladder(job, codec, progress=progress)}
    return make_hls(job, progress)


def sync_job(file, action, codec, bitrate_k=1000):
    job = make_job(file)
    try:
        return job, execute_action(job, action, codec, bitrate_k)
    except Exception as error:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(500, str(error)) from error
    finally:
        (job / "source").unlink(missing_ok=True)


def run_job(job, action, codec, bitrate_k):
    total = {"convert": 1, "ladder": 4, "hls": 8}[action]

    def progress(done, message):
        update(job, "running", done, total, message)

    try:
        progress(0, "Encoding started")
        result = execute_action(job, action, codec, bitrate_k, progress)
        update(job, "complete", total, total, "Ready", result)
    except Exception as error:
        # Keep only status, not partial media files.
        for path in job.iterdir():
            if path.name not in {"status.json", "source"} and path.is_file():
                path.unlink()
        update(job, "error", 0, total, str(error)[-1000:])
    finally:
        (job / "source").unlink(missing_ok=True)


@router.post("/jobs")
def create_job(background_tasks: BackgroundTasks, file: UploadFile = File(...),
               action: str = Form("convert"), codec: str = Form("vp9"),
               bitrate_k: int = Form(1000)):
    if action not in {"convert", "ladder", "hls"}:
        raise HTTPException(400, "Unknown action")
    codec = validate_codec(codec, bitrate_k)
    job = make_job(file)
    total = {"convert": 1, "ladder": 4, "hls": 8}[action]
    update(job, "queued", 0, total, "Waiting for encoder")
    background_tasks.add_task(run_job, job, action, codec, bitrate_k)
    return {"job_id": job.name, "status_url": f"/p2/jobs/{job.name}"}


def find_job(job_id):
    if len(job_id) != 32 or any(c not in "0123456789abcdef" for c in job_id):
        raise HTTPException(404, "Job not found")
    job = DATA_DIR / job_id
    if not job.is_dir():
        raise HTTPException(404, "Job not found")
    return job


@router.get("/jobs/{job_id}")
def job_status(job_id: str):
    status = find_job(job_id) / "status.json"
    if not status.is_file():
        raise HTTPException(404, "Job status unavailable")
    return json.loads(status.read_text())


@router.post("/convert")
def convert(background_tasks: BackgroundTasks, file: UploadFile = File(...),
            codec: str = Form("vp9"), bitrate_k: int = Form(1000)):
    job, result = sync_job(file, "convert", validate_codec(codec, bitrate_k), bitrate_k)
    background_tasks.add_task(shutil.rmtree, job, True)
    return FileResponse(job / result["filename"], filename=result["filename"],
                        background=background_tasks)


@router.post("/ladder")
def ladder(file: UploadFile = File(...), codec: str = Form("h265")):
    _, result = sync_job(file, "ladder", validate_codec(codec, 1000))
    return result


@router.post("/hls")
def hls(file: UploadFile = File(...)):
    _, result = sync_job(file, "hls", "h264")
    return result


@router.post("/probe")
def inspect_video(file: UploadFile = File(...)):
    """Read media properties before starting a potentially expensive encode."""
    job = make_job(file)
    try:
        result = call_ffmpeg("probe", input=str(job / "source"))
        if not any(s.get("codec_type") == "video" for s in result["streams"]):
            raise HTTPException(422, "No video stream found")
        return result
    except HTTPException:
        raise
    except requests.Timeout as error:
        raise HTTPException(504, "Media worker timed out") from error
    except WorkerError as error:
        status = 422 if error.status == 422 else 502
        message = "Invalid or unsupported video" if status == 422 else "Media worker failed"
        raise HTTPException(status, message) from error
    except (requests.RequestException, ValueError, KeyError) as error:
        raise HTTPException(502, "Media worker unavailable or returned invalid data") from error
    finally:
        shutil.rmtree(job, ignore_errors=True)


@router.post("/battle")
def battle(file: UploadFile = File(...), bitrate_k: int = Form(1000),
           start_seconds: float = Form(0)):
    validate_codec("vp9", bitrate_k)
    if start_seconds < 0:
        raise HTTPException(400, "Start time must be non-negative")
    job = make_job(file)
    try:
        reference = job / "reference.mkv"
        call_ffmpeg("reference", input=str(job / "source"), output=str(reference),
                    start=start_seconds)
        duration = call_ffmpeg("probe", input=str(reference))["duration_s"]
        if abs(duration - 20) > .1:
            raise HTTPException(400, "Select a complete 20-second interval")
        results = {}
        for codec, ext in CODEC_INFO.items():
            output = job / f"battle_{codec}.{ext}"
            response = call_ffmpeg("convert", input=str(reference), output=str(output),
                                   codec=codec, bitrate_k=bitrate_k, video_only=True)
            quality = call_ffmpeg("vmaf", reference=str(reference), distorted=str(output))
            size = output.stat().st_size
            results[codec] = {"size_bytes": size, "encoding_time_s": response["encoding_time_s"],
                              "actual_kbps": round(size * 8 / duration / 1000, 2), **quality}
        return {"bitrate_k": bitrate_k, "duration_s": duration, "results": results}
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, str(error)) from error
    finally:
        shutil.rmtree(job, ignore_errors=True)


@router.get("/stream/{job_id}/{filename}")
def stream(job_id: str, filename: str):
    job = find_job(job_id)
    path = (job / filename).resolve()
    if (path.parent != job.resolve() or path.suffix not in PUBLIC_EXTENSIONS
            or not path.is_file()):
        raise HTTPException(404, "File not found")
    media_type = {".m3u8": "application/vnd.apple.mpegurl", ".ts": "video/mp2t",
                  ".mp4": "video/mp4", ".webm": "video/webm"}[path.suffix]
    return FileResponse(path, media_type=media_type)


@router.get("/player")
@router.get("/")
def player():
    return FileResponse(Path(__file__).with_name("p2_ui.html"), media_type="text/html")


@router.get("/hls.js")
def hls_script():
    return FileResponse(Path(__file__).with_name("hls.min.js"), media_type="application/javascript")
