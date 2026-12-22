# 3-minute final video — suggested structure

A silent visual demo or a spoken walkthrough both work. Record your screen with the API running and show actual outputs.

| Time | Picture / action | Voice or caption |
|---|---|---|
| 0:00–0:15 | Open Codec Studio, then Swagger with P1/S2/P2 routes | One API, from JPEG to adaptive video |
| 0:15–0:40 | Upload BBB, select VP9 at 1000 kbps, start job; show status and result | Upload, encode, download; FFmpeg worker is separate |
| 0:40–1:10 | Show actual Codec Wars chart/table | Four codecs, one twenty-second source, one bitrate target; VMAF, size and time |
| 1:10–1:35 | Encoding ladder; show 1080/720/480/360 and bitrates | The same method creates four renditions |
| 1:35–2:10 | HLS player: switch quality 360p → 720p → 1080p and Auto | Real rendition changes, not a fake visual |
| 2:10–2:35 | GitHub issue, PR and independent AI review (once published) | Reviewer caught incorrectly classified worker errors |
| 2:35–2:55 | Metrics table, tests, before/after | We verify AI output rather than trusting it |
| 2:55–3:00 | Codec Studio end card | Monster API · S1 / P1 / S2 / P2 |

Keep source and final MP4 out of Git; provide a video link according to the lecturer's submission instructions.
