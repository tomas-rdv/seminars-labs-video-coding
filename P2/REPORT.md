# P2 — Codec Wars & the Monster API

All source and generated media files are kept locally in `practice1/media/` or the Docker shared volume; P2 scripts and evidence are in `P2/scripts/` and `P2/evidence/`. The final API integrates P1, the real S2 router and P2 in a single FastAPI application.

## Exercise 1 — Level up your agent

We updated the project context so that the agent understands the architecture: FastAPI exposes the routes and delegates P2 transcoding to a dedicated FFmpeg worker using a JSON POST request and a shared volume. The context includes conventions for preserving previous endpoints, handling unique uploads, avoiding path traversal, running tests and keeping videos out of Git.

The first task was to integrate the existing P2 prototype with the real S2 implementation and repair the converter. Comparing the two versions revealed that the GitHub version of S2 was only a stub. We restored the real router and retained the P1 JPEG/JPEG2000 battle. The work log is in `P2/AGENT_LOG.md`; the improved context is at the repository root in `AI_CONTEXT.md`.

## Exercise 2 — Codec converter

We implemented `POST /p2/convert`, which accepts a video, a codec and a target bitrate in kbps. FastAPI saves the upload to a unique job directory and asks the worker to encode it. The shared conversion method maps the selected video codec to the appropriate container:

| Codec | Encoder | Container |
|---|---|---|
| VP8 | libvpx | WebM |
| VP9 | libvpx-vp9 | WebM |
| H.265 | libx265 | MP4 |
| AV1 | libaom-av1 | MP4 |

The first implementation reused input names and could overwrite files; we replaced this with isolated job directories and cleanup. The encoder normalizes the dimensions to even values and uses yuv420p; this avoids the odd-width error that affected H.265. Audio is optional. We verified all four HTTP conversions using a four-second BBB clip, probing the downloaded files with ffprobe.

| Requested codec | ffprobe result | Output bytes | HTTP |
|---|---|---:|---:|
| VP8 | vp8 | 356,962 | 200 |
| VP9 | vp9 | 410,664 | 200 |
| H.265 | hevc | 436,574 | 200 |
| AV1 | av1 | 585,618 | 200 |

Evidence: `P2/evidence/api_smoke.json`, `verify_run.log`.

## Exercise 3 — Codec Wars

The original FFmpeg installation did not expose libvmaf, so we corrected the environment rather than treating PSNR/SSIM as VMAF. We used the VMAF-enabled FFmpeg binary bundled by imageio-ffmpeg. The experiment extracted the same 20 seconds of Big Buck Bunny (60–80 s) from our existing 320×180, 24 fps source and normalized it once into a lossless, video-only FFV1 reference. All four encoders used a 1000 kbps target, constrained minimum/maximum rate and a two-second bitrate buffer. Times measure encoding only, excluding VMAF measurement. The test ran on a Linux x86-64 environment, so timings will vary on other computers.

| Codec | Target (kbps) | Actual (kbps) | File size (bytes) | Encoding (s) | VMAF |
|---|---:|---:|---:|---:|---:|
| VP8 | 1000 | 846.72 | 2,116,799 | 1.7451 | 98.363 |
| VP9 | 1000 | 988.93 | 2,472,320 | 6.9833 | 98.5083 |
| H.265 | 1000 | 1050.75 | 2,626,885 | 5.3210 | 87.9072 |
| AV1 | 1000 | 1134.18 | 2,835,439 | 21.8793 | 88.1550 |

![Codec Wars: file size, encoding time and VMAF](evidence/codec_wars.png)

**Figure 1.** Comparison of the four codecs using the same 20 s BBB reference and target bitrate.

### Trade-off analysis — draft for team review

In this experiment VP9 achieved the highest VMAF (98.5083), but VP8 was only 0.1453 points lower while encoding about four times faster and producing a smaller file. AV1 was the slowest, requiring approximately 21.9 seconds, and did not give the best quality or smallest file in this particular test. Its estimated bitrate was also higher than the target.

