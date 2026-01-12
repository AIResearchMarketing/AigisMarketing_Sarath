"""
Veo 3 video generation endpoints.
"""

import os
from datetime import datetime
from typing import Optional
from urllib.parse import unquote
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from database import User
from auth_utils import get_current_user
from dependencies import Services
from utils.user_id_helper import normalize_user_id
from utils.veo_helper import wait_for_video_completion_with_extensions
from utils.post_memory_helper import get_memory_context
from models.schemas import (
    Veo3GenerateRequest,
    Veo3GenerateResponse,
    Veo3StatusResponse,
    Veo3ExtendRequest,
    Veo3ExtendResponse,
    Veo3GenerateWithContextRequest,
    Veo3GenerateWithContextResponse
)

router = APIRouter(prefix="/api/veo3", tags=["Veo 3 Video"])


@router.post("/generate", response_model=Veo3GenerateResponse)
async def generate_veo3_video(request: Veo3GenerateRequest):
    """
    Generate a video using Veo 3 API
    Supports text-to-video and image-to-video generation
    """
    veo3_service = Services.veo3_service

    try:
        if not veo3_service.project_id:
            raise HTTPException(
                status_code=400,
                detail="Veo 3 not configured. Set GOOGLE_CLOUD_PROJECT_ID in your .env file"
            )

        result = await veo3_service.generate_video(
            prompt=request.prompt,
            duration=request.duration,
            resolution=request.resolution,
            image_urls=request.image_urls,
            style=request.style
        )

        return Veo3GenerateResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Veo 3 generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{job_id:path}", response_model=Veo3StatusResponse)
