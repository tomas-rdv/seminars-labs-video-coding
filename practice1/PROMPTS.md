# Practice 1 – AI Prompts

## Exercise 1 – FastAPI + Docker

This document records the prompts used to develop Exercise 1 of Practice 1. It includes the initial project context, implementation requests and follow-up questions.

---

### Prompt 1 – Previous lab context and project setup

We are starting Practice 1, continuing from our previous Seminar 1 work. We will be working in the same GitHub repository, so please take its existing organization, code and history into account.

During Seminar 1, we implemented and explored:

- RGB and YUV color conversion.
- Image resizing.
- Zigzag scanning and inverse zigzag.
- DCT and quantization.
- Run-Length Encoding (RLE).
- Huffman coding.
- Mini-JPEG implementation.
- Discrete Wavelet Transform (DWT).
- JPEG vs JPEG2000 comparison, including PSNR and SSIM.

The new assignment slides are attached. Please use them as the main reference for the requirements and follow the exercise instructions.

My repository is located at:

`~/Downloads/seminars-labs-video-coding`

The new work should be organized inside a separate `practice1/` directory, keeping the previous Seminar 1 work intact.

### Prompt 2 – Understanding Docker and FastAPI

Before starting the implementation, explain what Docker and FastAPI are, what they are used for and why we need them in this exercise.

Do I need to install any applications or additional tools? Explain what I need to install and how the different components work together.

Please assume I am learning these tools, so explain the concepts clearly before giving me commands.

### Prompt 3 – Creating the FastAPI application

Help me create the FastAPI application required for Exercise 1.

Give me the code for `main.py`, including:

- API title: `JPEG as a Service`.
- Description: `API for image processing`.
- Version: `1.0.0`.
- A `GET /health` endpoint returning `{"status": "ok"}`.

Explain the code and the purpose of each part. Then guide me through running the application locally and checking that the endpoint and automatic API documentation work.

### Prompt 4 – Understanding requirements.txt

Why do we need a `requirements.txt` file?

Explain what it contains, why it is important for this project and how it relates to Python virtual environments and Docker.

Show me how to create it and explain how its dependencies will be installed.

### Prompt 5 – Creating the Dockerfile

Help me create the Dockerfile for Exercise 1.

Use an official Python image and explain each instruction, including:

- Selecting the base image.
- Setting the working directory.
- Copying and installing dependencies.
- Copying the application code.
- Starting the FastAPI application using Uvicorn.

Explain why we need each instruction and how Docker uses the Dockerfile to build an image.

Then guide me through building the Docker image and running the container.

### Prompt 6 – Verifying that the application runs inside Docker

The website looks the same as when I ran FastAPI locally. How can we confirm that the application is now running inside Docker and not directly on the host machine?

Explain how the port mapping works and how to verify that the browser is accessing the containerized application.

Show me how to check the running container and its logs. Also, explain how to stop and restart the container to verify that the API becomes unavailable when the container is stopped and available again when it is restarted.

### Prompt 7 – General working instructions

Throughout the exercise, follow these instructions:

- Work directly with my existing repository and respect its structure.
- Follow the attached assignment slides and their requirements.
- Guide me through the implementation one step at a time.
- Explain the purpose of commands and code before asking me to execute them.
- Do not give me too many steps at once. Wait for my output before continuing when a step needs verification.
- Do not assume something worked until we have tested it.
- Explain errors and help me understand how to fix them rather than simply giving me another command.
- Keep the implementation simple and appropriate for the level of the assignment.
- Avoid unnecessary dependencies and modifications.
- Keep the code organized and make sure the final result can be committed to GitHub.
- Help me document the implementation and verification results.

---

## Exercise 2 – FFmpeg in its own container

This section records the prompts used to create and test a separate Docker container dedicated to running FFmpeg.

### Prompt 1 – Creating the FFmpeg container

Help me create a separate Docker container whose only job is running FFmpeg, following the requirements of Exercise 2. Use an official image or create a custom Dockerfile. Explain each instruction and guide me through the implementation step by step.

### Prompt 2 – Troubleshooting Docker errors

I encountered an `exec format error` when building the Debian-based image (`debian:bookworm-slim`). Even though the image architecture was ARM64, Debian could not execute commands inside the container.

We switched to `alpine:3.21`, installed FFmpeg using `apk add --no-cache ffmpeg`, and successfully built the image.

### Prompt 3 – Verifying FFmpeg

How can I verify that FFmpeg is running inside its own Docker container and obtain the version output required by the assignment?