The most important limitation is that this is a low-resolution reference and the actual bitrates do not match perfectly, despite using the same nominal target. In addition, presets and rate-control implementations differ. This is therefore a comparison of the tested encoder configurations, not a universal ranking of the codec standards.

AV1 is worth evaluating when a video will be viewed many times, or where bandwidth and storage are the main costs: the extra one-off encoding effort may be recovered during delivery. For short-lived content or time-sensitive encoding, faster encoding and compatibility can matter more. In this experiment we would not select AV1 solely on the measured results. A stronger conclusion would require a higher-resolution source, several content types and a bitrate/quality sweep at matched VMAF.

Evidence: `P2/evidence/codec_wars.json`, CSV, chart, initial/final logs and `P2/scripts/codec_wars.py`.

## Exercise 4 — Encoding ladder

`POST /p2/ladder` generates four renditions by reusing the same conversion method. We use 1080p, 720p, 480p and 360p so that a player can adapt to different network conditions and device displays.

| Resolution | Chosen bitrate (kbps) | VP9 smoke test size (bytes) |
|---|---:|---:|
| 1080p | 5000 | 1,904,475 |
| 720p | 3000 | 1,233,413 |
| 480p | 1500 | 669,718 |
| 360p | 800 | 419,436 |

These targets decrease with resolution so slower connections can request less data; they are chosen operating points for a general-purpose ladder, not measured optimum values. They preserve a high-resolution option and progressively reduce bandwidth. The HTTP response contains actual file sizes and download URLs. The four-second BBB smoke test verifies the endpoint, not the optimum visual quality: our source is 180p, so all the renditions are upscaled. A real HD source is needed for meaningful resolution comparisons.

Evidence: `api_smoke.json`.

## Exercise 5 — Stream it

`POST /p2/hls` generates an H.264 ladder using the conversion method, forcing keyframes every four seconds for segment alignment. We package the already-encoded files as HLS without re-encoding them. Each rendition has a media playlist and TS segments; a master playlist advertises all four resolution and bandwidth targets. The worker maps the audio stream only if one is present. We isolated each package in its own job directory, so creating a new stream does not delete the previous one.

A browser player uses Hls.js and provides Auto plus manual quality selection. The HTTP test confirmed that the master playlist, four media playlists and all checked first segments were served successfully. Browser testing confirmed three actual decoded resolutions: 360p, 720p and 1080p (not just a selected level). The GIF contains screenshots captured after these changes. See `P2/evidence/master_playlist.txt` and browser evidence (`quality_switch.gif` and `quality_switch.json`).

![Confirmed 720p playback in Codec Studio](evidence/player_720p.png)

**Figure 2.** Actual browser capture after switching to 720p. The GIF verifies 360p, 720p and 1080p.

## Exercise 6 — GUI

We created **Codec Studio**, a lightweight frontend served at `/p2/player`. It includes a video upload, codec and bitrate selection, a ladder option, adaptive HLS streaming and playback/download controls. The GUI starts a background job and polls its real status. Progress reports completed encoding and packaging stages rather than an artificial percentage within an FFmpeg command. The source video is removed when a job finishes; playable outputs are retained in the shared volume.

Supported routes include `/p2/jobs`, `/p2/jobs/{job_id}`, and `/p2/stream/{job_id}/{filename}`. H.265 and AV1 browser playback depend on the browser and OS decoder; files remain downloadable.

## Exercise 7 — AI pipeline

Feature request: inspect video metadata before transcoding with `POST /p2/probe`, including duration, file size, video/audio streams and video dimensions. This reuses the worker's existing ffprobe dispatch and temporary-upload handling.

The local AI implementation was independently reviewed by a second AI. The reviewer requested changes because the first version classified connection errors and timeouts as invalid files. We corrected the API responses: 422 for invalid media, 502 for worker failure, and 504 for timeouts. Additional tests verify clean-up and error classification. The final regression tests passed.

