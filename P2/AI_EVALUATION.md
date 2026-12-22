# AI evaluation — P2

## Where the agent helped
- **Integration:** found the S2 stub and restored the actual router while preserving P1 and P2. Evidence: app/s2.py and regression test log.
- **Codec Wars:** found that FFmpeg's system package had no libvmaf, switched to a VMAF-enabled binary and produced a real CSV, chart and JSON from the existing 20-second BBB experiment. Evidence: evidence/codec_wars_run.log and codec_wars.json.
- **Reusability:** the refactor removed repeated job dispatch and cleanup, maintaining the same 10 unit tests. Evidence: evidence/refactor/refactor.diff, metrics.md and test logs.

## Where the agent needed correction
- Initial encoding run used only a nominal target bitrate: VP9 was 1705.46 kbps with a 1000 kbps target. Adding min/max-rate/buffer settings improved comparability but real bitrates still differ. The measurements must be interpreted using actual bitrate, not target alone. Evidence: evidence/codec_wars_initial.log and codec_wars_run.log.
- The initial draft of the new probe endpoint returned HTTP 422 even when the worker might be down. An independent AI reviewer identified this and requested proper 502/504 responses. The implementing agent corrected it and added specific tests. Evidence: ex7/AI_REVIEW.md and final regression log.
- The initial automated browser test could not launch the system Chromium binary. This is a tooling limitation, not evidence that HLS was broken; the HTTP-level HLS tests succeeded. The second attempt launched a working Chromium binary but initially recorded the selected level before the decoded frame changed. The player was changed to display the actual video height; a third run confirmed 360p, 720p and 1080p. See evidence/quality_switch_first_attempt.json, quality_switch.json and browser_run_confirmed.log.

## Iterations and evaluation
The codec benchmark required two runs (unconstrained and constrained). The refactor required before/after test runs. The probe feature required an initial implementation, independent review and one correction. Evidence supports these concrete iterations, not a fictional number of prompts or commits.

## Conclusion
The agent was useful for implementing repetitive infrastructure and measuring it, but a second reviewer and actual executions were essential. Passing tests do not establish that every production input, architecture or browser behaves identically. The results are tied to the source file, presets, CPU and codec build used.
