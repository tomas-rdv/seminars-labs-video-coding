import os
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile, copyfileobj
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse


router = APIRouter(prefix="/s2", tags=["MPEG-4"])

# Docker and Python use the same folder for the input and output videos.
MEDIA = Path(os.environ.get("S2_MEDIA_DIR", Path(__file__).resolve().parents[1] / "media"))
MEDIA.mkdir(parents=True, exist_ok=True)

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm"}


# COMMON FUNCTIONS (used in different exercises)

def media_path(name, must_exist=True):
    # Only use files inside the media folder.
    if not name or Path(name).name != name or name in (".", "..") or "\\" in name:
        raise HTTPException(400, "Use a filename inside media/")

    path = MEDIA / name

    if path.resolve().parent != MEDIA.resolve():
        raise HTTPException(400, "The file must be inside media/")

    if must_exist and not path.is_file():
        raise HTTPException(404, f"File not found: {name}")

    return path


def video_input(name):
    path = media_path(name)

    if path.suffix.lower() not in VIDEO_EXTENSIONS:
        raise HTTPException(400, "Expected a supported video file")

    return path


def output_file(name, source, suffix=".mp4"):
    path = media_path(name, must_exist=False)

    # Do not overwrite the original video.
    if path.resolve() == source.resolve() or path.suffix.lower() != suffix:
        raise HTTPException(400, f"Output must be a different {suffix} file")

    return path


def run(command):
    # Run a terminal command from Python.
    try:
        process = subprocess.run(
            command, capture_output=True, text=True, check=True, timeout=600
        )
        return process.stdout

    except FileNotFoundError:
        raise HTTPException(503, f"Missing executable: {command[0]}")

    except subprocess.TimeoutExpired:
        raise HTTPException(504, "The command took too long")

    except subprocess.CalledProcessError as error:
        raise HTTPException(422, error.stderr.strip()[-2000:])


def ffmpeg(*args):
    # -y allows us to replace an output file when repeating an exercise.
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    command += [str(arg) for arg in args]
    run(command)


def probe(path, *args):
    # FFprobe returns the video information in JSON format.
    command = ["ffprobe", "-v", "error", *args, "-of", "json", str(path)]
    return json.loads(run(command))


def result(path):
    return {"filename": path.name, "size_bytes": path.stat().st_size}


def x264(pixel_format="yuv420p"):
    # Use the same encoding settings for all comparisons.
    return ["-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-threads", "2", "-pix_fmt", pixel_format]


# EXERCISE 2: RESOLUTION

@router.post("/resolution")
def resolution(source: str, width: int = Query(gt=0, le=4096),
               height: int = Query(gt=0, le=4096),
               output: str = "resolution.mp4"):

    input_video = video_input(source)
    output_video = output_file(output, input_video)

    # YUV 4:2:0 needs even dimensions when encoding with H.264.
    if width % 2 != 0 or height % 2 != 0:
        raise HTTPException(400, "Width and height must be even")

    # Change the width and height with the scale filter.
    ffmpeg("-i", input_video, "-map", "0:v:0", "-map", "0:a:0?",
           "-vf", f"scale={width}:{height},setsar=1",
           *x264(), "-c:a", "aac", output_video)

    info = result(output_video)
    info["width"] = width
    info["height"] = height
    return info


# EXERCISE 3: CHROMA SUBSAMPLING

@router.post("/chroma")
def chroma(source: str, sampling: Literal["444", "422", "420"],
           output: str | None = None):

    formats = {
        "444": "yuv444p",
        "422": "yuv422p",
        "420": "yuv420p"
    }

    input_video = video_input(source)

    if output is None:
        output = f"chroma_{sampling}.mp4"

    output_video = output_file(output, input_video)
    pixel_format = formats[sampling]

    # Remove audio so we compare only video file sizes.
    ffmpeg("-i", input_video, "-map", "0:v:0", "-an",
           *x264(pixel_format), output_video)

    info = result(output_video)
    info["pixel_format"] = pixel_format
    return info


