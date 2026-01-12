"""
Video composition endpoints - smart composition, informational videos, and document-to-video.
These are complex endpoints that integrate multiple services.
"""

import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from database import User
from auth_utils import get_current_user
from dependencies import Services
from utils.post_memory_helper import get_memory_context
from models.schemas import (
    SmartVideoCompositionRequest,
    SmartVideoCompositionResponse,
    InformationalVideoRequest,
    InformationalVideoResponse,
    VideoOptionsRequest,
    VideoOptionsResponse,
    DocumentVideoRequest,
    DocumentVideoResponse,
    ImageGenerateRequest,
    ImageGenerateResponse
)

router = APIRouter(prefix="/api", tags=["Video Composition"])

# Default Sora model from environment
SORA_MODEL_DEFAULT = os.getenv("SORA_MODEL", "sora-2")


@router.post("/image/generate", response_model=ImageGenerateResponse)
async def generate_image(request: ImageGenerateRequest):
    """
    Generate an image using Google Imagen via Vertex AI
    """
    image_generation_service = Services.image_generation_service

    try:
        if request.model.startswith("dall-e"):
            raise HTTPException(
                status_code=400,
                detail="DALL-E is no longer supported. Please use 'nanobanana' or 'gemini-3-pro-image' model."
            )

        result = await image_generation_service.generate_image(
            prompt=request.prompt,
            model=request.model,
            size=request.size,
            quality=request.quality,
            style=request.style,
            n=request.n,
            aspect_ratio=request.aspect_ratio
        )

        print(f"[API] Image generation result keys: {list(result.keys())}")
        return ImageGenerateResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Image generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/video/smart-composition", response_model=SmartVideoCompositionResponse)
