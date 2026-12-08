from fastapi import FastAPI

app = FastAPI(
    title="JPEG as a Service",
    description="API for image processing",
    version="1.0.0"
)


@app.get("/health")
def health_check():
    """Check whether the API is running."""
    return {"status": "ok"}