# EXERCISE 4: VIDEO INFORMATION

@router.get("/video-info")
def video_info(source: str):
    input_video = video_input(source)
    data = probe(input_video, "-show_streams", "-show_format")

    # Find the video track (the file can also contain audio).
    video = None

    for stream in data["streams"]:
        if stream["codec_type"] == "video":
            video = stream
            break

    if video is None:
        raise HTTPException(422, "No video stream found")

    # FFprobe returns the frame rate as a fraction, for example "24/1".
    numerator, denominator = video.get("avg_frame_rate", "0/0").split("/")
    fps = None
    if int(denominator) != 0:
        fps = int(numerator) / int(denominator)

    return {
        "codec": video.get("codec_name"),
        "profile": video.get("profile"),
        "level": video.get("level"),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": fps,
        "pixel_format": video.get("pix_fmt"),
        "video_bitrate": video.get("bit_rate"),
        "duration": data["format"].get("duration"),
        "container": data["format"].get("format_name")
    }


# EXERCISE 5: THE BBB CONTAINER

@router.post("/container")
def container(source: str, start: float = Query(default=0, ge=0),
              output: str = "bbb_20s.mp4"):

    input_video = video_input(source)
    output_video = output_file(output, input_video)

    # Prepare the names of the three separate audio files.
    aac_output = output_file(output_video.stem + "_mono.m4a", input_video, ".m4a")
    mp3_output = output_file(output_video.stem + "_stereo.mp3", input_video, ".mp3")
    ac3_output = output_file(output_video.stem + "_audio.ac3", input_video, ".ac3")

    # The temporary folder is removed when the exercise is finished.
    with TemporaryDirectory(dir=MEDIA) as folder:
        folder = Path(folder)
        video = folder / "clip.mp4"
        aac = folder / "audio.m4a"
        mp3 = folder / "audio.mp3"
        ac3 = folder / "audio.ac3"

        # Cut 20 seconds of video without audio.
        ffmpeg("-ss", start, "-i", input_video, "-t", 20,
               "-map", "0:v:0", "-an", *x264(), video)

        # AAC mono, 128 kbps.
        ffmpeg("-ss", start, "-i", input_video, "-t", 20,
               "-map", "0:a:0", "-vn", "-c:a", "aac",
               "-ac", 1, "-b:a", "128k", aac)

        # MP3 stereo, lower bitrate (64 kbps).
        ffmpeg("-ss", start, "-i", input_video, "-t", 20,
               "-map", "0:a:0", "-vn", "-c:a", "libmp3lame",
               "-ac", 2, "-b:a", "64k", mp3)

        # AC3 stereo, 192 kbps.
        ffmpeg("-ss", start, "-i", input_video, "-t", 20,
               "-map", "0:a:0", "-vn", "-c:a", "ac3",
               "-ac", 2, "-b:a", "192k", ac3)

        # Combine the video and the three audio tracks in one MP4.
        # -c copy copies the streams without encoding them again.
        ffmpeg("-i", video, "-i", aac, "-i", mp3, "-i", ac3,
               "-map", "0:v:0", "-map", "1:a:0",
               "-map", "2:a:0", "-map", "3:a:0",
               "-c", "copy", "-movflags", "+faststart", output_video)

        # Save the three audio files separately as well.
        copyfile(aac, aac_output)
        copyfile(mp3, mp3_output)
        copyfile(ac3, ac3_output)

    return result(output_video)


# EXERCISE 6: TRACK COUNTER

@router.get("/tracks")
def tracks(source: str):
    input_video = video_input(source)
    data = probe(input_video, "-show_streams")
    streams = data["streams"]

    tracks = []

    for stream in streams:
        track = {
            "index": stream["index"],
            "type": stream["codec_type"],
            "codec": stream.get("codec_name"),
            "channels": stream.get("channels")
        }
        tracks.append(track)

    return {
        "track_count": len(tracks),
        "tracks": tracks
    }


