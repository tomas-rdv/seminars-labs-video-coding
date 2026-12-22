"""Measure four encoders on the same 20-second, video-only BBB reference."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import platform

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "practice1/ffmpeg"))
from p2_codec import CODECS, make_reference, convert_video, quality_metrics, probe, run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "practice1/media/bbb.mp4")
    parser.add_argument("--start", type=float, default=60)
    parser.add_argument("--bitrate", type=int, default=1000)
    args = parser.parse_args()
    evidence = ROOT / "P2/evidence"
    media = ROOT / "practice1/media/p2_benchmark"
    evidence.mkdir(parents=True, exist_ok=True)
    media.mkdir(parents=True, exist_ok=True)
    reference = media / "reference.mkv"
    make_reference(args.source.resolve(), reference, args.start)
    ref_info = probe(reference)
    ref_stream = ref_info["streams"][0]
    duration = float(ref_info["format"]["duration"])
    if abs(duration - 20) > .1:
        raise ValueError(f"Expected 20 seconds, got {duration}")
    results = []
    for codec in ("vp8", "vp9", "h265", "av1"):
        ext, options, _ = CODECS[codec]
        output = media / f"{codec}.{ext}"
        elapsed = convert_video(reference, output, codec, args.bitrate, video_only=True)
        size = output.stat().st_size
        duration = float(probe(output)["format"]["duration"])
        result = dict(codec=codec, encoder=" ".join(options), target_kbps=args.bitrate,
                      actual_kbps=round(size * 8 / duration / 1000, 2),
                      size_bytes=size, encoding_seconds=elapsed,
                      **quality_metrics(reference, output))
        results.append(result)
        print(result, flush=True)
    metadata = dict(source=args.source.name,
                    source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
                    start_seconds=args.start, duration_s=20, target_kbps=args.bitrate,
                    resolution=f"{ref_stream['width']}x{ref_stream['height']}",
                    fps=ref_stream["avg_frame_rate"],
                    ffmpeg=run("-version").splitlines()[0],
                    platform=platform.platform(), processor=platform.machine(),
                    results=results)
    (evidence / "codec_wars.json").write_text(json.dumps(metadata, indent=2) + "\n")
    with (evidence / "codec_wars.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    lines = ["| Codec | Target kbps | Actual kbps | Bytes | Time (s) | VMAF |",
             "|---|---:|---:|---:|---:|---:|"]
    for row in results:
        lines.append("| {codec} | {target_kbps} | {actual_kbps} | {size_bytes} | {encoding_seconds} | {vmaf} |".format(**row))
    (evidence / "codec_wars.md").write_text("\n".join(lines)+"\n")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    labels = [r["codec"].upper() for r in results]
    for ax, key, title in zip(axes, ["size_bytes", "encoding_seconds", "vmaf"],
                             ["File size (bytes)", "Encoding time (s)", "VMAF (0–100)"]):
        values = [r[key] for r in results]
        bars = ax.bar(labels, values, color="#156e85")
        ax.set_title(title)
        ax.bar_label(bars, fmt="%.2f" if key != "size_bytes" else "%.0f", fontsize=8)
        ax.margins(y=.16)
        if key == "vmaf":
            ax.set_ylim(0, 110)
        ax.grid(axis="y", alpha=.18)
        ax.set_axisbelow(True)
    fig.suptitle(f"Codec Wars — BBB 20s, target {args.bitrate} kbps • {metadata['resolution']}")
    fig.tight_layout()
    fig.savefig(evidence / "codec_wars.png", dpi=180)


if __name__ == "__main__":
    main()
