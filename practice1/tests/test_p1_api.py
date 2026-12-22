"""Regression tests for the original P1 API after registering the S2 router."""
import io
import subprocess
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_test_png():
    """Generate an image using the same dependency already used by P1."""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "input.png"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=32x32:rate=1", "-frames:v", "1",
                        "-threads", "1", str(path)], check=True)
        return path.read_bytes()


def test_health_and_openapi():
    assert client.get("/health").json() == {"status": "ok"}
    paths = client.get("/openapi.json").json()["paths"]
    original = {"/health", "/color/rgb-to-yuv", "/image/resize",
                "/image/chroma", "/jpeg/encode"}
    assert original <= set(paths)
    assert "/s2/resolution" in paths and "/s2/gop" in paths


def test_rgb_to_yuv():
    response = client.post("/color/rgb-to-yuv", json={"rgb": [1, 1, 1]})
    assert response.status_code == 200
    assert abs(response.json()["yuv"][0] - 1) < 1e-10
    assert client.post("/color/rgb-to-yuv", json={"rgb": [1]}).status_code == 400


def test_image_resize():
    response = client.post("/image/resize", files={
        "file": ("input.png", make_test_png(), "image/png")}, data={"factor": 2})
    assert response.status_code == 200, response.text
    # PNG header contains the dimensions (big-endian).
    assert response.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(response.content[16:20], "big") == 16
    assert int.from_bytes(response.content[20:24], "big") == 16


def test_jpeg_encode():
    response = client.post("/jpeg/encode", files={
        "file": ("input.png", make_test_png(), "image/png")}, data={"quality": 50})
    assert response.status_code == 200, response.text
    assert response.json()["compressed_size"] > 0
    assert response.json()["quality"] == 50


def test_chroma_validation():
    response = client.post("/image/chroma", files={
        "file": ("input.png", make_test_png(), "image/png")}, data={"chroma": "invalid"})
    assert response.status_code == 400