async def get_veo3_status(job_id: str, extend: Optional[bool] = None):
    """Check the status of a Veo 3 video generation job

    job_id can be a full operation path like:
    projects/{project}/locations/{location}/publishers/google/models/{model}/operations/{operation_id}

    If extend=true and video is completed, will automatically extend the video.
    """
    veo3_service = Services.veo3_service

    try:
        if not veo3_service.project_id:
            raise HTTPException(
                status_code=400,
                detail="Veo 3 not configured. Set GOOGLE_CLOUD_PROJECT_ID in .env"
            )

        # URL decode the job_id in case it was encoded
        job_id = unquote(job_id)

        status = await veo3_service.get_video_status(job_id)

        # Check video status
        status_value = status.get("status")
        print(f"[API] Status check - status: {status_value}")

        # If video generation failed, log the error and return immediately
        if status_value == "failed":
            error_msg = status.get("error", "Unknown error")
            print(f"[API] Video generation FAILED: {error_msg}")
            return Veo3StatusResponse(**status)

        # Check if this job needs extensions (from cache)
        extension_metadata = None
        is_extension_job = status.get("is_extension", False)

        # Check extension cache to see if this job needs extensions
        if not is_extension_job and hasattr(veo3_service, '_extension_cache'):
            for cached_job_id, cached_meta in veo3_service._extension_cache.items():
                if job_id == cached_job_id or job_id.endswith(cached_job_id) or cached_job_id.endswith(job_id):
                    extension_metadata = cached_meta
                    is_extension_job = True
                    break

        # If video is completed, check if we need to trigger extensions
        if status_value == "completed":
            if extension_metadata and extension_metadata.get("needs_extension", False):
                extensions_completed = extension_metadata.get("extensions_completed", 0)
                extension_count = extension_metadata.get("extension_count", 0)
                base_job_id = extension_metadata.get("base_job_id") or extension_metadata.get("original_job_id") or job_id

                print(f"[API] Base video completed! Extensions: {extensions_completed}/{extension_count}")

                extension_attempted = extension_metadata.get("extension_attempted", False)
                extension_failed = extension_metadata.get("extension_failed", False)

                if extensions_completed < extension_count:
                    if extension_failed:
                        print(f"[API] Extension previously failed, not retrying to prevent infinite loop")
                        status["needs_extension"] = True
                        status["extension_count"] = extension_count
                        status["extensions_completed"] = extensions_completed
                        status["error"] = extension_metadata.get("extension_error", "Extension failed")
                        return Veo3StatusResponse(**status)

                    if not extension_attempted or extensions_completed > 0:
                        try:
                            print(f"[API] Triggering extension {extensions_completed + 1}/{extension_count}...")

                            extension_metadata["extension_attempted"] = True
                            extension_metadata["extension_failed"] = False
                            veo3_service._extension_cache[base_job_id] = extension_metadata

                            source_job_id = base_job_id if extensions_completed == 0 else job_id

                            extension_result = await veo3_service.extend_video_gemini_api(
                                base_job_id=source_job_id,
                                extension_seconds=7,
                                max_extensions=1
                            )

                            extension_metadata["extensions_completed"] = extensions_completed + 1
                            extension_metadata["current_duration"] = 8 + (extension_metadata["extensions_completed"] * 7)
                            extension_metadata["last_extension_job_id"] = extension_result.get("job_id")
                            extension_metadata["extension_attempted"] = False
                            extension_metadata["extension_failed"] = False

                            new_extension_job_id = extension_result.get("job_id")
                            veo3_service._extension_cache[new_extension_job_id] = extension_metadata
                            veo3_service._extension_cache[base_job_id] = extension_metadata

                            print(f"[API] Extension {extensions_completed + 1} started! Job ID: {new_extension_job_id}")

                            status["needs_extension"] = True
                            status["extension_count"] = extension_count
                            status["extensions_completed"] = extensions_completed + 1
                            status["is_extension"] = True
                            status["status"] = "in_progress"
                            status["job_id"] = new_extension_job_id
                            return Veo3StatusResponse(**status)

                        except Exception as ext_error:
                            print(f"[API] Extension failed: {ext_error}")
                            extension_metadata["extension_failed"] = True
                            extension_metadata["extension_error"] = str(ext_error)
                            extension_metadata["extension_attempted"] = False
                            veo3_service._extension_cache[base_job_id] = extension_metadata

                            status["needs_extension"] = True
                            status["extension_count"] = extension_count
                            status["extensions_completed"] = extensions_completed
                            status["error"] = f"Extension failed: {str(ext_error)}"
                            return Veo3StatusResponse(**status)
                    else:
                        print(f"[API] Extension {extensions_completed + 1} already attempted, waiting for completion...")
                else:
                    print(f"[API] All extensions completed! Final duration: ~{8 + (extension_count * 7)}s")
                    status["needs_extension"] = True
                    status["extension_count"] = extension_count
                    status["extensions_completed"] = extensions_completed
                    status["is_extension"] = True
            else:
                if extension_metadata:
                    status["needs_extension"] = extension_metadata.get("needs_extension", False)
                    status["extension_count"] = extension_metadata.get("extension_count", 0)
                    status["extensions_completed"] = extension_metadata.get("extensions_completed", 0)
                else:
                    status["needs_extension"] = False
                    status["extension_count"] = 0
                    status["extensions_completed"] = 0
                status["is_extension"] = is_extension_job

        return Veo3StatusResponse(**status)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{job_id:path}")
