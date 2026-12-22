# AI Review – P1 infrastructure

## Image sizes

| Image | Size |
|---|---|
| practice1-api | ~1.2 GB |
| practice1-ffmpeg | ~200 MB |

## Suggestions

### 1. Run as non-root user
**Status**: ❌ rejected.
**Why**: proper practice but creates permission issues on the /data volume shared between two containers with different UIDs. Not worth it for a lab.

### 2. Multi-stage build to reduce API image size
**Status**: ❌ rejected.
**Why**: python-slim is already lightweight. Multi-stage with pure Python + ffmpeg wouldn't save much and would complicate the Dockerfile.

### 3. Pin Python base image with sha256 digest
**Status**: ❌ rejected.
**Why**: breaks when the tag moves. Readability > reproducibility for a student lab.

### 4. Add .dockerignore
**Status**: ✅ accepted.
**Why**: smaller build context, faster builds, no __pycache__ or .git in the image. Added at repo root.

### 5. ffmpeg installed in both containers (duplication)
**Status**: ❌ rejected.
**Why**: the right fix is refactoring services/color.py and services/mini_jpeg.py to call the ffmpeg container by HTTP, which is a big rewrite. For now we accept the duplication.

### 6. Copy requirements before app code (for layer caching)
**Status**: ✅ already in place.

### 7. Combine apt-get update && install && clean into one RUN
**Status**: ✅ already in place.

### 8. Remove unused service module (wavelet.py)
**Status**: ❌ rejected.
**Why**: exercise 3 required keeping the whole S1 code, and the file is only 8 lines.

## Summary

4 accepted/in place, 4 rejected with reason. The rejected ones are standard production advice that don't apply to a lab-scoped project.
