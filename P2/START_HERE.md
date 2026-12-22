# P2 — How to run on your Mac

This package is based on the GitHub version of the repository plus Tomás' actual S2. Copy the contents to the existing repository root, not into a nested directory. Keep your existing .git folder and practice1/media. Do not overwrite any newer uncommitted changes without reviewing them.

## 1. Start Docker
Open Docker Desktop. In Terminal:

```bash
cd ~/Documents/GitHub/seminars-labs-video-coding
git status
cd practice1
docker compose up --build
```

The FFmpeg worker is pinned to linux/amd64 for its VMAF-enabled FFmpeg distribution. On Apple Silicon this uses Docker emulation; it can encode more slowly than a native build. Check Docker's logs for the VMAF verification in the build. The current package was verified on Linux directly, not by running Docker Desktop on your Mac.

Open http://localhost:8000/docs and http://localhost:8000/p2/player.

## 2. Source video
Your existing practice1/media/bbb.mp4 and bbb_20s.mp4 must stay local. The ZIP does not include them because the assignment says not to upload videos. If missing, run from root:

```bash
python S2/download_bbb.py
```

Check the actual filenames in practice1/media. For the demo you can upload your existing 20 s file or any video. Your provided BBB source was only 320×180; use a high-resolution source if you want meaningful resolution differences in the ladder.

## 3. Run and evidence

- **Ex 1:** root AI_CONTEXT.md and P2/AGENT_LOG.md.
- **Ex 2:** Swagger POST /p2/convert; select file, codec and 1000 kbps. Save each response locally if useful.
- **Ex 3:** with Docker running, from practice1:
  ```bash
  docker compose run --rm -v "$(pwd)/..:/repo" ffmpeg python /repo/P2/scripts/codec_wars.py --source /repo/practice1/media/bbb.mp4 --start 60 --bitrate 1000
  ```
  The script writes real results to P2/evidence. The provided results were measured on Linux; regenerate on your Mac if your professor expects your own hardware timings.
- **Ex 4:** POST /p2/ladder (codec vp9 or h265). Rung download URLs are in the JSON.
- **Ex 5:** in Codec Studio choose Adaptive HLS stream, upload video, wait, play and manually switch 360p → 720p → 1080p. Set Auto for adaptive switching. Film the quality indicator and player, or use the supplied GIF and captures (verified actual decoded resolutions).
- **Ex 6:** use http://localhost:8000/p2/player: choose Single codec, Encoding ladder or Adaptive HLS stream. Progress is based on completed stages, not invented percentages.
- **Ex 7:** open GitHub repository Issues → New issue. Paste P2/ex7/ISSUE.md. Assign the issue to a coding agent, ask it to open a PR on a branch, request another AI review. The local candidate and review are supplied; actual GitHub issue, PR and automated review must be published under your account. Since the final package already includes the feature, for a clean PR, branch from the code before probe: use `git apply -R P2/ex7/probe_final.patch` only after verifying the patch matches and commit the baseline, then assign/reapply the feature. The worker's probe dispatch is already present and may remain. Do not represent the local review as a published PR.
- **Ex 8:** see P2/evidence/refactor/metrics.md, diff_stat.txt and tests. The metrics compare the same module before and after the dedicated refactor, before Ex 7 was added.
- **Ex 9:** P2/AI_EVALUATION.md and concrete logs.
- **Ex 10:** P2/VIDEO_PLAN.md and reflection draft in the report. The supplied separate 180-second MP4 is a captioned montage of real codec outputs, measured results, actual GUI captures and review/test evidence. Add the published PR if needed and adapt the reflection to your experience.

## 4. Regression checks
On the host with Python and FFmpeg available:

```bash
cd practice1
python -m pip install -r requirements.txt pytest-cov radon
python -m pytest -q tests
```

HTTP integration checks on the already-running Docker API (from repo root):

```bash
python P2/scripts/verify_p2.py --source practice1/media/bbb_20s.mp4
```

Optional browser proof (install playwright, pillow and Chromium locally):

```bash
python -m pip install playwright pillow
python -m playwright install chromium
python P2/scripts/verify_p2.py --browser-only
```

## 5. Commit and submit
Read `git status` before staging. Never stage media or your personal credentials. The job outputs use a Docker volume, not Git.
```bash
git add .gitignore AI_CONTEXT.md README_P2.md practice1 P2 S2
git status
git diff --cached --stat
git commit -m "Complete P2 codec wars, adaptive streaming and GUI"
git push
```
Use meaningful separate commits for S2, conversion/benchmark, ladder/player, tests/refactor and PR feature if your local history permits. Add the actual PR link and the 3-minute video link to the report before submitting the GitHub link in Aula Global.
