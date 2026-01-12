"""
Health check endpoints.
"""

import os
from fastapi import APIRouter
from dependencies import Services

router = APIRouter(tags=["Health"])


@router.get("/")
async def root():
    """Root endpoint with API status and feature availability."""
    openai_service = Services.openai_service
    veo3_service = Services.veo3_service
    image_generation_service = Services.image_generation_service
    video_composition_service = Services.video_composition_service
    memory_service = Services.memory_service

    return {
        "message": "VideoHook API - Social Media Video Generation Platform",
        "status": "running",
        "features": {
            "oauth": "✓ Active - Connect social media accounts",
            "posting": "✓ Active - Post videos to social media",
            "email_notifications": "✓ Active - Email notifications for posts",
            "video_generation": "✓ Active" if openai_service else "⚠ Disabled - OPENAI_API_KEY not set",
            "structured_outputs": "✓ Active" if openai_service else "⚠ Disabled",
            "vision_api": "✓ Active" if openai_service else "⚠ Disabled",
            "veo3": "✓ Active" if veo3_service and veo3_service.project_id else "⚠ Disabled - GOOGLE_CLOUD_PROJECT_ID not set",
            "image_generation": "✓ Active" if image_generation_service and image_generation_service.project_id else "⚠ Disabled - GOOGLE_CLOUD_PROJECT_ID not set",
            "gemini_3_pro_image": "✓ Active" if image_generation_service and image_generation_service.project_id else "⚠ Disabled - GOOGLE_CLOUD_PROJECT_ID not set (uses Vertex AI)",
            "smart_composition": "✓ Active" if video_composition_service and video_composition_service.openai_client else "⚠ Disabled",
            "memory": "✓ Active" if memory_service and memory_service.is_available() else "⚠ Disabled - Check S3 and Mem0 configuration",
        },
        "model": openai_service.model if openai_service else "Not configured"
    }


@router.get("/api/health")
async def health_check():
    """Health check endpoint for monitoring."""
    openai_api_key = os.getenv('OPENAI_API_KEY')

    return {
        "status": "healthy",
        "x_api": "configured" if os.getenv("X_BEARER_TOKEN") else "missing",
        "openai_api": "configured" if openai_api_key else "missing",
        "fine_tuned_model": os.getenv("OPENAI_FINE_TUNED_MODEL") or "not configured",
        "sora_video_generation": "✓ Available"
    }
