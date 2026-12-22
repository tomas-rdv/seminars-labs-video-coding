from http.server import BaseHTTPRequestHandler, HTTPServer
import subprocess
import json
import os
import re


def run_ffmpeg(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr}")
    return result.stderr


# ------------------------------------------------------------------
# P1 helpers (battle mode: JPEG vs JPEG2000)
# ------------------------------------------------------------------

def encode(input_path, output_path, codec, quality):
    if codec == "jpeg":
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", input_path,
               "-q:v", str(quality), output_path]
        run_ffmpeg(cmd)
    elif codec == "jpeg2000":
        png_path = input_path + ".conv.png"
        run_ffmpeg(["ffmpeg", "-y", "-v", "error", "-i", input_path, png_path])
        try:
            subprocess.run(
                ["opj_compress", "-i", png_path, "-o", output_path, "-r", str(quality)],
                check=True, capture_output=True
            )
        finally:
            if os.path.exists(png_path):
                os.remove(png_path)
    else:
        raise ValueError(f"Unknown codec: {codec}")


def encode_to_target_size(input_path, output_path, codec, target_bytes):
    if codec == "jpeg":
        q_low, q_high = 2, 31
    else:
        q_low, q_high = 1, 300
    best_q = (q_low + q_high) // 2
    best_diff = float("inf")
    for _ in range(7):
        q = (q_low + q_high) // 2
        encode(input_path, output_path, codec, q)
        size = os.path.getsize(output_path)
        diff = abs(size - target_bytes)
        if diff < best_diff:
            best_diff = diff
            best_q = q
        if size > target_bytes:
            q_low = q + 1
        else:
            q_high = q - 1
        if q_low > q_high:
            break
    encode(input_path, output_path, codec, best_q)


def measure(original, compressed):
    # Both inputs must have the same dimensions; force both to even sizes first.
    scale = "scale=trunc(iw/2)*2:trunc(ih/2)*2"

    out = run_ffmpeg(["ffmpeg", "-i", original, "-i", compressed,
                      "-filter_complex",
                      f"[0:v]{scale}[r];[1:v]{scale}[d];[d][r]psnr",
                      "-f", "null", "-"])
    psnr_match = re.search(r"average:([\d.]+)", out)
    psnr = float(psnr_match.group(1)) if psnr_match else None

    out = run_ffmpeg(["ffmpeg", "-i", original, "-i", compressed,
                      "-filter_complex",
                      f"[0:v]{scale}[r];[1:v]{scale}[d];[d][r]ssim",
                      "-f", "null", "-"])
    ssim_match = re.search(r"All:([\d.]+)", out)
    ssim = float(ssim_match.group(1)) if ssim_match else None

    return psnr, ssim


# ------------------------------------------------------------------
# P2 helpers (convert, quality, hls)
# ------------------------------------------------------------------

from p2_codec import (
    convert_video, quality_metrics, make_reference, package_rendition, stream_info
)


# ------------------------------------------------------------------
# HTTP handler dispatches by mode
# ------------------------------------------------------------------

class FFmpegHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        data = json.loads(self.rfile.read(length))
        mode = data.get("mode", "chroma")

        try:
            if mode == "chroma":
                run_ffmpeg(["ffmpeg", "-y", "-v", "error",
                            "-i", data["input"],
                            "-pix_fmt", data["pixel_format"],
                            data["output"]])
                self._send(200, b"Success")

            elif mode == "battle":
                codec = data["codec"]
                target_bytes = int(data["target_size_kb"]) * 1024
                encode_to_target_size(data["input"], data["output"], codec, target_bytes)
                size = os.path.getsize(data["output"])
                psnr, ssim = measure(data["input"], data["output"])
                self._send_json({"size": size, "psnr": psnr, "ssim": ssim})

            elif mode == "convert":
                elapsed = convert_video(
                    data["input"], data["output"], data["codec"],
                    data["bitrate_k"], data.get("height"),
                    data.get("video_only", False), data.get("segment_seconds"),
                )
                self._send_json({"encoding_time_s": elapsed})

            elif mode == "vmaf":
                metrics = quality_metrics(data["reference"], data["distorted"])
                self._send_json(metrics)

            elif mode == "reference":
                make_reference(data["input"], data["output"], data.get("start", 0))
                self._send_json({"status": "ok"})

            elif mode == "package":
                self._send_json(package_rendition(
                    data["input"], data["output_dir"], data["index"]
                ))

            elif mode == "probe":
                try:
                    self._send_json(stream_info(data["input"]))
                except subprocess.CalledProcessError:
                    self._send(422, b"Invalid or unsupported media")

            else:
                self._send(400, b"Unknown mode")

        except Exception as e:
            import traceback
            print(f"ERROR in mode={mode}: {e}", flush=True)
            traceback.print_exc()
            self._send(500, f"Error: {e}".encode())

    def _send(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, obj):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 9000), FFmpegHandler)
    print("FFmpeg server listening on port 9000", flush=True)
    server.serve_forever()
