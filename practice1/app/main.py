import os
import tempfile
import subprocess
import requests

import numpy as np
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

from services.color import ColorTranslator
from services.transforms import DCTCodec
from services.mini_jpeg import MiniJPEG
from app.s2 import router as s2_router      # For 03


app = FastAPI(
    title="JPEG as a Service",
    description="API for JPEG",
    version="1.0.0"
)

app.include_router(s2_router)                 # For 03


app = FastAPI(
    title="JPEG as a Service",
    description="API for JPEG",
    version="1.0.0"
)


# JPEG luminance quantization table
QUANTIZATION_TABLE = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99]
])


@app.get("/health")
def health_check():
    return {"status": "ok"}


# 1. RGB TO YUV

class RGBInput(BaseModel):
    rgb: list[float]


@app.post("/color/rgb-to-yuv")
def rgb_to_yuv(data: RGBInput):
    if len(data.rgb) != 3:
        raise HTTPException(status_code=400, detail="RGB must contain 3 values")

    yuv = ColorTranslator.rgb2yuv(np.array(data.rgb))

    return {"yuv": yuv.tolist()}


# 2. IMAGE RESIZE

@app.post("/image/resize")
async def resize_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    factor: int = Form(2)
):
    if factor < 1:
        raise HTTPException(status_code=400, detail="Factor must be positive")

    input_path = tempfile.mktemp(suffix=os.path.splitext(file.filename)[1])
    output_path = tempfile.mktemp(suffix=".png")

    try:
        with open(input_path, "wb") as f:
            f.write(await file.read())

        ColorTranslator.resize(input_path, output_path, factor)

        background_tasks.add_task(os.remove, input_path)
        background_tasks.add_task(os.remove, output_path)

        return FileResponse(
            output_path,
            media_type="image/png",
            filename="resized.png",
            background=background_tasks
        )
    except Exception as e:
        for path in (input_path, output_path):
            if os.path.exists(path):
                os.remove(path)
        raise HTTPException(status_code=500, detail=str(e))


# 3. IMAGE CHROMA SUBSAMPLING


@app.post("/image/chroma")
async def chroma_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    chroma: str = Form("4:2:0")
):
    formats = {
        "4:4:4": "yuv444p",
        "4:2:2": "yuv422p",
        "4:2:0": "yuv420p"
    }

    if chroma not in formats:
        raise HTTPException(
            status_code=400,
            detail="Choose 4:4:4, 4:2:2 or 4:2:0"
        )

    input_path = f"/data/{file.filename}"
    output_path = f"/data/chroma_{file.filename.rsplit('.', 1)[0]}.png"

    try:
        with open(input_path, "wb") as f:
            f.write(await file.read())

        # Send processing request to FFmpeg container
        response = requests.post(
            "http://ffmpeg:9000",
            json={
                "input": input_path,
                "output": output_path,
                "pixel_format": formats[chroma]
            },
            timeout=60
        )

        response.raise_for_status()

        background_tasks.add_task(os.remove, input_path)
        background_tasks.add_task(os.remove, output_path)

        return FileResponse(
            output_path,
            media_type="image/png",
            filename=f"chroma_{chroma.replace(':', '-')}.png",
            background=background_tasks
        )

    except Exception as e:
        for path in (input_path, output_path):
            if os.path.exists(path):
                os.remove(path)

        raise HTTPException(status_code=500, detail=str(e))



# 4. MINI-JPEG ENCODING

@app.post("/jpeg/encode")
async def jpeg_encode(
    file: UploadFile = File(...),
    quality: int = Form(50)
):
    if not 1 <= quality <= 100:
        raise HTTPException(status_code=400, detail="Quality must be between 1 and 100")

    input_path = tempfile.mktemp(suffix=os.path.splitext(file.filename)[1])

    try:
        with open(input_path, "wb") as f:
            f.write(await file.read())

        original, reconstructed, compressed_size = MiniJPEG.encode_image(
            input_path,
            quality,
            QUANTIZATION_TABLE
        )

        mse = np.mean((original.astype(float) - reconstructed) ** 2)
        psnr = (
            10 * np.log10(255 ** 2 / mse)
            if mse != 0 else float("inf")
        )

        return {
            "quality": quality,
            "compressed_size": compressed_size,
            "psnr": float(psnr)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if os.path.exists(input_path):
            os.remove(input_path)


# 5. BATTLE: JPEG vs JPEG2000

@app.post("/battle")
async def battle(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_size_kb: int = Form(50)
):
    if target_size_kb < 1:
        raise HTTPException(status_code=400, detail="target_size_kb must be positive")

    base_name = file.filename.rsplit(".", 1)[0]
    original_path = f"/data/{file.filename}"
    jpeg_path = f"/data/{base_name}_battle.jpg"
    jp2_path = f"/data/{base_name}_battle.jp2"

    try:
        with open(original_path, "wb") as f:
            f.write(await file.read())

        jpeg_resp = requests.post(
            "http://ffmpeg:9000",
            json={
                "mode": "battle",
                "codec": "jpeg",
                "input": original_path,
                "output": jpeg_path,
                "target_size_kb": target_size_kb,
            },
            timeout=120,
        )
        jpeg_resp.raise_for_status()
        jpeg_result = jpeg_resp.json()

        jp2_resp = requests.post(
            "http://ffmpeg:9000",
            json={
                "mode": "battle",
                "codec": "jpeg2000",
                "input": original_path,
                "output": jp2_path,
                "target_size_kb": target_size_kb,
            },
            timeout=120,
        )
        jp2_resp.raise_for_status()
        jp2_result = jp2_resp.json()

        background_tasks.add_task(os.remove, original_path)
        background_tasks.add_task(os.remove, jpeg_path)
        background_tasks.add_task(os.remove, jp2_path)

        return {
            "target_size_kb": target_size_kb,
            "jpeg": jpeg_result,
            "jpeg2000": jp2_result,
        }

    except Exception as e:
        for path in (original_path, jpeg_path, jp2_path):
            if os.path.exists(path):
                os.remove(path)
        raise HTTPException(status_code=500, detail=str(e))
