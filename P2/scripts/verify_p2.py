"""Actual P2 HTTP smoke tests + browser evidence. Run from repository root."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import requests

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "P2/evidence"
API = "http://127.0.0.1:8000"


def wait_api():
    for _ in range(60):
        try:
            if requests.get(API + "/health", timeout=1).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(.5)
    raise RuntimeError("API did not start")


def post(route, source, **data):
    with source.open("rb") as file:
        response = requests.post(API + "/p2/" + route, files={"file": file},
                                 data=data, timeout=1800)
    response.raise_for_status()
    return response


def browser_demo(source):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    captures = []
    switch_log = []
    with sync_playwright() as playwright:
        executable = os.environ.get("CHROMIUM_BIN") or None
        browser = playwright.chromium.launch(executable_path=executable, headless=True,
                                               args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        page = browser.new_page(viewport={"width": 1080, "height": 780})
        page.goto(API + "/p2/player")
        page.locator("#source").set_input_files(str(source))
        page.locator("#action").select_option("hls")
        page.locator("#submit").click()
        page.wait_for_function("document.querySelector('#status').textContent === 'Ready' || !document.querySelector('#submit').disabled",
                               timeout=240000)
        assert page.locator("#status").inner_text() == "Ready", page.locator("#status").inner_text()
        page.wait_for_function("!document.querySelector('#quality').disabled", timeout=30000)
        options = page.locator("#quality option").all_text_contents()
        assert all(f"{height}p" in options for height in (1080, 720, 480, 360)), options
        page.locator("#video").evaluate("(v)=>{v.loop=true;v.currentTime=2;return v.play()}")
        # Actual manual quality switches, each confirmed by the Hls.js LEVEL_SWITCHED event.
        for resolution in ("360p", "720p", "1080p"):
            page.locator("#quality").select_option(label=resolution)
            page.wait_for_function("(res)=>document.querySelector('#current').textContent===res && document.querySelector('#video').videoHeight===parseInt(res) && document.querySelector('#video').readyState>=2",
                                   arg=resolution, timeout=30000)
            page.wait_for_timeout(500)
            switch_log.append({"selection": resolution, "playing": page.locator("#current").inner_text(),
                               "videoHeight": page.locator("#video").evaluate("v=>v.videoHeight")})
            capture = EVIDENCE / f"player_{resolution}.png"
            page.screenshot(path=str(capture))
            captures.append(capture)
        browser.close()
    frames = [Image.open(path).convert("RGB") for path in captures]
    frames[0].save(EVIDENCE / "quality_switch.gif", save_all=True, append_images=frames[1:],
                   duration=1400, loop=0)
    (EVIDENCE / "quality_switch.json").write_text(json.dumps(switch_log, indent=2))
    print("GUI and HLS playback switching:", switch_log, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Start API and worker without Docker")
    parser.add_argument("--browser", action="store_true", help="Capture actual quality switch evidence")
    parser.add_argument("--browser-only", action="store_true", help="Skip HTTP smoke tests")
    parser.add_argument("--source", type=Path, default=ROOT / "practice1/media/bbb_20s.mp4")
    args = parser.parse_args()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    processes = []
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        try:
            if args.local:
                env.update(P2_DATA_DIR=str(temp / "jobs"), P2_FFMPEG_URL="http://127.0.0.1:9000")
                worker_log = (EVIDENCE / "worker_smoke.log").open("w")
                api_log = (EVIDENCE / "api_smoke.log").open("w")
                processes = [
                    subprocess.Popen([sys.executable, "ffmpeg/server.py"], cwd=ROOT / "practice1",
                                     env=env, stdout=worker_log, stderr=subprocess.STDOUT),
                    subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
                                     cwd=ROOT / "practice1", env=env, stdout=api_log, stderr=subprocess.STDOUT)
                ]
            wait_api()
            source = args.source.resolve()
            if args.browser_only:
                browser_demo(source)
                return
            short = temp / "short.mp4"
            # Small real BBB clip for the endpoint smoke checks, independent of benchmark.
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-t", "4",
                            "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", str(short)], check=True)
            data = {}
            info = post("probe", short).json()
            assert info["streams"][0]["codec_type"] == "video"
            data["probe"] = info
            print("Probe:", info, flush=True)
            for codec, ext in (("vp8", "webm"), ("vp9", "webm"), ("h265", "mp4"), ("av1", "mp4")):
                response = post("convert", short, codec=codec, bitrate_k=1000)
                path = temp / f"{codec}.{ext}"
                path.write_bytes(response.content)
                info = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                                "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path)], text=True).strip()
                assert info == {"h265": "hevc"}.get(codec, codec)
                data[codec] = {"codec": info, "bytes": path.stat().st_size, "status": response.status_code}
                print(codec, data[codec], flush=True)
            ladder = post("ladder", short, codec="vp9").json()
            assert [r["height"] for r in ladder["ladder"]] == [1080, 720, 480, 360]
            for rung in ladder["ladder"]:
                result = requests.get(API + rung["url"], timeout=60)
                assert result.ok and len(result.content) == rung["size_bytes"]
            data["ladder"] = ladder
            print("Ladder", [(r["height"], r["size_bytes"]) for r in ladder["ladder"]], flush=True)
            hls = post("hls", short).json()
            master = requests.get(API + hls["master"], timeout=20)
            master.raise_for_status()
            assert master.text.count("#EXT-X-STREAM-INF") == 4
            (EVIDENCE / "master_playlist.txt").write_text(master.text)
            for variant in hls["ladder"]:
                base = hls["master"].rsplit("/", 1)[0]
                playlist = requests.get(API + base + "/" + variant["playlist"], timeout=20)
                assert playlist.ok and "#EXTM3U" in playlist.text
                segments = [line for line in playlist.text.splitlines() if line.endswith(".ts")]
                assert segments and requests.get(API + base + "/" + segments[0], timeout=20).ok
            data["hls"] = hls
            (EVIDENCE / "api_smoke.json").write_text(json.dumps(data, indent=2))
            print("HLS: master playlist, all four variants and segments verified", flush=True)
            if args.browser:
                browser_demo(source)
        finally:
            for process in processes:
                process.terminate()
            for process in processes:
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
