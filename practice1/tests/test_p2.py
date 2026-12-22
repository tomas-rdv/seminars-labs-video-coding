"""API contracts and cleanup: fake worker for fast deterministic unit tests."""
from pathlib import Path
import pytest
import requests
from fastapi.testclient import TestClient
from app import p2
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(p2, "DATA_DIR", tmp_path)

    def fake_worker(mode, **payload):
        if mode in {"convert", "reference"}:
            Path(payload["output"]).write_bytes(b"encoded-video")
            return {"encoding_time_s": 0.1}
        if mode == "probe":
            return {"duration_s": 20, "size_bytes": 13,
                    "streams": [{"codec_type": "video", "codec_name": "h264",
                                 "width": 320, "height": 180}]}
        if mode == "vmaf":
            return {"vmaf": 90.0}
        if mode == "package":
            filename = f"stream_{payload['index']}.m3u8"
            Path(payload["output_dir"], filename).write_text("#EXTM3U\n")
            return {"playlist": filename, "height": 360, "width": 640, "audio": True}
        raise AssertionError(mode)

    monkeypatch.setattr(p2, "call_ffmpeg", fake_worker)
    return TestClient(app)


def upload(client, endpoint, **data):
    return client.post("/p2/" + endpoint, files={"file": ("sample.mp4", b"video")}, data=data)


def test_conversion(client):
    for codec in p2.CODEC_INFO:
        response = upload(client, "convert", codec=codec, bitrate_k=1000)
        assert response.status_code == 200 and response.content == b"encoded-video"
    assert not list(p2.DATA_DIR.iterdir())


def test_validation(client):
    assert upload(client, "convert", codec="unknown").status_code == 400
    assert upload(client, "convert", bitrate_k=0).status_code == 400
    assert client.post("/p2/convert", files={"file": ("empty.mp4", b"")}).status_code == 400
    assert upload(client, "jobs", action="unknown").status_code == 400


def test_ladder(client):
    result = upload(client, "ladder", codec="vp9").json()
    assert [r["height"] for r in result["ladder"]] == [1080, 720, 480, 360]
    for rung in result["ladder"]:
        assert client.get(rung["url"]).content == b"encoded-video"


def test_hls(client):
    result = upload(client, "hls").json()
    response = client.get(result["master"])
    assert response.status_code == 200
    assert response.text.count("#EXT-X-STREAM-INF") == 4
    assert client.get(result["master"].replace("master.m3u8", "status.json")).status_code == 404
    assert upload(client, "hls").json()["master"] != result["master"]


def test_battle(client):
    data = upload(client, "battle", bitrate_k=1000).json()
    assert set(data["results"]) == set(p2.CODEC_INFO)
    assert all(r["vmaf"] == 90 for r in data["results"].values())
    assert upload(client, "battle", start_seconds=-1).status_code == 400


@pytest.mark.parametrize("action", ["convert", "ladder", "hls"])
def test_job_progress(client, action):
    created = upload(client, "jobs", action=action).json()
    result = client.get(created["status_url"]).json()
    assert result["state"] == "complete"
    assert result["completed"] == result["total"]
    assert client.get("/p2/jobs/not-a-job").status_code == 404


def test_job_failure(client, monkeypatch):
    def failure(*args, **kwargs):
        raise RuntimeError("encoder failed")
    monkeypatch.setattr(p2, "call_ffmpeg", failure)
    created = upload(client, "jobs").json()
    result = client.get(created["status_url"]).json()
    assert result["state"] == "error"
    assert result["message"] == "encoder failed"
    assert not (p2.DATA_DIR / created["job_id"] / "source").exists()
    assert upload(client, "convert").status_code == 500
    assert upload(client, "ladder").status_code == 500
    assert upload(client, "hls").status_code == 500


def test_ui(client):
    assert "Codec Studio" in client.get("/p2/player").text
    assert client.get("/p2/hls.js").status_code == 200


def test_probe(client, monkeypatch):
    response = upload(client, "probe")
    assert response.status_code == 200
    assert response.json() == {"duration_s": 20, "size_bytes": 13,
                               "streams": [{"codec_type": "video", "codec_name": "h264",
                                            "width": 320, "height": 180}]}
    assert not list(p2.DATA_DIR.iterdir())

    def invalid(*args, **kwargs):
        raise p2.WorkerError(422, "invalid input")
    monkeypatch.setattr(p2, "call_ffmpeg", invalid)
    assert upload(client, "probe").status_code == 422
    assert not list(p2.DATA_DIR.iterdir())


def test_probe_audio_only(client, monkeypatch):
    monkeypatch.setattr(p2, "call_ffmpeg", lambda *args, **kwargs:
                        {"streams": [{"codec_type": "audio"}]})
    assert upload(client, "probe").status_code == 422
    assert not list(p2.DATA_DIR.iterdir())


@pytest.mark.parametrize("error,expected", [(requests.Timeout(), 504),
                                            (requests.ConnectionError(), 502),
                                            (p2.WorkerError(500, "failed"), 502)])
def test_probe_worker_failure(client, monkeypatch, error, expected):
    def fail(*args, **kwargs):
        raise error
    monkeypatch.setattr(p2, "call_ffmpeg", fail)
    assert upload(client, "probe").status_code == expected
    assert not list(p2.DATA_DIR.iterdir())


def test_probe_empty(client):
    assert client.post("/p2/probe", files={"file": ("empty.mp4", b"")}).status_code == 400