# EXERCISE 7: MACROBLOCKS AND MOTION VECTORS

@router.post("/motion")
def motion(source: str, output: str = "motion.mp4"):
    input_video = video_input(source)
    output_video = output_file(output, input_video)

    # Export motion vectors and block information before reading the video.
    # codecview draws this information on each frame.
    ffmpeg("-export_side_data", "+mvs+venc_params", "-i", input_video,
           "-map", "0:v:0", "-an", "-vf", "codecview=mv=pf+bf+bb:block=1",
           *x264(), output_video)

    return result(output_video)


# EXERCISE 8: YUV HISTOGRAM

@router.post("/histogram")
def histogram(source: str, output: str = "histogram.mp4"):
    input_video = video_input(source)
    output_video = output_file(output, input_video)

    # Display the Y, U and V histograms one below the other.
    video_filter = ("format=yuv444p,histogram=components=7:"
                    "display_mode=stack:colors_mode=coloronblack")

    ffmpeg("-i", input_video, "-map", "0:v:0", "-an",
           "-vf", video_filter, *x264(), output_video)

    return result(output_video)


# EXERCISE 9: GOP EXPLORER

@router.post("/encode-gop")
def encode_gop(source: str, g: int = Query(ge=1, le=300),
               bf: int = Query(ge=0, le=16), output: str | None = None):

    input_video = video_input(source)

    if output is None:
        output = f"gop_{g}_{bf}.mp4"

    output_video = output_file(output, input_video)

    # -g sets the maximum GOP size, -bf sets the maximum consecutive B-frames.
    # Disable scene changes and adaptive B-frame selection for the comparison.
    ffmpeg("-i", input_video, "-map", "0:v:0", "-an", *x264(),
           "-g", g, "-bf", bf, "-sc_threshold", 0,
           "-x264-params", "b-adapt=0:open-gop=0", output_video)

    info = result(output_video)
    info["g"] = g
    info["bf"] = bf
    return info


@router.get("/gop")
def gop(source: str):
    input_video = video_input(source)

    data = probe(input_video, "-select_streams", "v:0", "-show_frames",
                 "-show_entries", "frame=best_effort_timestamp_time,pict_type,pkt_size,key_frame")

    frames = []
    type_counts = {}

    for index, frame in enumerate(data.get("frames", [])):

        if "pict_type" not in frame or "pkt_size" not in frame:
            continue

        frame_type = frame["pict_type"]
        timestamp = frame.get("best_effort_timestamp_time")

        if timestamp is not None:
            timestamp = float(timestamp)

        # Save the information of each frame.
        frames.append({
            "index": index,
            "timestamp_seconds": timestamp,
            "type": frame_type,
            "size_bytes": int(frame["pkt_size"]),
            "key_frame": bool(frame.get("key_frame"))
        })

        # Count how many I, P and B frames there are.
        type_counts[frame_type] = type_counts.get(frame_type, 0) + 1

    return {
        "frame_count": len(frames),
        "type_counts": type_counts,
        "frames": frames
    }


# EXTRA ENDPOINTS: UPLOAD AND DOWNLOAD

@router.post("/upload")
def upload(file: UploadFile = File(...)):
    path = media_path(file.filename or "", must_exist=False)

    if path.suffix.lower() not in VIDEO_EXTENSIONS:
        raise HTTPException(400, "Expected a supported video file")

    # "xb" creates a new file without replacing an existing one.
    try:
        target = path.open("xb")
    except FileExistsError:
        raise HTTPException(409, "A file with that name already exists")

    try:
        with target:
            copyfileobj(file.file, target)
    except Exception:
        path.unlink(missing_ok=True)
        raise

    return result(path)


@router.get("/download")
def download(filename: str):
    path = media_path(filename)

    if path.suffix.lower() not in VIDEO_EXTENSIONS | {".m4a", ".mp3", ".ac3"}:
        raise HTTPException(400, "Expected a supported media file")

    return FileResponse(path, filename=path.name)