async def download_veo3_video(job_id: str):
    """Download a completed Veo 3 video

    job_id can be a full operation path like:
    projects/{project}/locations/{location}/publishers/google/models/{model}/operations/{operation_id}
    """
    veo3_service = Services.veo3_service

    try:
        if not veo3_service.project_id:
            raise HTTPException(
                status_code=400,
                detail="Veo 3 not configured. Set GOOGLE_CLOUD_PROJECT_ID in .env"
            )

        job_id = unquote(job_id)

        status = await veo3_service.get_video_status(job_id)
        if status.get("status") != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Video not ready. Status: {status.get('status')}"
            )

        video_bytes = await veo3_service.get_video_bytes(job_id, status)

        return Response(
            content=video_bytes,
            media_type="video/mp4",
            headers={
                "Content-Disposition": f"attachment; filename=veo3_{job_id}.mp4"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extend", response_model=Veo3ExtendResponse)
async def extend_veo3_video(request: Veo3ExtendRequest):
    """
    Extend a previously generated Veo 3.1 video using Gemini API.
    Can extend videos 7 seconds at a time, up to 20 times (148 seconds total).
    """
    veo3_service = Services.veo3_service

    try:
        if not veo3_service.project_id:
            raise HTTPException(
                status_code=400,
                detail="Veo 3 not configured. Set GOOGLE_CLOUD_PROJECT_ID in .env"
            )

        print(f"[API] Extending Veo 3 video via Gemini API")
        print(f"[API]   Base job ID: {request.base_job_id}")
        print(f"[API]   Extension: {request.extension_seconds}s, max {request.max_extensions} extensions")

        result = await veo3_service.extend_video_gemini_api(
            base_job_id=request.base_job_id,
            extension_seconds=request.extension_seconds,
            max_extensions=request.max_extensions
        )

        return Veo3ExtendResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Extension error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-with-context", response_model=Veo3GenerateWithContextResponse)
async def generate_veo3_video_with_context(
    request: Veo3GenerateWithContextRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Generate a Veo video using Mem0 context for script generation.

    Flow:
    1. Get user context from Mem0
    2. Generate video script based on context using OpenAI/Claude
    3. Save script to Mem0 for future inspiration
    4. Generate Veo video with the script
    5. Handle extensions (if requested) and wait for completion
    6. Return final video
    """
    veo3_service = Services.veo3_service
    openai_service = Services.openai_service
    bedrock_service = Services.bedrock_service
    memory_service = Services.memory_service

    try:
        if not veo3_service.project_id:
            raise HTTPException(
                status_code=400,
                detail="Veo 3 not configured. Set GOOGLE_CLOUD_PROJECT_ID in your .env file"
            )

        if not openai_service:
            raise HTTPException(
                status_code=400,
                detail="OpenAI service not available. Set OPENAI_API_KEY in your .env file"
            )

        user_id = current_user.email.lower().strip() if current_user else "anonymous_user"
        if not current_user:
            print(f"[API] Generating video without authentication (using anonymous user)")

        print(f"[API] Generating Veo video with context for user: {user_id}")
        print(f"[API] Topic: {request.topic}")
        print(f"[API] Duration: {request.duration}s, Max extensions: {request.max_extensions}")

        # Step 1: Get user context from Mem0
        user_context = ""
        if memory_service.is_available() and current_user:
            print(f"[API] Retrieving user context from Mem0...")
            user_context = await get_memory_context(
                memory_service=memory_service,
                query=f"user background profession industry work expertise content topics brand company business documents {request.topic}",
                user_email=user_id
            )

            if user_context:
                print(f"[API] Retrieved context ({len(user_context)} chars)")
            else:
                print(f"[API] No context found in Mem0 for user")
        else:
            print(f"[API] Mem0 not available or user not authenticated - using generic script")

        # Step 2: Generate video script based on context
        print(f"[API] Generating video script from context...")

        context_section = ""
        if user_context:
            context_section = f"\n\nUSER CONTEXT (from Mem0):\n{user_context}\n\nUse this context to create a personalized, relevant video script that aligns with the user's brand and expertise."

        script_prompt = f"""Create a detailed video script for a {request.duration}-second marketing/educational video about: {request.topic}

{context_section}

Requirements:
- Create a clear, engaging narrative suitable for Veo 3 video generation
- Include specific visual descriptions that Veo can understand
- Focus on professional, high-quality content
- Make it relevant to the user's context if provided
- Structure: opening hook, main content, closing
- Total duration: {request.duration} seconds

Return a detailed video script/prompt that can be used directly with Veo 3 for video generation."""

        llm_provider = request.llm_provider or "bedrock"
        generated_script = None

        # Try Bedrock/Claude first
        if llm_provider in ["bedrock", "claude"] and bedrock_service and bedrock_service.is_available():
            try:
                print(f"[API] Using AWS Bedrock (Claude Sonnet 4.5) for script generation...")
                generated_script = await bedrock_service.generate_script(
                    prompt=script_prompt,
                    max_tokens=2000,
                    temperature=0.7
                )
                if generated_script:
                    print(f"[API] Script generated with Bedrock Claude Sonnet 4.5 ({len(generated_script)} chars)")
            except Exception as bedrock_error:
                print(f"[API] Bedrock generation failed, trying fallback: {bedrock_error}")
                generated_script = None

        # Fallback to Anthropic Claude API
        if not generated_script and llm_provider in ["claude", "bedrock"] and openai_service and openai_service.claude_available:
            try:
                print(f"[API] Trying Anthropic Claude API as fallback...")
                generated_script = await openai_service.generate_text_with_claude(
                    prompt=script_prompt,
                    system_message="You are an expert video script writer who creates detailed, visual video scripts for AI video generation.",
                    max_tokens=1000,
                    temperature=0.7
                )
                if generated_script:
                    print(f"[API] Script generated with Anthropic Claude API ({len(generated_script)} chars)")
            except Exception as claude_error:
                print(f"[API] Claude API generation failed, falling back to OpenAI: {claude_error}")

        # Final fallback to OpenAI
        if not generated_script and openai_service:
            try:
                print(f"[API] Using OpenAI ({openai_service.model}) for script generation (fallback)...")
                script_response = await openai_service.client.chat.completions.create(
                    model=openai_service.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert video script writer who creates detailed, visual video scripts for AI video generation."
                        },
                        {
                            "role": "user",
                            "content": script_prompt
                        }
                    ],
                    temperature=0.7,
                    max_tokens=1000
                )
                generated_script = script_response.choices[0].message.content.strip()
                print(f"[API] Script generated with OpenAI ({len(generated_script)} chars)")
            except Exception as script_error:
                print(f"[API] Script generation failed: {script_error}")
                generated_script = f"Create a professional marketing video about {request.topic}. Show engaging visuals, clear messaging, and high-quality production values."

        if not generated_script:
            generated_script = f"Create a professional marketing video about {request.topic}. Show engaging visuals, clear messaging, and high-quality production values."

        # Step 3: Save script to Mem0
        script_saved = False
        if memory_service.is_available() and current_user and generated_script:
            try:
                print(f"[API] Saving script to Mem0 for future inspiration...")
                script_memory_text = f"""VIDEO SCRIPT GENERATED: {request.topic}

Script created for Veo 3 video generation:
{generated_script}

Topic: {request.topic}
Duration: {request.duration} seconds
Generated at: {datetime.now().isoformat()}"""

                result = await memory_service.append_to_unified_brand_context(
                    user_id=user_id,
                    new_content=script_memory_text,
                    content_type="video_script"
                )

                if result:
                    script_saved = True
                    print(f"[API] Script saved to Mem0 memory")
            except Exception as save_error:
                print(f"[API] Error saving script to Mem0: {save_error}")

        # Step 4: Generate Veo video
        print(f"[API] Generating Veo video with script...")

        valid_durations = [4, 6, 8]
        if request.duration not in valid_durations:
            duration = min(valid_durations, key=lambda x: abs(x - request.duration))
            print(f"[API] Adjusted duration from {request.duration}s to {duration}s")
        else:
            duration = request.duration

        video_result = await veo3_service.generate_video(
            prompt=generated_script,
            duration=duration,
            resolution=request.resolution
        )

        job_id = video_result.get("job_id")
        print(f"[API] Video generation started: {job_id[:50]}...")

        # Step 5: Handle extensions and wait for completion if requested
        video_url = None
        extensions_completed = 0
        final_duration = duration

        if request.wait_for_completion:
            print(f"[API] Waiting for video to complete...")
            try:
                if request.max_extensions > 0:
                    print(f"[API] Will wait for {request.max_extensions} extensions to complete...")

                final_result = await wait_for_video_completion_with_extensions(
                    veo3_service=veo3_service,
                    job_id=job_id,
                    max_extensions=request.max_extensions,
                    check_interval=10,
                    max_wait_time=1800,
                    initial_duration=duration
                )

                video_url = final_result.get("video_url")
                extensions_completed = final_result.get("extensions_completed", 0)
                final_duration = final_result.get("final_duration", duration)

                print(f"[API] Video generation complete!")
                print(f"[API] Final duration: {final_duration}s ({extensions_completed} extensions)")

            except Exception as wait_error:
                print(f"[API] Error waiting for completion: {wait_error}")
                video_url = None

        return Veo3GenerateWithContextResponse(
            job_id=job_id,
            status="completed" if video_url else "in_progress",
            video_url=video_url,
            progress=100 if video_url else 0,
            model=video_result.get("model", "veo-3"),
            script=generated_script,
            script_saved=script_saved,
            extensions_completed=extensions_completed,
            final_duration=final_duration
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] ERROR Veo generation with context failed: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
