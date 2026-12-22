# Seminar 2 – AI prompts and development log

**Coding agent:** ChatGPT  
**Second AI for Exercise 10:** Gemini

We worked together on the different exercises, building on our existing S1
and Practice 1 repository. We discussed how to implement the endpoints,
reviewed and simplified the code, integrated the new features with our
existing application and checked the results in FastAPI and the terminal.

The technical questions below summarize our development discussions by
exercise rather than reproduce the conversation word for word. The exact
prompt used for the AI comparison is included in Exercise 10.

## Exercise 1 – AI context

**Technical discussion:** How does providing the agent with the repository
structure, coding conventions, FFmpeg helpers and testing instructions
affect the implementation of a resolution endpoint?

We compared a basic version with a second version using `AI_CONTEXT.md`.
With the context, the implementation followed the existing project structure
and handled invalid odd dimensions with HTTP 400 instead of HTTP 500.

The comparison is in `evidence/ex1_comparison.json`. Both versions were
developed in the same AI session, rather than in two independent sessions.

## Repository integration

**Technical discussion:** How can we add the S2 endpoints to Practice 1
without changing the existing JPEG functionality?

We shared the repository and used a separate router in `app/s2.py`,
registered in `app/main.py`. FFmpeg was installed in the API container
and a shared media directory was configured. We integrated the changes,
started Docker and used Swagger UI at http://localhost:8000/docs.

When our teammate added the JPEG/JPEG2000 battle endpoint, we worked on
merging the two versions of `main.py` so that both P1 and S2 would work
in the same application.

## Exercise 2 – Resolution

**Technical discussion:** How can we use FFmpeg's `scale` filter to change
the width and height of a video? Which parameters should the endpoint take?

We used POST `/s2/resolution` with the source, width, height and output
filename. We also included validation for even dimensions when encoding
H.264 with yuv420p.

During local testing, the first request returned HTTP 404 because
`bbb_20s.mp4` was missing. We discussed why a shorter clip was useful for
testing, generated it and repeated the request at 160 × 90 pixels.
FFprobe was used to verify the resulting resolution.

## Exercise 3 – Chroma subsampling

**Technical discussion:** Can we reuse the same encoding settings and change
only the pixel format to compare 4:4:4, 4:2:2 and 4:2:0?

We used a mapping between the three chroma modes and the corresponding
FFmpeg pixel formats. All three encodings used the same clip and CRF, with
no audio.

After testing the endpoint on our Mac, we obtained:

| Chroma subsampling | Pixel format | File size (bytes) |
|---|---|---:|
| 4:4:4 | yuv444p | 441834 |
| 4:2:2 | yuv422p | 468270 |
| 4:2:0 | yuv420p | 436927 |

We noticed that our results differed slightly from the initial reference
values, so we used our own measured sizes for the comparison.

## Exercise 4 – Video information

**Technical discussion:** Which fields can we extract from FFprobe's JSON
output to describe the video?

We used the first video stream and format metadata to return the codec,
profile, level, resolution, bitrate, frame rate, pixel format and duration
as JSON. An example obtained from the 20-second clip is saved in
`evidence/ex4_video_info.json`.

## Exercise 5 – BBB container

**Technical discussion:** How do we combine one video and three differently
encoded audio tracks into a single MP4? How does FFmpeg stream mapping work?

We used a 20-second clip with H.264 video, AAC mono at 128 kbps, MP3 stereo
at 64 kbps and AC3 stereo at 192 kbps. The separate audio files were
combined with the video using explicit stream mapping and `-c copy`.

We generated the files locally and used FFprobe to check that the final
MP4 contained the four intended streams.

## Exercise 6 – Track counter

**Technical discussion:** Can we reuse the FFprobe helper from Exercise 4
to count tracks and identify their types and codecs?

We used a loop to collect information about each stream, then counted the
entries with `len()`. Testing with the MP4 from Exercise 5 returned four
tracks: one video and three audio tracks.

## Exercise 7 – Macroblocks and motion vectors

**Technical discussion:** Does FFmpeg's `codecview` filter show both the
actual encoding blocks and motion vectors?

The first command proposed by the agent was:

```bash
ffmpeg -i practice1/media/bbb_20s.mp4 -map 0:v:0 -an -vf "codecview=mv=pf+bf+bb:block=1" -c:v libx264 -preset fast -crf 23 -threads 2 -pix_fmt yuv420p practice1/media/motion_first.mp4
```

Although it produced a video, the tested decoded frame had the same MD5
hash as the original. The decoder had not exported the required side data.

We addressed this by exporting motion vectors and video encoding block
parameters before the input and checking each overlay separately.

Corrected command:

```bash
ffmpeg -export_side_data +mvs+venc_params -i practice1/media/bbb_20s.mp4 -map 0:v:0 -an -vf "codecview=mv=pf+bf+bb:block=1" -c:v libx264 -preset fast -crf 23 -threads 2 -pix_fmt yuv420p practice1/media/motion.mp4
```

The corrected decoded frame hashes differed from the original, including
the results for each individual overlay. The combined output was also
visually inspected. See `evidence/ex7_motion.json` and
`evidence/ex7_motion.png`.

## Exercise 8 – YUV histogram

**Technical discussion:** How can we use the FFmpeg histogram filter to
visualize Y, U and V separately?

We used a stacked histogram to display the three components. The
generated video was checked and a frame at five seconds was extracted
for the example in `evidence/ex8_histogram.png`.

## Exercise 9 – GOP explorer

**Technical discussion:** How can we compare different values of `-g`
and `-bf` while keeping the rest of the encoding settings consistent?
Can FFprobe return each frame's type and size?

We separated encoding and frame analysis into two endpoints, disabling
scene-cut detection and adaptive B-frame selection for the controlled
comparison.

We ran the four encoding configurations on our Mac:

| g | bf | File size (bytes) |
|---:|---:|---:|
| 12 | 0 | 752267 |
| 12 | 2 | 704883 |
| 48 | 0 | 550584 |
| 48 | 2 | 507152 |

The frame-by-frame JSON from FFprobe provides the I/P/B sequence and
compressed frame sizes for comparison.

## Code review and simplification

Throughout development, we discussed how to make the code easier to read
and closer to the style of our previous labs. We used explicit loops,
clear variable names and short comments instead of unnecessarily compact
Python expressions.

The revised `app/s2.py` retained the same endpoints, FFmpeg settings and
response structure. The agent reran the 15 P1/S2 tests and BBB endpoint
verification. We then used the simpler implementation for local testing.

## Exercise 10 – Prompt battle

We selected the Track Counter endpoint for our comparison and kept the
same prompt for ChatGPT and Gemini to make the experiment comparable.
The prompt is also stored in `experiments/prompt_battle/PROMPT.txt`.

**Exact prompt:**

> Write one standalone Python module using FastAPI with app = FastAPI().
> Implement GET /tracks?source=filename to count all streams in an MP4 using
> ffprobe JSON via subprocess (no shell). Read files only from the directory
> configured by the S2_MEDIA_DIR environment variable. Reject path traversal
> with HTTP 400 and a missing file with HTTP 404. Return JSON exactly shaped
> as {"track_count": 4, "tracks": [{"index": 0, "type": "video", "codec": "h264"}, ...]}.
> Return HTTP 422 when ffprobe fails. Do not write tests or additional routes.
> Output only the Python code.

We saved the responses as chatgpt.py and gemini.py. After setting up a local
Python virtual environment with FastAPI and httpx, we ran the same
benchmark.py script on both implementations.

| Metric | ChatGPT | Gemini |
|---|---:|---:|
| Nonblank code lines | 29 | 86 |
| Tests passed | 5/5 | 5/5 |
| Test execution time | 0.086 s | 0.079 s |
| Time spent fixing the implementation | Not measured | Not measured |

The benchmark checks a four-track MP4, a one-track MP4, path traversal,
a missing file and malformed media. Both passed all five tests. We preferred
the shorter ChatGPT implementation for this task; one timing run is not
enough to conclude that either implementation is generally faster.

**Evidence:** `evidence/ex10_chatgpt.json`, `evidence/ex10_gemini.json`.

## Bonus – CI

**Technical discussion:** How can we extend the existing automated tests
and GitHub Actions workflow to include the new S2 endpoints?

The agent ran 15 P1/S2 tests and three original S1 tests successfully.
The workflow was prepared, but remote execution on GitHub was not verified
by the agent.
