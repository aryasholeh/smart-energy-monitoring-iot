"""Serve the original-style V8 dashboard same-origin with FastAPI."""
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()
FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "index.html"

@router.get("/dashboard-v8", include_in_schema=False)
def dashboard_v8():
    if not FRONTEND.is_file():
        raise HTTPException(404, "File frontend/index.html belum tersedia.")
    return FileResponse(FRONTEND, media_type="text/html", headers={"Cache-Control":"no-store"})
