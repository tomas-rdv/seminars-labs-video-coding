# AI Attacks – P1

We asked the AI to generate attacks against our API. For each one, we tried it and marked whether it worked and what we fixed.

## 1. Huge file upload (1 GB zeros)
```bash
dd if=/dev/zero of=huge.png bs=1M count=1024
curl -F "file=@huge.png" -F "factor=2" http://localhost:8000/image/resize
```
**Worked?** ✅ Yes — the API accepts arbitrarily large uploads and the container runs out of memory.
**Fix**: added a size check at the start of every upload endpoint:
```python
MAX_SIZE = 20 * 1024 * 1024  # 20 MB
if file.size and file.size > MAX_SIZE:
    raise HTTPException(status_code=413, detail="File too large")
```
Commit: `fix: cap uploads at 20 MB`

## 2. Path traversal in filename (../../etc/passwd)
```bash
curl -F "file=@small.png;filename=../../etc/passwd" -F "chroma=4:2:0" http://localhost:8000/image/chroma
```
**Worked?** ✅ Yes — /image/chroma uses `f"/data/{file.filename}"` directly, so a crafted filename can write outside /data.
**Fix**: sanitize the filename with `os.path.basename()` before building the path:
```python
safe_name = os.path.basename(file.filename)
input_path = f"/data/{safe_name}"
```
Commit: `security: sanitize uploaded filenames`

## 3. Corrupt image bytes
```bash
echo "not an image" > bad.png
curl -F "file=@bad.png" -F "quality=50" http://localhost:8000/jpeg/encode
```
**Worked?** ❌ No — the endpoint returns a 500 with a clean error message. Not a leak, but 500 isn't the best status code.
**Fix**: catch the decode error and return 400 instead of 500. Not committed (cosmetic).

## 4. 100 concurrent requests
```bash
for i in {1..100}; do curl -F "file=@test.png" -F "chroma=4:2:0" http://localhost:8000/image/chroma & done
```
**Worked?** ⚠️ Partially — the ffmpeg container's HTTP server is single-threaded, so requests queue up but eventually time out.
**Fix**: not committed. The right fix is to use ThreadingHTTPServer in ffmpeg/server.py. Documented in the exercise 5 justification as a known limit.

## 5. Negative / zero values in form fields
```bash
curl -F "file=@small.png" -F "factor=-1" http://localhost:8000/image/resize
curl -F "file=@small.png" -F "target_size_kb=-1" http://localhost:8000/battle
```
**Worked?** ❌ No — both endpoints already validate: 400 Bad Request with a clear message. No fix needed.

## Summary

| Attack | Worked? | Fixed? |
|---|---|---|
| Huge upload | ✅ | ✅ 20 MB cap |
| Path traversal | ✅ | ✅ basename sanitize |
| Corrupt image | ❌ (500 only) | — (cosmetic) |
| 100 concurrent | ⚠️ queue | ❌ documented as known limit |
| Negative values | ❌ | — (already validated) |

Best attack caught and fixed: **path traversal** — it's a real security issue (write outside /data) with a one-line fix.