The final verification command was:

`docker run --rm ffmpeg-service -version`

It successfully displayed FFmpeg version 6.1.2 and its associated libraries.

---
## Exercise 3 – Migrating S1 code into services

This section records the prompt used to reorganise the original Seminar 1 code into a modular structure for Practice 1.

### Prompt 1 – Separating S1 code into services

Using my original `first_seminar.py` from Seminar 1, separate the existing classes and functions into individual Python files inside a `services/` folder, grouping them according to their functionality. Preserve the original code, implementation, comments and variable names exactly; do not rewrite or improve the code. Provide the complete contents of each `.py` file and include the necessary imports between modules so they work together. Do not include the experiments, tests, print statements or result sections from S1.

### Implementation and verification

We copied the original classes and functions into separate service files, kept the FastAPI application from Exercise 1, and copied the original S1 tests into the new `tests/` folder, updating only their imports.

We ran the tests using:

`python -m pytest tests/ -v`

All three original tests passed:
- `test_zigzag_round_trip`
- `test_rle_round_trip`
- `test_dct_round_trip`

---

## Exercise 4 – Implementing the four API endpoints

### Prompt 1 – Creating the API endpoints

Using the services created from my Seminar 1 code, implement the four required endpoints in `app/main.py`: `/color/rgb-to-yuv`, `/image/resize`, `/image/chroma` and `/jpeg/encode`. Reuse the existing service classes and functions, and support the required JSON inputs, image uploads and responses.

### Prompt 2 – Testing RGB to YUV

What RGB values should I use to test the `/color/rgb-to-yuv` endpoint, and what YUV values should I expect? Help me verify that the API conversion is correct by comparing it with the original S1 implementation.

---

## Exercise 6 – Battle

### Prompt 1 – Context 

For exercise 6 I need to add a /battle endpoint that compares my JPEG vs JPEG2000 for a target file size, returning PSNR and SSIM of each. In S1 I used ffmpeg's built-in psnr and ssim filters from the terminal, so I want the same approach inside the ffmpeg container (no scikit-image). Extend ffmpeg/server.py so it accepts a "mode": "battle" with codec (jpeg or jpeg2000) and target_size_kb, encodes the image with ffmpeg at a quality that approximately hits the target, and returns size, PSNR and SSIM measured by ffmpeg itself. Give me the full updated server.py.

### Prompt 2 – main 

We also have to change the main.py to add a POST for the battle that use both methods and compare.

### Prompt 3 – Error 
docker compose up worked, both containers up, but POST /battle in /docs returned 500 Server Error for url: http://ffmpeg:9000/. The ffmpeg container log showed the native alpine ffmpeg does not include libopenjpeg, which my initial server.py was using. Help me diagnose, then fix: first switch to the native jpeg2000 encoder; after discovering it does not do rate control (output was 923 KB on a 50 KB target), install openjpeg-tools in the ffmpeg Dockerfile and use opj_compress with -r RATIO for proper rate control.

### Prompt 4 – Pre-existing /jpeg/encode bug
While testing /battle, I noticed /jpeg/encode started returning `[Errno 2] No such file or directory: 'ffmpeg'`. Trace where in my `MiniJPEG` class (from services/) this ffmpeg call is being made and tell me whether I should either install ffmpeg in the API container's Dockerfile or move the call into the ffmpeg container.

### Prompt 5 – Unfair comparison (JPEG2000 output too big)

The `/battle` endpoint works but the file sizes are not comparable: with `target_size_kb=50`, JPEG came out at around 75 KB while JPEG2000 came out at 923 KB. That is almost 18 times bigger than the target, so the PSNR and SSIM numbers are not a fair comparison between the two codecs. Help me find out why the ffmpeg native `jpeg2000` encoder ignores the `-compression_level` value, and fix it so JPEG2000 also respects the target size.

---

## Exercise 7 – Tests

### Prompt 1 – Generate real tests and run them in Docker

Generate pytest tests for every endpoint in my FastAPI app using FastAPI's TestClient. I want real tests that actually exercise each endpoint and may fail if something is wrong, not fake tests that always return true. Tell me what to add to `requirements.txt`, what to change in the API Dockerfile so the `tests/` folder is included in the image, and what command to run with `docker compose` so that both containers start and tests reach at least 70% coverage with `pytest-cov`.

### Prompt 2 – AI test that was wrong, and the fix

