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

CODEC_FFMPEG = {
    "vp8":  ["-c:v", "libvpx",     "-c:a", "libvorbis"],
    "vp9":  ["-c:v", "libvpx-vp9", "-c:a", "libopus"],
    "h265": ["-c:v", "libx265",    "-c:a", "aac"],
    "av1":  ["-c:v", "libaom-av1", "-cpu-used", "8", "-c:a", "aac"],
}


def convert_video(input_path, output_path, codec, bitrate_k, height=None):
    args = ["ffmpeg", "-y", "-v", "error", "-i", input_path]
    if height:
        args += ["-vf", f"scale=-2:{height}"]
    else:
        # ensure even dimensions (required by yuv420p encoders like x265/libaom)
        args += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    args += CODEC_FFMPEG[codec] + ["-b:v", f"{bitrate_k}k", output_path]
    run_ffmpeg(args)


def quality_metrics(reference, distorted):
    """
    alpine's ffmpeg is not built with --enable-libvmaf, so we fall back
    to PSNR + SSIM, which are standard FFmpeg filters.
    """
    psnr, ssim = measure(reference, distorted)
    return {"psnr": psnr, "ssim": ssim}


def build_hls(input_path, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", input_path,
        "-filter_complex",
        "[0:v]split=4[v1][v2][v3][v4];"
        "[v1]scale=-2:1080[v1o];"
        "[v2]scale=-2:720[v2o];"
        "[v3]scale=-2:480[v3o];"
        "[v4]scale=-2:360[v4o]",
        "-map", "[v1o]", "-c:v:0", "libx264", "-b:v:0", "5000k",
        "-map", "[v2o]", "-c:v:1", "libx264", "-b:v:1", "3000k",
        "-map", "[v3o]", "-c:v:2", "libx264", "-b:v:2", "1500k",
        "-map", "[v4o]", "-c:v:3", "libx264", "-b:v:3", "800k",
        "-map", "a:0?", "-c:a", "aac", "-b:a", "128k",
        "-var_stream_map", "v:0,a:0 v:1,a:0 v:2,a:0 v:3,a:0",
        "-master_pl_name", "master.m3u8",
        "-f", "hls", "-hls_time", "4", "-hls_playlist_type", "vod",
        "-hls_segment_filename", f"{output_dir}/stream_%v_%03d.ts",
        f"{output_dir}/stream_%v.m3u8",
    ]
    run_ffmpeg(cmd)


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
                convert_video(data["input"], data["output"],
                              data["codec"], data["bitrate_k"],
                              data.get("height"))
                self._send(200, b"Success")

            elif mode == "vmaf":
                metrics = quality_metrics(data["reference"], data["distorted"])
                self._send_json(metrics)

            elif mode == "hls":
                build_hls(data["input"], data["output_dir"])
                self._send(200, b"Success")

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


server = HTTPServer(("0.0.0.0", 9000), FFmpegHandler)
print("FFmpeg server listening on port 9000", flush=True)
server.serve_forever()