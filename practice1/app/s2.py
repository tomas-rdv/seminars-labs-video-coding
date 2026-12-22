"""Stub for S2 router. Will be replaced by the real implementation."""
from fastapi import APIRouter

router = APIRouter(prefix="/s2", tags=["S2 (stub)"])


@router.get("/health")
def s2_stub():
    return {"status": "s2 router stub - not implemented yet"}