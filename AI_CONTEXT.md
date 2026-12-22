# AI coding context — Monster API

## Architecture
- S1 remains untouched. P1 retains its image-coding algorithms, routes and JPEG/JPEG2000 battle.
- S2 is the real router at practice1/app/s2.py; use practice1/media via S2_MEDIA_DIR. Never replace it with a stub.
- practice1/app/main.py registers S2 and P2; app/p2.py is the P2 API and app/p2_ui.html is the GUI.
- API and FFmpeg worker share /data. P2 sends JSON POSTs to the worker using mode, input and output fields. The worker's P2 codec functions are in ffmpeg/p2_codec.py, alongside the original P1 worker.
- P2 uses imageio-ffmpeg's pinned VMAF-enabled binary, system ffprobe, and OpenJPEG. Docker's worker uses linux/amd64 for that binary; timings depend on CPU/emulation.

## Work rules
- Preserve previous endpoints and keep Python code simple, with explicit FFmpeg argument lists (never shell=True).
- Use a unique directory per upload. Do not trust filenames; reject invalid codecs, bitrates and traversal.
- Reuse the encoder function for conversion, ladder and benchmark. HLS packages the actual ladder, with keyframes every four seconds and optional audio.
- Never substitute PSNR, SSIM, or vmafmotion for VMAF. Compare the same 20 s reference, no audio, same resolution/frame rate/target bitrate; measure actual output size, encoding time and VMAF.
- Don't invent logs, benchmark results, GitHub links, reviews or screenshots.
- Don't commit media; preserve code, small screenshots, text and JSON evidence. Keep secrets and .env out of Git.
- Validate changes with `cd practice1 && python -m pytest -q tests`. Run HTTP smoke test and browser demo using P2/scripts/verify_p2.py.
- A PR must have acceptance criteria, tests, real review, and a human decision.
