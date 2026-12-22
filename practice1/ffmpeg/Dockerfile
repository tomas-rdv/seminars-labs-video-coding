FROM python:3.12-slim-trixie

# System FFmpeg/ffprobe and OpenJPEG preserve the previous P1 modes.
# imageio-ffmpeg bundles FFmpeg with libvmaf and the four required encoders.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libopenjp2-tools \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir imageio-ffmpeg==0.8.2 matplotlib==3.10.8
RUN python -c "import imageio_ffmpeg,subprocess; p=imageio_ffmpeg.get_ffmpeg_exe(); assert 'libvmaf' in subprocess.check_output([p,'-filters'],text=True); encoders=subprocess.check_output([p,'-encoders'],text=True); assert all(x in encoders for x in ('libvpx','libvpx-vp9','libx265','libaom-av1','libx264')); print(p)"

WORKDIR /app
COPY server.py p2_codec.py ./
CMD ["python", "server.py"]
