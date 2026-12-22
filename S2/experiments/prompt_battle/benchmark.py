"""Test either AI's candidate against the same real files and assertions."""
import importlib.util
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
candidate = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location("candidate", candidate)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
client = TestClient(module.app, raise_server_exceptions=False)
checks = {}
started = time.perf_counter()
with patch.dict(os.environ, {"S2_MEDIA_DIR": str(ROOT.parent / "practice1" / "media")}):
    response = client.get("/tracks", params={"source": "bbb_20s.mp4"})
    checks["four_tracks"] = response.status_code == 200 and response.json() == {
        "track_count": 4, "tracks": [
            {"index": 0, "type": "video", "codec": "h264"},
            {"index": 1, "type": "audio", "codec": "aac"},
            {"index": 2, "type": "audio", "codec": "mp3"},
            {"index": 3, "type": "audio", "codec": "ac3"}]}
    response = client.get("/tracks", params={"source": "chroma_420.mp4"})
    checks["one_track"] = response.status_code == 200 and response.json() == {
        "track_count": 1, "tracks": [{"index": 0, "type": "video", "codec": "h264"}]}
    checks["traversal"] = client.get(
        "/tracks", params={"source": "../bbb.mp4"}).status_code == 400
    checks["missing"] = client.get(
        "/tracks", params={"source": "missing.mp4"}).status_code == 404
    invalid_path = ROOT.parent / "practice1" / "media" / "invalid_battle.mp4"
    if invalid_path.exists():
        raise FileExistsError(invalid_path)
    try:
        invalid_path.write_text("not a video")
        checks["malformed_media"] = client.get(
            "/tracks", params={"source": invalid_path.name}).status_code == 422
    finally:
        invalid_path.unlink()
data = {
    "candidate": candidate.name,
    "nonblank_lines": sum(bool(line.strip()) for line in candidate.read_text().splitlines()),
    "tests_passed": sum(checks.values()),
    "tests_total": len(checks),
    "checks": checks,
    "test_runtime_seconds": round(time.perf_counter() - started, 3),
}
print(json.dumps(data, indent=2))
(ROOT / "evidence" / f"ex10_{candidate.stem}.json").write_text(json.dumps(data, indent=2) + "\n")
