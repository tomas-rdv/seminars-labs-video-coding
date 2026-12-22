"""Compare the initial draft and the context-aligned implementation."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "practice1"))
sys.path.insert(0, str(Path(__file__).parent))

from ex1_before import app as before_app
from app.main import app as after_app
from app import s2

with tempfile.TemporaryDirectory() as temp:
    directory = Path(temp)
    source = directory / "input.mp4"
    s2.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=128x96:rate=24",
              "-t", 1, *s2.x264(), source)
    before = TestClient(before_app, raise_server_exceptions=False)
    after = TestClient(after_app, raise_server_exceptions=False)
    with patch.object(s2, "MEDIA", directory):
        a = before.get("/resolution", params={
            "input_path": str(source), "output_path": str(directory / "before.mp4"),
            "width": 64, "height": 48})
        b = after.post("/s2/resolution", params={
            "source": "input.mp4", "output": "after.mp4", "width": 64, "height": 48})
        a_invalid = before.get("/resolution", params={
            "input_path": str(source), "output_path": str(directory / "before.mp4"),
            "width": 63, "height": 48})
        b_invalid = after.post("/s2/resolution", params={
            "source": "input.mp4", "output": "after.mp4", "width": 63, "height": 48})
        result = {
            "comparison_scope": "Initial draft vs context-aligned revision, same ChatGPT session; not isolated agent runs.",
            "before": {"valid_request_status": a.status_code,
                       "odd_width_status": a_invalid.status_code,
                       "uses_media_filename_policy": False, "shared_error_handling": False},
            "after": {"valid_request_status": b.status_code,
                      "odd_width_status": b_invalid.status_code,
                      "uses_media_filename_policy": True, "shared_error_handling": True},
        }
        assert a.status_code == b.status_code == 200
        assert b_invalid.status_code == 400
        (ROOT / "evidence" / "ex1_comparison.json").write_text(
            json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
