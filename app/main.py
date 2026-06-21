import io
import json
import logging
import os
import shutil
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from PIL import Image

from app.services.huggingface_service import (
    HuggingFaceServiceError,
    check_connection,
    generate_background,
    get_image_dimensions,
    remove_background,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("cutcanvas.api")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
load_dotenv(PROJECT_ROOT / ".env")

UPLOAD_FOLDER = BASE_DIR / "uploads"
OUTPUT_FOLDER = BASE_DIR / "outputs"
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", "10")) * 1024 * 1024
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="CutCanvas API",
    description="AI-powered image layer extraction platform",
    version="1.0.0",
)

cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in cors_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _validate_extension(filename: str) -> str:
    extension = Path(filename or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Supported formats: PNG, JPG, JPEG, WEBP.",
        )
    return extension


def _job_dir(job_id: str) -> Path:
    return OUTPUT_FOLDER / job_id


def _public_url(path: str) -> str:
    return f"{API_BASE_URL.rstrip('/')}{path}"


@app.get("/")
def home():
    return {
        "status": "success",
        "message": "CutCanvas API is running",
        "version": "1.0.0",
        "endpoints": {
            "upload": "POST /upload",
            "remove_background": "POST /remove-background",
            "download": "GET /download/{id}/{filename}",
            "download_zip": "GET /download-zip/{id}",
        },
    }


@app.get("/health/huggingface")
def huggingface_health():
    return check_connection()


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    extension = _validate_extension(file.filename)
    contents = await file.read()

    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB.",
        )

    try:
        with Image.open(io.BytesIO(contents)) as image:
            image.verify()
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file. Please upload a valid PNG, JPG, JPEG, or WEBP image.",
        ) from exc

    job_id = str(uuid.uuid4())
    job_path = _job_dir(job_id)
    job_path.mkdir(parents=True, exist_ok=True)

    original_name = f"original{extension}"
    original_path = job_path / original_name
    original_path.write_bytes(contents)

    width, height = get_image_dimensions(contents)

    return JSONResponse(
        {
            "success": True,
            "id": job_id,
            "filename": file.filename,
            "original_url": _public_url(f"/download/{job_id}/{original_name}"),
            "width": width,
            "height": height,
            "size_bytes": len(contents),
        }
    )


class RemoveBackgroundRequest(BaseModel):
    id: str


@app.post("/remove-background")
async def remove_background_route(payload: RemoveBackgroundRequest):
    job_id = payload.id
    job_path = _job_dir(job_id)
    if not job_path.exists():
        raise HTTPException(status_code=404, detail="Upload not found. Please upload an image first.")

    original_files = [
        path
        for path in job_path.iterdir()
        if path.is_file() and path.name.startswith("original")
    ]
    if not original_files:
        raise HTTPException(status_code=404, detail="Original image not found for this job.")

    original_path = original_files[0]
    original_bytes = original_path.read_bytes()

    try:
        logger.info("Processing job %s | original_bytes=%d", job_id, len(original_bytes))
        subject_bytes = remove_background(original_bytes)
        background_bytes = generate_background(original_bytes, subject_bytes)
        logger.info(
            "Job %s complete | subject_bytes=%d | background_bytes=%d",
            job_id,
            len(subject_bytes),
            len(background_bytes),
        )
    except HuggingFaceServiceError as exc:
        logger.error(
            "Job %s failed | status=%s | error=%s | details=%s",
            job_id,
            exc.status_code,
            exc.message,
            exc.details,
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    subject_path = job_path / "subject.png"
    background_path = job_path / "background.png"
    subject_path.write_bytes(subject_bytes)
    background_path.write_bytes(background_bytes)

    subject_width, subject_height = get_image_dimensions(subject_bytes)
    background_width, background_height = get_image_dimensions(background_bytes)
    original_width, original_height = get_image_dimensions(original_bytes)

    metadata = {
        "id": job_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "original": {
            "filename": original_path.name,
            "width": original_width,
            "height": original_height,
            "size_bytes": len(original_bytes),
        },
        "subject": {
            "filename": "subject.png",
            "width": subject_width,
            "height": subject_height,
            "size_bytes": len(subject_bytes),
        },
        "background": {
            "filename": "background.png",
            "width": background_width,
            "height": background_height,
            "size_bytes": len(background_bytes),
        },
        "model": os.getenv("HF_MODEL_ID", "briaai/RMBG-2.0"),
    }

    metadata_path = job_path / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return JSONResponse(
        {
            "success": True,
            "id": job_id,
            "status": "completed",
            "original_url": _public_url(f"/download/{job_id}/{original_path.name}"),
            "subject_url": _public_url(f"/download/{job_id}/subject.png"),
            "background_url": _public_url(f"/download/{job_id}/background.png"),
            "zip_url": _public_url(f"/download-zip/{job_id}"),
            "metadata": metadata,
        }
    )


@app.get("/download/{job_id}/{filename}")
def download_file(job_id: str, filename: str):
    safe_name = Path(filename).name
    file_path = _job_dir(job_id) / safe_name

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found.")

    media_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".json": "application/json",
        ".zip": "application/zip",
    }
    media_type = media_types.get(file_path.suffix.lower(), "application/octet-stream")

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=safe_name,
    )


@app.get("/download-zip/{job_id}")
def download_zip(job_id: str):
    job_path = _job_dir(job_id)
    if not job_path.exists():
        raise HTTPException(status_code=404, detail="Job not found.")

    required_files = ["subject.png", "background.png", "metadata.json"]
    for name in required_files:
        if not (job_path / name).exists():
            raise HTTPException(
                status_code=404,
                detail="Processing not complete. Generate layers before downloading the ZIP.",
            )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in required_files:
            archive.write(job_path / name, arcname=name)

    buffer.seek(0)
    headers = {"Content-Disposition": f'attachment; filename="cutcanvas-{job_id}.zip"'}

    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers=headers,
    )


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job_path = _job_dir(job_id)
    if not job_path.exists():
        raise HTTPException(status_code=404, detail="Job not found.")

    original_files = [
        path
        for path in job_path.iterdir()
        if path.is_file() and path.name.startswith("original")
    ]
    subject_path = job_path / "subject.png"
    background_path = job_path / "background.png"
    metadata_path = job_path / "metadata.json"

    if not original_files:
        raise HTTPException(status_code=404, detail="Original image not found for this job.")

    original_path = original_files[0]
    metadata = None
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    response = {
        "success": True,
        "id": job_id,
        "status": "completed" if subject_path.exists() else "uploaded",
        "original_url": _public_url(f"/download/{job_id}/{original_path.name}"),
        "subject_url": _public_url(f"/download/{job_id}/subject.png") if subject_path.exists() else None,
        "background_url": _public_url(f"/download/{job_id}/background.png") if background_path.exists() else None,
        "zip_url": _public_url(f"/download-zip/{job_id}") if subject_path.exists() else None,
        "metadata": metadata,
    }

    return JSONResponse(response)


@app.delete("/jobs/{job_id}")
def delete_job(job_id: str):
    job_path = _job_dir(job_id)
    if job_path.exists():
        shutil.rmtree(job_path)
    return {"success": True, "id": job_id}
