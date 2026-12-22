# Verification environment

Linux x86_64, Python 3.12.16; FFmpeg bundled by imageio-ffmpeg 0.8.2, FFprobe from the system. The sidecar and FastAPI server ran directly as separate local processes, sharing a temporary job directory. This verified the API-to-worker interaction without Docker. Docker itself was not installed in the execution environment; the provided Dockerfile/Compose changes have not been built there. A build-time check verifies required encoders and libvmaf. The pinned sidecar uses linux/amd64, which Docker Desktop can emulate on Apple Silicon.

The benchmark uses the actual BBB file from Tomás's ZIP but does not include that media in the delivery. Local job URLs in JSON are evidence from the temporary test server, not persistent public links.
