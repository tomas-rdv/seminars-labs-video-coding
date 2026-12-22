# Feature request: inspect a video before encoding

## Motivation
Users should be able to check the duration, resolution, container size and streams of a source file before choosing a codec or encoding ladder.

## Acceptance criteria
- Add `POST /p2/probe` accepting multipart video uploads.
- Return duration in seconds, file size in bytes and structured stream metadata (codec/type and relevant dimensions/audio fields).
- Reuse the FFmpeg worker's existing probe mode.
- Reject empty files with 400 and undecodable files with 422.
- Do not persist the upload after success or failure.
- Add tests; preserve all P1, S2 and P2 routes.
