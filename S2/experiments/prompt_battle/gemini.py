from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query

app = FastAPI()


def _get_media_root() -> Path:
    raw_dir = os.environ.get("S2_MEDIA_DIR", ".")
    return Path(raw_dir).resolve()


def _resolve_safe_source(media_root: Path, source: str) -> Path:
    if not source or source.strip() == "" or "\x00" in source:
        raise HTTPException(status_code=400, detail="Invalid source filename")

    source_path = Path(source)
    if source_path.is_absolute():
        raise HTTPException(status_code=400, detail="Path traversal is not allowed")

    if ".." in source_path.parts:
        raise HTTPException(status_code=400, detail="Path traversal is not allowed")

    candidate = (media_root / source_path).resolve()
    try:
        candidate.relative_to(media_root)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Path traversal is not allowed") from exc

    if candidate == media_root:
        raise HTTPException(status_code=400, detail="Invalid source filename")

    return candidate


def _probe_streams(file_path: Path) -> list[dict[str, Any]]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-print_format",
        "json",
        str(file_path),
    ]
    try:
        proc = subprocess.run(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise HTTPException(status_code=422, detail=f"ffprobe failed: {exc}") from exc

    if proc.returncode != 0:
        raise HTTPException(status_code=422, detail="ffprobe failed to inspect media")

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="ffprobe returned invalid JSON") from exc

    streams = payload.get("streams")
    if not isinstance(streams, list):
        raise HTTPException(status_code=422, detail="ffprobe output missing streams")

    return streams


@app.get("/tracks")
def get_tracks(source: str = Query(..., min_length=1)) -> dict[str, Any]:
    media_root = _get_media_root()
    target = _resolve_safe_source(media_root, source)

    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    raw_streams = _probe_streams(target)
    tracks: list[dict[str, Any]] = []
    for fallback_idx, stream in enumerate(raw_streams):
        if not isinstance(stream, dict):
            continue
        index_val = stream.get("index", fallback_idx)
        try:
            index_int = int(index_val)
        except (TypeError, ValueError):
            index_int = fallback_idx

        codec_type = stream.get("codec_type")
        codec_name = stream.get("codec_name")
        tracks.append(
            {
                "index": index_int,
                "type": codec_type if isinstance(codec_type, str) else "",
                "codec": codec_name if isinstance(codec_name, str) else "",
            }
        )

    return {
        "track_count": len(tracks),
        "tracks": tracks,
    }