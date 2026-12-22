"""Make the three-minute captioned demo from measured evidence and real outputs."""
from pathlib import Path
import subprocess
import tempfile
import argparse

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "P2/evidence"
MEDIA = ROOT / "practice1/media/p2_benchmark"
W, H = 1280, 720
BG, FG, MUTED, ACCENT = "#111417", "#e8eff4", "#a3b2bb", "#a9ef72"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size, bold=False):
    for path in (BOLD if bold else FONT, "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def frame(tag, title, lines=(), visual=None):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((55, 37), "MONSTER. API", font=font(22, True), fill=ACCENT)
    d.text((W-55, 39), tag, font=font(19), fill=MUTED, anchor="ra")
    d.line((55, 82, W-55, 82), fill="#35434c", width=2)
    d.text((55, 105), title, font=font(46, True), fill=FG)
    if visual:
        original = Image.open(visual).convert("RGB")
        original.thumbnail((850, 495))
        im.paste(original, (W-55-original.width, 185))
        x = 55
        y = 225
        for line in lines:
            for j, part in enumerate(line.split("\n")):
                d.text((x, y), part, font=font(23, j == 0), fill=FG if j == 0 else MUTED)
                y += 37
            y += 28
    else:
        y = 220
        for line in lines:
            parts = line.split("\n")
            d.text((55, y), parts[0], font=font(34, True), fill=ACCENT)
            y += 52
            for part in parts[1:]:
                d.text((55, y), part, font=font(26), fill=FG)
                y += 39
            y += 27
    d.text((55, H-30), "P2  /  Video Coding", font=font(16), fill=MUTED)
    return im


def render_image(im, duration, path, temp):
    source = temp / "card.png"
    im.save(source)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(source),
                    "-t", str(duration), "-r", "24", "-vf", "format=yuv420p",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
                    "-an", str(path)], check=True)


def codec_grid(path):
    names = ["vp8.webm", "vp9.webm", "h265.mp4", "av1.mp4"]
    args = ["ffmpeg", "-v", "error", "-y"]
    for name in names:
        args += ["-i", str(MEDIA / name)]
    filters = []
    for i, label in enumerate(["VP8 | VMAF 98.36", "VP9 | VMAF 98.51",
                               "H.265 | VMAF 87.91", "AV1 | VMAF 88.16"]):
        filters.append(f"[{i}:v]scale=640:360,fps=24,drawbox=x=0:y=0:w=640:h=42:color=black@0.7:t=fill,"
                       f"drawtext=fontfile={BOLD}:text='{label}':x=16:y=9:fontsize=23:fontcolor=white[v{i}]")
    filters.append("[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|640_0|0_360|640_360,format=yuv420p[out]")
    args += ["-filter_complex_threads", "1", "-filter_complex", ";".join(filters),
             "-map", "[out]", "-t", "20", "-c:v", "libx264", "-preset", "fast",
             "-crf", "24", "-an", str(path)]
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "practice1/media/P2_Monster_API_Demo.mp4")
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        clips = []
        def card(seconds, tag, title, lines=(), visual=None):
            path = temp / f"{len(clips):02}.mp4"
            render_image(frame(tag,title,lines,visual), seconds, path, temp)
            clips.append(path)
        card(12,"S1 / P1 / S2 / P2","From pixels to playback.",
             ["The Monster API\nOne FastAPI service, four video codecs, adaptive streaming.",
              "The final chapter\nCodec Wars • encoding ladder • HLS • agent evaluation"])
        card(14,"Architecture","One API. Two containers.",
             ["FastAPI\nUpload → job → JSON request",
              "FFmpeg worker\nEncode → package → output in the shared volume",
              "Codec Studio\nPoll job status → play or download"])
        card(20,"Exercise 2 & 6","Upload. Encode. Play.",
             ["Four codecs\nVP8 / VP9 / H.265 / AV1","Real job progress\nCompleted encoding stages","Verified conversions\nHTTP 200 for all four"], E/"player_720p.png")
        grid = temp / f"{len(clips):02}.mp4"
        codec_grid(grid); clips.append(grid)
        # Chart uses the actual benchmark.
        card(18,"Exercise 3","Codec Wars — measured.",
             ["20 s of BBB\n320×180 · 24 fps","1,000 kbps target\nNo audio · VMAF","Three metrics\nSize · time · quality"], E/"codec_wars.png")
        card(15,"Exercise 3","A codec is a trade-off.",
             ["VP8: 1.75 s / VMAF 98.36\nVP9: 6.98 s / VMAF 98.51",
              "AV1: 21.88 s / VMAF 88.16\nActual bitrates differ; this is one test, not a universal ranking.",
              "Measure before deciding."])
        card(17,"Exercise 4","One source. Four renditions.",
             ["1080p  —  5,000 kbps\n720p    —  3,000 kbps",
              "480p    —  1,500 kbps\n360p    —     800 kbps",
              "Same encoder method\nEach HLS rendition uses keyframes aligned every four seconds."])
        for sec, res in ((6,"360p"),(6,"720p"),(7,"1080p")):
            card(sec,"Exercise 5 · actual playback",f"Switch to {res}.",
                 ["Selected quality",res,"Decoded resolution",res],E/f"player_{res}.png")
        card(16,"Exercise 5 & 6","Adaptive streaming.",
             ["Master playlist\nFour media playlists","Automatic or manual\nSwitch quality in the player","Downloaded segments\nVerified by HTTP tests"],E/"player_1080p.png")
        card(14,"Exercise 7","AI reviews AI.",
             ["Feature: inspect source metadata\nA second agent reviewed the local patch.",
              "Before: worker failure → 422\nAfter: invalid video → 422 · worker failure → 502 · timeout → 504",
              "GitHub PR publication is still pending."])
        card(10,"Exercise 8 & 9","Verify, then merge.",
             ["216 → 207 lines of Python\n93% line coverage before and after",
              "31 tests passed\nP1 + S2 + P2 regression suite"])
        card(5,"P2","MONSTER. API",["Transcode. Stream. Verify."])
        concat = temp / "concat.txt"
        concat.write_text("".join(f"file '{path}'\n" for path in clips))
        subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(concat),
                        "-c:v","libx264","-preset","fast","-crf","25","-pix_fmt","yuv420p",
                        "-movflags","+faststart","-an",str(args.output)],check=True)
    print(args.output)


if __name__ == "__main__":
    main()
