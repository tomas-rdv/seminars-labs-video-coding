"""Run HTTP endpoints against a real input clip; preserve reproducible evidence."""
import argparse
import sys
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

PRACTICE = Path(__file__).resolve().parents[1] / "practice1"
sys.path.insert(0, str(PRACTICE))
from app.main import app
from app.s2 import MEDIA, ffmpeg, probe, run, x264

EVIDENCE = Path(__file__).parent / "evidence"
EVIDENCE.mkdir(exist_ok=True)
client = TestClient(app)


def call(method, route, **params):
    response = client.request(method, f"/s2/{route}", params=params)
    if response.status_code != 200:
        raise RuntimeError(f"{route}: {response.status_code} {response.text}")
    print(f"PASS {method} /s2/{route}: HTTP 200", flush=True)
    return response.json()


def save(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, indent=2) + "\n")


def size_summary(data):
    groups = {}
    for kind, count in data["type_counts"].items():
        sizes = [f["size_bytes"] for f in data["frames"] if f["type"] == kind]
        groups[kind] = {"count": count, "mean_size_bytes": round(sum(sizes) / count, 2)}
    return {"frames": data["frame_count"], "sequence_first_60": "".join(
        f["type"] for f in data["frames"][:60]), "types": groups}


def frame_md5(path, *, side_data=None, vf=None):
    cmd = ["ffmpeg", "-v", "error"]
    if side_data:
        cmd += ["-export_side_data", side_data]
    cmd += ["-ss", "5", "-i", str(path), "-frames:v", "1", "-an"]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-f", "md5", "-"]
    return run(cmd).strip()


def verify(source, start, label):
    src = MEDIA / source
    save("source.json", {
        "source": source, "label": label, "start_seconds": start,
        "ffmpeg_version": run(["ffmpeg", "-version"]).splitlines()[0],
        "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
        "video_info": call("GET", "video-info", source=source),
    })

    # Exercise 5 first: use the same precisely trimmed scene for all comparisons.
    container = call("POST", "container", source=source, start=start,
                     output="bbb_20s.mp4")
    clip = container["filename"]
    clip_path = MEDIA / clip
    container_probe = probe(clip_path, "-show_streams", "-show_format")
    save("ex5_ffprobe.json", container_probe)
    assert abs(float(container_probe["format"]["duration"]) - 20) < 0.1
    track_data = call("GET", "tracks", source=clip)
    save("ex6_tracks.json", track_data)
    assert track_data["track_count"] == 4
    assert [s["codec"] for s in track_data["tracks"]] == ["h264", "aac", "mp3", "ac3"]
    assert [s["channels"] for s in track_data["tracks"][1:]] == [1, 2, 2]

    res = call("POST", "resolution", source=clip, width=160, height=90)
    info = call("GET", "video-info", source=res["filename"])
    assert (info["width"], info["height"]) == (160, 90)
    save("ex2_resolution.json", {"endpoint": res, "ffprobe": info})
    save("ex4_video_info.json", call("GET", "video-info", source=clip))

    chroma = []
    for sampling, expected in (("444", "yuv444p"), ("422", "yuv422p"), ("420", "yuv420p")):
        row = call("POST", "chroma", source=clip, sampling=sampling)
        row["verified_pixel_format"] = call("GET", "video-info",
                                           source=row["filename"])["pixel_format"]
        assert row["verified_pixel_format"] == expected
        chroma.append(row)
    save("ex3_chroma.json", chroma)

    # Exercise 7: execute the initial incomplete command and test corrected
    # decoding metadata against a baseline frame and individual overlays.
    first_filter = "codecview=mv=pf+bf+bb:block=1"
    ffmpeg("-i", clip_path, "-map", "0:v:0", "-an",
           "-vf", first_filter, *x264(), MEDIA / "motion_first.mp4")
    motion = call("POST", "motion", source=clip)
    assert (MEDIA / motion["filename"]).stat().st_size > 0
    hashes = {
        "no_filter": frame_md5(clip_path),
        "first_filter_without_export": frame_md5(clip_path, vf=first_filter),
        "corrected_both": frame_md5(clip_path, side_data="+mvs+venc_params", vf=first_filter),
        "motion_vectors_only": frame_md5(clip_path, side_data="+mvs", vf="codecview=mv=pf+bf+bb"),
        "blocks_only": frame_md5(clip_path, side_data="+venc_params", vf="codecview=block=1"),
    }
    assert hashes["no_filter"] == hashes["first_filter_without_export"]
    assert hashes["no_filter"] != hashes["motion_vectors_only"]
    assert hashes["no_filter"] != hashes["blocks_only"]
    assert hashes["no_filter"] != hashes["corrected_both"]
    save("ex7_motion.json", {"endpoint": motion, "frame_5s_md5": hashes})
    ffmpeg("-ss", 5, "-i", MEDIA / motion["filename"], "-frames:v", 1,
           "-update", 1, EVIDENCE / "ex7_motion.png")
    ffmpeg("-ss", 5, "-i", clip_path, "-frames:v", 1,
           "-update", 1, EVIDENCE / "ex7_original.png")

    hist = call("POST", "histogram", source=clip)
    ffmpeg("-ss", 5, "-i", MEDIA / hist["filename"],
           "-frames:v", 1, "-update", 1, EVIDENCE / "ex8_histogram.png")
    save("ex8_histogram.json", {"endpoint": hist,
         "ffprobe": call("GET", "video-info", source=hist["filename"])})

    comparisons = []
    for g, bf in ((12, 0), (12, 2), (48, 0), (48, 2)):
        encoded = call("POST", "encode-gop", source=clip, g=g, bf=bf)
        data = call("GET", "gop", source=encoded["filename"])
        assert data["frame_count"] > 0
        assert ("B" in data["type_counts"]) == (bf > 0)
        save(f"ex9_gop_{g}_{bf}.json", data)
        comparisons.append({**encoded, **size_summary(data)})
    save("ex9_comparison.json", comparisons)

    assert client.get("/s2/video-info", params={"source": "../bbb.mp4"}).status_code == 400
    assert client.get("/s2/video-info", params={"source": "missing.mp4"}).status_code == 404
    assert client.post("/s2/resolution", params={"source": clip, "width": 161,
                        "height": 90}).status_code == 400
    print("PASS input validation (traversal, missing file, odd dimensions)")
    print("ALL ENDPOINT CHECKS PASSED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="bbb.mp4")
    parser.add_argument("--start", type=float, default=60)
    parser.add_argument("--label", default="Big Buck Bunny (Blender official 320x180 release)")
    args = parser.parse_args()
    verify(args.source, args.start, args.label)
