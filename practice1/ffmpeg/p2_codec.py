"""FFmpeg worker functions shared by conversion, benchmark, ladder and HLS."""
import json
import os
from pathlib import Path
import subprocess
import time

import imageio_ffmpeg

FFMPEG = os.environ.get("P2_FFMPEG") or imageio_ffmpeg.get_ffmpeg_exe()
FFPROBE = os.environ.get("P2_FFPROBE", "ffprobe")
CODECS = {
    "vp8": ("webm", ["-c:v", "libvpx", "-deadline", "good", "-cpu-used", "4"], "libvorbis"),
    "vp9": ("webm", ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "4"], "libopus"),
    "h265": ("mp4", ["-c:v", "libx265", "-preset", "fast"], "aac"),
    "av1": ("mp4", ["-c:v", "libaom-av1", "-cpu-used", "6"], "aac"),
    "h264": ("mp4", ["-c:v", "libx264", "-preset", "fast"], "aac"),
}


def run(*args, cwd=None):
    command = [FFMPEG, "-hide_banner", "-nostdin", "-y", *map(str, args)]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return result.stdout + result.stderr


def probe(path):
    result = subprocess.run(
        [FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def convert_video(source, output, codec, bitrate_k, height=None, video_only=False,
                  segment_seconds=None):
    """Use one encoder path for normal conversion, benchmark and ladder."""
    extension, options, audio_codec = CODECS[codec]
    if Path(output).suffix != "." + extension:
        raise ValueError("Container does not match the codec")
    scale = f"scale=-2:{height}" if height else "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    args = ["-v", "error", "-i", source, "-map", "0:v:0",
            "-vf", scale + ",format=yuv420p", *options,
            "-b:v", f"{bitrate_k}k", "-threads", "4"]
    # Audio is excluded from the codec comparison; optional in regular videos.
    if video_only:
        args += ["-an", "-minrate", f"{bitrate_k}k",
                 "-maxrate", f"{bitrate_k}k", "-bufsize", f"{2 * bitrate_k}k"]
    else:
        args += ["-map", "0:a:0?", "-c:a", audio_codec, "-b:a", "128k"]
    if codec in ("h264", "h265"):
        args += ["-movflags", "+faststart"]
    if codec == "h265":
        x265 = "pools=4:frame-threads=2"
        if video_only:
            x265 += f":strict-cbr=1:vbv-maxrate={bitrate_k}:vbv-bufsize={2 * bitrate_k}"
        args += ["-tag:v", "hvc1", "-x265-params", x265]
    if segment_seconds:
        args += ["-force_key_frames", f"expr:gte(t,n_forced*{segment_seconds})",
                 "-sc_threshold", "0", "-maxrate", f"{bitrate_k}k",
                 "-bufsize", f"{2 * bitrate_k}k"]
    start = time.perf_counter()
    run(*args, output)
    return round(time.perf_counter() - start, 4)


def make_reference(source, output, start=0, duration=20):
    run("-v", "error", "-ss", start, "-i", source, "-t", duration,
        "-map", "0:v:0", "-an",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
        "-c:v", "ffv1", output)


def quality_metrics(reference, distorted):
    """VMAF requires same size, frame rate and frame alignment."""
    reference, distorted = Path(reference).resolve(), Path(distorted).resolve()
    log = distorted.parent / (distorted.stem + "_vmaf.json")
    # Using a local filename avoids FFmpeg filter escaping for arbitrary paths.
    try:
        run("-v", "error", "-i", distorted, "-i", reference,
            "-filter_complex",
            "[0:v]settb=AVTB,setpts=PTS-STARTPTS[d];"
            "[1:v]settb=AVTB,setpts=PTS-STARTPTS[r];"
            f"[d][r]libvmaf=log_fmt=json:log_path={log.name}:n_threads=4",
            "-an", "-f", "null", "-", cwd=distorted.parent)
        result = json.loads(log.read_text())
        return {"vmaf": round(result["pooled_metrics"]["vmaf"]["mean"], 4)}
    finally:
        log.unlink(missing_ok=True)


def package_rendition(source, output_dir, index, segment_seconds=4):
    """Segment an already encoded, keyframe-aligned H.264 rendition."""
    output_dir = Path(output_dir)
    playlist = output_dir / f"stream_{index}.m3u8"
    run("-v", "error", "-i", source, "-map", "0:v:0", "-map", "0:a:0?",
        "-c", "copy", "-f", "hls", "-hls_time", segment_seconds,
        "-hls_playlist_type", "vod", "-hls_flags", "independent_segments",
        "-hls_segment_filename", output_dir / f"stream_{index}_%03d.ts", playlist)
    streams = probe(source)["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    return {"playlist": playlist.name, "width": video["width"],
            "height": video["height"],
            "audio": any(s["codec_type"] == "audio" for s in streams)}


def stream_info(path):
    data = probe(path)
    return {"duration_s": float(data["format"]["duration"]),
            "size_bytes": int(data["format"]["size"]),
            "streams": [{k: s.get(k) for k in ("codec_type", "codec_name", "width", "height",
                                                "sample_rate", "channels")}
                        for s in data["streams"]]}
