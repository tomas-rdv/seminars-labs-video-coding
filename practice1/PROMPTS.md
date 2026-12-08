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
## Notes

The prompts have been edited for clarity and grammar while preserving their original intentions. Additional instructions have been included to make the development workflow clearer and more consistent.

The implementation and verification details should be documented separately as the exercise progresses.