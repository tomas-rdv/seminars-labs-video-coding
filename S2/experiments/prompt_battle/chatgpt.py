"""ChatGPT candidate for the prompt battle."""
import json
import os
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException

app = FastAPI()


@app.get("/tracks")
def tracks(source: str):
    directory = Path(os.environ["S2_MEDIA_DIR"]).resolve()
    if Path(source).name != source or "\\" in source or source in {".", ".."}:
        raise HTTPException(400, "Invalid source filename")
    path = (directory / source).resolve()
    if path.parent != directory:
        raise HTTPException(400, "Invalid source filename")
    if not path.is_file():
        raise HTTPException(404, "File not found")
    try:
        completed = subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
            capture_output=True, text=True, check=True, timeout=30,
        )
        streams = json.loads(completed.stdout)["streams"]
    except (subprocess.SubprocessError, json.JSONDecodeError, KeyError) as exc:
        raise HTTPException(422, "Unable to inspect streams") from exc
    return {"track_count": len(streams), "tracks": [
        {"index": s["index"], "type": s["codec_type"], "codec": s["codec_name"]}
        for s in streams
    ]}