**Decision:** accept the revised local implementation, subject to the actual GitHub issue and PR review. The issue text, initial and revised patches, tests and independent review are in `P2/ex7/`. A real GitHub issue/PR URL still needs to be added from the repository owner's account. No remote PR or merge is claimed.

## Exercise 8 — Refactor with AI

We identified repeated encoding dispatch and cleanup in the synchronous routes and the background GUI job. The refactor extracts `execute_action` and `sync_job`, so all routes share the same execution path. It reduces duplication and centralizes error handling.

| Version | Python code lines (cloc) | Line coverage | Average cyclomatic complexity (radon) | Maximum complexity |
|---|---:|---:|---:|---:|
| Before | 216 | 93% | 2.84 | 7 |
| After | 207 | 93% | 2.57 | 6 |

The dedicated refactoring comparison uses the same P2 API Python module and the same 10 tests before and after the change, prior to adding the Exercise 7 feature. Total cyclomatic complexity stayed at 54; average and maximum complexity decreased because the responsibilities are distributed across smaller functions. The diff reported 29 insertions and 33 deletions (physical lines). The line-coverage measure is rounded to a whole percent. Both P2 test runs passed.

Evidence: `evidence/refactor/diff_stat.txt`, `refactor.diff`, cloc/radon JSON and coverage JSON.

## Exercise 9 — Evaluate your agent

The most useful aspect was the agent's ability to integrate previously separate versions, implement reusable FFmpeg functions and create repeatable tests. We also identified concrete mistakes. The first benchmark targeted 1000 kbps, but actual rate varied substantially, particularly for VP9; we constrained the encoder rates and ran the experiment again. The initial probe implementation misclassified infrastructure failures; the second AI reviewed and corrected it. The first browser automation attempt also failed to launch Chromium, which required a separate verification step.

The final regression suite passed 31 tests (with two dependency deprecation warnings). This did not prove that the API is production-ready: network errors, resource limits, codec presets and source formats still affect behaviour. The agent evaluation, actual iterations and evidence links are documented in `P2/AI_EVALUATION.md`.

## Exercise 10 — Final video & reflection

The accompanying 3-minute captioned demo (not uploaded to Git) demonstrates the Monster API using actual codec metrics, stream evidence, GUI captures and the test results. The GitHub issue/PR should be added to the final delivery when it is published. Video files must not be committed to GitHub.

### Reflection draft for the team to adapt

Across the four activities, the most valuable use of AI was not simply writing code faster; it was turning concepts from the seminars into small, testable implementations. In S1 we learned the fundamentals of image compression and transformations. In P1 the priority was exposing them through a working API. S2 added practical video processing and showed why an encoder must be tested with actual media. P2 combined these ideas into a more complete service.

In a professional job, I would use AI for scaffolding, repetitive code, test cases, explaining difficult errors and suggesting alternative implementations. I would also use it as an additional code reviewer. It can speed up comparison experiments and help make a pipeline reproducible, provided that the measurements are actually run. This project demonstrated that the first implementation is not necessarily the correct one: there were differences in bitrate, VMAF availability, path handling and error classification that needed verification.

I would not delegate the final technical decisions, quality interpretation or responsibility for a production deployment to AI. A convincing explanation is not proof; a test result only means something when we understand its scope. I would verify media properties, quality metrics, supported codecs and performance on the real target hardware, and ask another reviewer when the changes affect user data or infrastructure.

The best workflow is therefore to let AI propose and implement, but keep the engineering judgment with the team. The developer sets the acceptance criteria, executes tests, reads the output critically, and decides what goes into the final product.

---

## Remaining submission checklist

- Run Docker Desktop on the target Mac and reproduce the measurements if required.
- Publish the actual Exercise 7 issue, Pull Request and automated AI review; include their links.
- Check the provided demo video or record an updated version including the published PR.
- Review and personalize the analysis/reflection with the actual team decisions.
- Submit the GitHub link in Aula Global without uploading any video files.