The AI generated tests for every endpoint assuming they all worked. When I ran `docker compose run --rm api pytest --cov=app --cov=services`, two tests failed with `500 Internal Server Error`: `test_resize` and `test_jpeg_encode`. The server logs showed `[Errno 2] No such file or directory: 'ffmpeg'`, which means `ColorTranslator.resize` and `MiniJPEG.encode_image` internally shell out to the `ffmpeg` binary — but `ffmpeg` was only installed in the FFmpeg container, not in the API container. The AI test was technically correct (the endpoint should return 200), but it exposed a missing dependency in the API Dockerfile. Fix: added `apt-get install -y ffmpeg` to the API Dockerfile. After rebuilding, the two tests passed and coverage rose from 64 % to above 70 %.

---

## Exercise 8 – README + architecture

### Prompt 1 – Generate the README with a Mermaid diagram

Generate a README.md for this project that a classmate can follow from scratch. Include: a short description of what the API does, the two-container architecture explained with a Mermaid diagram (API container with FastAPI, FFmpeg container with the Python HTTP server, Docker network, shared /data volume, which endpoints talk to which container), step-by-step instructions to clone and run the project with docker compose up, and one working curl example for each of the six endpoints (/health, /color/rgb-to-yuv, /image/resize, /image/chroma, /jpeg/encode, /battle). The curl examples must actually work when copy-pasted.

---

## Exercise 9 – AI review of the infrastructure

### Prompt 1 – Review of Dockerfiles and compose file

Review my API Dockerfile, my FFmpeg Dockerfile, my docker-compose.yml and my .dockerignore (if any) from a production perspective. Focus on: image size (am I copying things I don't need, could I use a smaller base, could I use multi-stage), security (running as root, exposed ports, baked secrets), build reproducibility (pinned versions, layer caching, copying requirements before code), and cleanliness (unused packages, unnecessary RUN layers). Give me a numbered list of concrete suggestions. For each suggestion say what to change and why.




---

## Practice 2 – Codec Wars & the Monster API

### Prompt 1 – Level up the agent

Starting from the AI_CONTEXT.md we wrote in S2, improve it for P2: add the P2 architecture extension (app/p2.py with a router), document the delegation pattern (POST JSON to http://ffmpeg:9000 with a `mode` field), list the new modes we will add (convert, vmaf, hls), add project rules (never delete existing endpoints, never commit videos, always extend the ffmpeg Dockerfile rather than install codecs in the API image), and give the agent a first real task: create app/p2.py with a /p2/convert endpoint for VP8/VP9/H265/AV1.

### Prompt 2 – Codec converter

Write an endpoint `POST /p2/convert` that takes a video upload, a codec (vp8/vp9/h265/av1) and a bitrate in kbps, delegates the encoding to the ffmpeg container through a new `mode: "convert"` in ffmpeg/server.py, and returns the encoded file. Use the right container per codec: webm for VP8/VP9, mp4 for H.265 and AV1. Audio codecs must be compatible (libvorbis/libopus for webm, aac for mp4).

### Prompt 3 – Codec Wars

Write an endpoint `POST /p2/battle` that encodes the uploaded video with the 4 codecs at the same bitrate, measures encoding time and file size, and calls a new `mode: "vmaf"` in ffmpeg/server.py that returns the mean VMAF score of the encoded file vs the original using FFmpeg's libvmaf filter. The endpoint returns a JSON mapping each codec to {size_bytes, encoding_time_s, vmaf}.

### Prompt 4 – Encoding ladder

Write an endpoint `POST /p2/ladder` that reuses the convert mode to produce 1080p/720p/480p/360p renditions at 5000/3000/1500/800 kbps with the chosen codec (default h265). Return the ladder as a JSON list with height, bitrate and resulting file size. Justify in the report why those resolutions and bitrates were chosen.

### Prompt 5 – HLS packaging

Add a `mode: "hls"` in ffmpeg/server.py that runs one FFmpeg command producing a 4-rendition HLS output (1080/720/480/360 H.264, aac audio, 4-second segments, master.m3u8 on top). Add a `POST /p2/hls` endpoint that packages an uploaded video, and a `GET /p2/stream/{file}` route that serves the resulting .m3u8 and .ts files with correct mime types. Add a tiny `GET /p2/player` HTML page using hls.js to play the stream, which the reviewer can open at http://localhost:8000/p2/player to see quality switching when they throttle the network in dev tools.


## Notes

The prompts have been edited for clarity and grammar while preserving their original intentions. Additional instructions have been included to make the development workflow clearer and more consistent.

The implementation and verification details should be documented separately as the exercise progresses.
