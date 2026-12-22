"""Initial, context-free draft of the resolution endpoint (not used by the app)."""
import subprocess
from fastapi import FastAPI

app = FastAPI()


@app.get("/resolution")
def resolution(input_path: str, output_path: str, width: int, height: int):
    subprocess.run(
        ["ffmpeg", "-y", "-i", input_path, "-vf",
         f"scale={width}:{height}", output_path],
        check=True,
    )
    return {"output": output_path}
