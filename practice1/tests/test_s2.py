"""Small self-contained tests, independent of the external BBB download."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import s2
from app.main import app


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.media = Path(cls.temp.name)
        cls.patch = patch.object(s2, "MEDIA", cls.media)
        cls.patch.start()
        cls.client = TestClient(app)
        s2.ffmpeg("-f", "lavfi", "-i", "testsrc2=size=128x96:rate=24",
                  "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                  "-t", 20, *s2.x264(), "-c:a", "aac", cls.media / "test.mp4")

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.temp.cleanup()

    def call(self, method, route, **params):
        response = self.client.request(method, f"/s2/{route}", params=params)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_resolution(self):
        resized = self.call("POST", "resolution", source="test.mp4", width=64, height=48)
        video = self.call("GET", "video-info", source=resized["filename"])
        self.assertEqual((video["width"], video["height"]), (64, 48))

    def test_chroma(self):
        for sampling in ("444", "422", "420"):
            encoded = self.call("POST", "chroma", source="test.mp4", sampling=sampling)
            info = self.call("GET", "video-info", source=encoded["filename"])
            self.assertEqual(info["pixel_format"], f"yuv{sampling}p")

    def test_container_tracks(self):
        encoded = self.call("POST", "container", source="test.mp4", output="four.mp4")
        info = self.call("GET", "tracks", source=encoded["filename"])
        self.assertEqual(info["track_count"], 4)
        self.assertEqual([s["codec"] for s in info["tracks"]],
                         ["h264", "aac", "mp3", "ac3"])
        self.assertEqual([s["channels"] for s in info["tracks"][1:]], [1, 2, 2])

    def test_histogram(self):
        self.call("POST", "histogram", source="test.mp4")
        self.assertGreater((self.media / "histogram.mp4").stat().st_size, 0)

    def test_gop(self):
        for bf in (0, 2):
            encoded = self.call("POST", "encode-gop", source="test.mp4", g=24, bf=bf)
            info = self.call("GET", "gop", source=encoded["filename"])
            self.assertEqual(info["frame_count"], 480)
            self.assertEqual("B" in info["type_counts"], bf > 0)

    def test_upload_and_download(self):
        with (self.media / "test.mp4").open("rb") as source:
            response = self.client.post("/s2/upload", files={
                "file": ("uploaded.mp4", source, "video/mp4")})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.client.get("/s2/download", params={
            "filename": "uploaded.mp4"}).content,
            (self.media / "test.mp4").read_bytes())
        self.assertEqual(self.client.post("/s2/upload", files={
            "file": ("uploaded.mp4", b"duplicate", "video/mp4")}).status_code, 409)

    def test_invalid_source(self):
        self.assertEqual(self.client.get("/s2/video-info",
                         params={"source": "../test.mp4"}).status_code, 400)
        self.assertEqual(self.client.get("/s2/video-info",
                         params={"source": "not-found.mp4"}).status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
