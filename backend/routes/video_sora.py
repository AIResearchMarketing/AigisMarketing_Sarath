"""
Sora video generation endpoints.
"""

import os
import io
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from dependencies import Services

router = APIRouter(prefix="/api/sora", tags=["Sora Video"])

# Default Sora model from environment
SORA_MODEL_DEFAULT = os.getenv("SORA_MODEL", "sora-2")


@router.post("/generate")
async def generate_sora_video(request: dict):
    """
    Generate a video using Sora API from a text prompt.
    Returns job ID for status polling.
    """
    openai_service = Services.openai_service

    try:
        prompt = request.get("prompt")
        model = request.get("model", SORA_MODEL_DEFAULT)
        size = request.get("size", "1280x720")
        seconds = request.get("seconds", 8)

        # Validate seconds (Sora API only accepts 4, 8, or 12)
        if seconds not in [4, 8, 12]:
            seconds = 8

        if not prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")

        print(f"[API] Creating Sora video job...")
        job_info = await openai_service.generate_sora_video(
            prompt=prompt,
            model=model,
            size=size,
            seconds=seconds
        )

        return job_info

    except Exception as e:
        print(f"[API] Sora generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{job_id}")
async def get_sora_status(job_id: str):
    """
    Check the status of a Sora video generation job.
    """
    openai_service = Services.openai_service

    try:
        status = await openai_service.get_sora_video_status(job_id)
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{job_id}")
async def download_sora_video(job_id: str):
    """
    Download a completed Sora video as MP4.
    """
    openai_service = Services.openai_service

    try:
        # First check if the video is completed
        status = await openai_service.get_sora_video_status(job_id)

        if status["status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Video not ready. Current status: {status['status']}"
            )

        # Download the video
        video_bytes = await openai_service.download_sora_video(job_id)

        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(video_bytes),
            media_type="video/mp4",
            headers={
                "Content-Disposition": f"attachment; filename=sora_{job_id}.mp4"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Download error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