async def create_smart_video_composition(request: SmartVideoCompositionRequest):
    """
    Create a smart, informative video by:
    1. Generating images from prompts
    2. Intelligently composing them into a Veo 3 video
    3. Using AI to determine optimal placement and transitions
    """
    image_generation_service = Services.image_generation_service
    video_composition_service = Services.video_composition_service
    veo3_service = Services.veo3_service
    openai_service = Services.openai_service

    try:
        print(f"[API] Creating smart video composition with {len(request.image_prompts)} images")

        # Step 1: Generate images
        image_results = await image_generation_service.generate_multiple_images(
            request.image_prompts,
            model="nanobanana",
            size="1024x1024",
            quality="medium"
        )

        image_urls = [r.get("image_url") for r in image_results if r.get("image_url")]
        image_descriptions = [r.get("revised_prompt", prompt) for r, prompt in zip(image_results, request.image_prompts) if r.get("image_url")]

        if not image_urls:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate any images"
            )

        print(f"[API] Generated {len(image_urls)} images successfully")

        # Step 2: Create smart video composition
        composition_data = await video_composition_service.create_smart_video_script(
            video_prompt=request.video_prompt,
            image_urls=image_urls,
            image_descriptions=image_descriptions,
            target_duration=request.target_duration,
            style=request.style
        )

        print(f"[API] Created smart video script: {composition_data['enhanced_prompt'][:100]}...")

        # Step 3: Generate video using Veo 3 or Sora
        video_job_id = None
        video_model = "veo-3"

        if request.use_veo3 and veo3_service.project_id:
            try:
                print(f"[API] Generating video with Veo 3...")
                veo3_result = await veo3_service.generate_video(
                    prompt=composition_data["enhanced_prompt"],
                    duration=request.target_duration,
                    resolution="1280x720",
                    image_urls=image_urls,
                    style=request.style
                )
                video_job_id = veo3_result.get("job_id")
                video_model = "veo-3"
                print(f"[API] Veo 3 video job created: {video_job_id}")
            except Exception as veo3_error:
                print(f"[API] Veo 3 generation failed, falling back to Sora: {veo3_error}")
                request.use_veo3 = False

        if not video_job_id and openai_service:
            try:
                print(f"[API] Generating video with Sora...")
                sora_result = await openai_service.generate_sora_video(
                    prompt=composition_data["enhanced_prompt"],
                    model=SORA_MODEL_DEFAULT,
                    size="1280x720",
                    seconds=request.target_duration
                )
                video_job_id = sora_result.get("job_id")
                video_model = "sora-2"
                print(f"[API] Sora video job created: {video_job_id}")
            except Exception as sora_error:
                print(f"[API] Sora generation also failed: {sora_error}")

        return SmartVideoCompositionResponse(
            topic=request.video_prompt,
            image_urls=image_urls,
            image_descriptions=image_descriptions,
            video_script=composition_data["enhanced_prompt"],
            composition_data=composition_data,
            video_job_id=video_job_id,
            video_model=video_model,
            generated_images=image_results
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Smart composition error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/video/options", response_model=VideoOptionsResponse)
async def get_video_options(request: VideoOptionsRequest):
    """
    Generate multiple video options from documents for user to choose from.
    """
    openai_service = Services.openai_service
    document_service = Services.document_service
    memory_service = Services.memory_service

    try:
        if not openai_service:
            raise HTTPException(
                status_code=400,
                detail="OpenAI API key required. Please set OPENAI_API_KEY in your backend/.env file."
            )

        print(f"[API] Generating {request.num_options} video options from {len(request.document_ids)} document(s)")

        # Get document context
        document_context = document_service.get_documents_context(request.document_ids)
        if not document_context or len(document_context.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Documents appear to be empty or could not be processed."
            )

        # Enhance with memory context
        memory_query = document_context[:200] if document_context else ""
        memory_context = await get_memory_context(
            memory_service=memory_service,
            query=memory_query,
            user_email=None
        )
        if memory_context:
            document_context = f"{memory_context}\n\n{document_context}"
            print(f"[API] Enhanced document context with memories")

        # Generate video options
        video_model = getattr(request, 'video_model', 'sora-2') or 'sora-2'
        print(f"[API] Generating video options with model: {video_model}")
        options = await openai_service.generate_video_options(
            document_context=document_context,
            num_options=request.num_options or 3,
            video_model=video_model
        )

        return {"options": options}

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error generating video options: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/video/from-documents", response_model=DocumentVideoResponse)
async def create_video_from_documents(request: DocumentVideoRequest):
    """
    Create marketing videos from uploaded documents.
    Uses document content as context to generate personalized marketing videos.

    This is a complex endpoint that:
    1. Gets document context
    2. Performs web research on companies mentioned
    3. Generates video options or uses pre-approved script
    4. Creates video with Sora or Veo 3
    """
    openai_service = Services.openai_service
    document_service = Services.document_service
    memory_service = Services.memory_service
    web_research_service = Services.web_research_service
    veo3_service = Services.veo3_service

    try:
        if not openai_service:
            raise HTTPException(
                status_code=400,
                detail="OpenAI API key required for video generation."
            )

        print(f"[API] Creating marketing video from {len(request.document_ids)} document(s)")
        if request.topic:
            print(f"[API] Topic (user-specified): {request.topic}")
        if request.duration:
            print(f"[API] Duration (user-specified): {request.duration} seconds")

        # Step 1: Get document context
        print(f"[API] Retrieving context from documents...")
        try:
            document_context = document_service.get_documents_context(request.document_ids)
            print(f"[API] Document context retrieved ({len(document_context)} characters)")
        except Exception as doc_error:
            print(f"[API] Error retrieving document context: {doc_error}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to retrieve document context: {str(doc_error)}"
            )

        if not document_context or len(document_context.strip()) < 50:
            raise HTTPException(
                status_code=400,
                detail="Documents appear to be empty or could not be processed."
            )

        # Get memory context for enhanced personalization
        memory_query = f"{request.topic or ''} {document_context[:200]}".strip()
        memory_context = await get_memory_context(
            memory_service=memory_service,
            query=memory_query,
            user_email=None
        )

        if memory_context:
            document_context = f"{memory_context}\n\n{document_context}"
            print(f"[API] Enhanced document context with memories ({len(memory_context)} chars)")

        # Step 2: Web research
        web_research_context = ""
        try:
            print(f"[API] Starting web research for companies in documents...")
            research_data = await web_research_service.research_companies_from_document(document_context)

            if research_data.get("companies_found"):
                main_company = research_data.get("main_company")
                if main_company:
                    print(f"[API] Main company identified: {main_company}")

                web_research_context = web_research_service.format_research_for_ai(research_data)
                print(f"[API] Web research context: {len(web_research_context)} characters")
        except Exception as web_error:
            print(f"[API] Web research error (continuing without it): {web_error}")

        if web_research_context:
            document_context = f"{document_context}\n\n{web_research_context}"

        # Step 3: Generate video or use pre-approved script
        video_model = request.video_model or "sora-2"
        print(f"[API] Video model: {video_model}, Script approved: {request.approved}")

        script_result = None
        video_script = None
        sora_prompt = None

        if request.approved and request.script:
            print(f"[API] Using pre-approved script ({len(request.script)} characters)")
            video_script = request.script
            sora_prompt = request.script
            script_result = {
                "script": request.script,
                "sora_prompt": request.script,
                "ai_decisions": {
                    "duration": request.duration or (60 if video_model in ["veo-3", "veo3"] else 8),
                    "topic": request.topic or "Professional Content",
                    "audience": request.target_audience or "Professional Audience"
                },
                "linkedin_optimization": "",
                "key_insights": "",
                "document_analysis": ""
            }
        else:
            # Generate script from document context
            print(f"[API] Generating video script from documents...")
            script_result = await openai_service.generate_document_video_script(
                document_context=document_context,
                topic=request.topic,
                target_audience=request.target_audience,
                duration=request.duration,
                video_model=video_model
            )
            video_script = script_result.get("script", "")
            sora_prompt = script_result.get("sora_prompt", video_script)

        # Step 4: Generate video
        video_job_id = None

        if video_model in ["veo-3", "veo3"] and veo3_service and veo3_service.project_id:
            try:
                print(f"[API] Generating video with Veo 3...")
                duration = script_result.get("ai_decisions", {}).get("duration", 8)
                # Veo 3 supports 4, 6, 8 seconds
                valid_durations = [4, 6, 8]
                if duration not in valid_durations:
                    duration = min(valid_durations, key=lambda x: abs(x - duration))

                veo_result = await veo3_service.generate_video(
                    prompt=sora_prompt,
                    duration=duration,
                    resolution="1280x720"
                )
                video_job_id = veo_result.get("job_id")
                print(f"[API] Veo 3 video job created: {video_job_id}")
            except Exception as veo_error:
                print(f"[API] Veo 3 generation failed: {veo_error}")

        if not video_job_id:
            try:
                print(f"[API] Generating video with Sora...")
                duration = script_result.get("ai_decisions", {}).get("duration", 8)
                # Sora supports 4, 8, 12 seconds
                if duration not in [4, 8, 12]:
                    duration = 8

                sora_result = await openai_service.generate_sora_video(
                    prompt=sora_prompt,
                    model=video_model if "sora" in video_model else SORA_MODEL_DEFAULT,
                    size="1280x720",
                    seconds=duration
                )
                video_job_id = sora_result.get("job_id")
                print(f"[API] Sora video job created: {video_job_id}")
            except Exception as sora_error:
                print(f"[API] Sora generation failed: {sora_error}")

        return DocumentVideoResponse(
            script=video_script,
            sora_prompt=sora_prompt,
            ai_decisions=script_result.get("ai_decisions", {}),
            linkedin_optimization=script_result.get("linkedin_optimization", ""),
            key_insights=script_result.get("key_insights", ""),
            document_analysis=script_result.get("document_analysis", ""),
            video_job_id=video_job_id,
            video_model=video_model,
            video_options=script_result.get("video_options")
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error creating document video: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
