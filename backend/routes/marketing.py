"""
Marketing endpoints - AIGIS marketing, post creation, and LinkedIn trends.
"""

import os
import json
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db, User, SocialMediaConnection, PostHistory
from auth_utils import get_current_user
from dependencies import Services
from utils.user_id_helper import normalize_user_id
from utils.post_memory_helper import get_memory_context, get_post_performance_context
from models.schemas import (
    AigisMarketingRequest,
    AigisMarketingResponse,
    AigisMarketingSuggestionsResponse,
    MarketingPostRequest,
    MarketingPostResponse,
    MarketingPostSuggestionsResponse,
    PostVideoRequest,
    PostVideoResponse
)

router = APIRouter(tags=["Marketing"])


@router.post("/api/post/video", response_model=PostVideoResponse)
async def post_video(
    request: PostVideoRequest,
    db: Session = Depends(get_db)
):
    """Post video to connected social media accounts"""
    posting_service = Services.posting_service

    connections = db.query(SocialMediaConnection).filter(
        SocialMediaConnection.id.in_(request.connection_ids),
        SocialMediaConnection.is_active == True
    ).all()

    if not connections:
        raise HTTPException(status_code=400, detail="No valid connections found")

    results = []
    errors = []

    for connection in connections:
        try:
            if connection.platform == "instagram":
                result = await posting_service.post_to_instagram(
                    access_token=connection.access_token,
                    video_url=request.video_url,
                    caption=request.caption,
                    account_id=connection.account_id
                )
            elif connection.platform == "linkedin":
                result = await posting_service.post_to_linkedin(
                    access_token=connection.access_token,
                    video_url=request.video_url,
                    caption=request.caption,
                    person_urn=f"urn:li:person:{connection.account_id}"
                )
            elif connection.platform == "x":
                result = await posting_service.post_to_x(
                    access_token=connection.access_token,
                    video_url=request.video_url,
                    caption=request.caption
                )
            elif connection.platform == "tiktok":
                result = await posting_service.post_to_tiktok(
                    access_token=connection.access_token,
                    video_url=request.video_url,
                    caption=request.caption
                )
            else:
                errors.append({
                    "platform": connection.platform,
                    "error": "Platform not supported"
                })
                continue

            # Record post history
            post_history = PostHistory(
                user_id=connection.user_id,
                connection_id=connection.id,
                platform=connection.platform,
                post_id=result.get("post_id"),
                video_url=request.video_url,
                caption=request.caption,
                status="posted"
            )
            db.add(post_history)

            results.append({
                "platform": connection.platform,
                "status": "success",
                "post_id": result.get("post_id")
            })

        except Exception as e:
            errors.append({
                "platform": connection.platform,
                "error": str(e)
            })

    db.commit()

    return PostVideoResponse(
        success=len(results) > 0,
        posted=results,
        errors=errors
    )


@router.post("/api/marketing-post/create", response_model=MarketingPostResponse)
async def create_marketing_post(
    request: MarketingPostRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Create a complete marketing post with image and caption.
    Uses memories for personalized content based on logged-in user's data.
    """
    openai_service = Services.openai_service
    image_generation_service = Services.image_generation_service
    memory_service = Services.memory_service

    try:
        user_id = current_user.email if current_user else "anonymous_user"
        print(f"[API] Creating marketing post for topic: {request.topic} (User: {user_id})")

        # Get user context from Memory
        user_context = ""
        post_performance_context = ""

        if memory_service.is_available():
            user_context = await get_memory_context(
                memory_service=memory_service,
                query=f"company information business brand products services {request.brand_context or ''}",
                user_email=user_id if current_user else None
            )

            post_performance_context = await get_post_performance_context(
                memory_service=memory_service,
                user_id=user_id
            )

        # Step 1: Generate image prompt if not provided
        image_prompt = request.image_prompt
        if not image_prompt and openai_service:
            print(f"[API] Generating image prompt from topic...")
            try:
                context_section = ""
                if user_context:
                    context_section = f"\n\nUSER CONTEXT:\n{user_context}\n\nUse this context to make the image more personalized and relevant."

                image_prompt_prompt = f"""Create a detailed, ultra high-quality, photorealistic image prompt for a marketing post about: {request.topic}
{context_section}

Requirements:
- Photorealistic, professional quality
- Suitable for Instagram/LinkedIn marketing
- Clear visual message that supports the topic
- No text in the image

Return only the image generation prompt, nothing else."""

                response = await openai_service.client.chat.completions.create(
                    model=openai_service.model,
                    messages=[
                        {"role": "system", "content": "You are an expert at creating image generation prompts for marketing visuals."},
                        {"role": "user", "content": image_prompt_prompt}
                    ],
                    temperature=0.7,
                    max_tokens=500
                )

                image_prompt = response.choices[0].message.content.strip()
                print(f"[API] Generated image prompt: {image_prompt[:100]}...")
            except Exception as e:
                print(f"[API] Error generating image prompt: {e}")
                image_prompt = f"Professional marketing image for {request.topic}, photorealistic, high quality"

        # Step 2: Generate image
        print(f"[API] Generating image with nanobanana...")
        image_result = await image_generation_service.generate_image(
            prompt=image_prompt,
            model="nanobanana",
            size="1024x1024",
            quality="medium"
        )

        image_url = image_result.get("image_url")
        if not image_url:
            raise HTTPException(status_code=500, detail="Failed to generate image")

        print(f"[API] Image generated: {image_url[:50]}...")

        # Step 3: Generate caption
        print(f"[API] Generating caption...")
        caption_prompt = f"""Create an engaging social media caption for a marketing post about: {request.topic}

USER CONTEXT:
{user_context if user_context else "No specific user context available."}

POST PERFORMANCE DATA:
{post_performance_context if post_performance_context else "No previous post data available."}

Requirements:
- Engaging opening hook
- Clear value proposition
- Call to action
- Include 3-5 relevant hashtags
- Suitable for Instagram and LinkedIn
- 150-200 words

Return only the caption, nothing else."""

        caption_response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are an expert social media copywriter."},
                {"role": "user", "content": caption_prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )

        caption = caption_response.choices[0].message.content.strip()
        print(f"[API] Caption generated: {caption[:100]}...")

        # Step 4: Save to memory
        if memory_service.is_available() and current_user:
            try:
                post_memory = f"""MARKETING POST CREATED: {request.topic}

Caption: {caption}

Image prompt: {image_prompt}

Created: {datetime.now().isoformat()}"""

                await memory_service.append_to_unified_brand_context(
                    user_id=user_id,
                    new_content=post_memory,
                    content_type="marketing_post"
                )
                print(f"[API] Post saved to memory")
            except Exception as mem_error:
                print(f"[API] Error saving to memory: {mem_error}")

        return MarketingPostResponse(
            success=True,
            image_url=image_url,
            caption=caption,
            image_prompt=image_prompt,
            topic=request.topic
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Marketing post creation error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/aigis-marketing/generate", response_model=AigisMarketingResponse)
async def generate_aigis_marketing_content(
    request: AigisMarketingRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    Generate content for Aigis Marketing in 5 minutes (instead of 2-3 hours).

    Process:
    1. Brainstorm topics
    2. Outline key points
    3. Write draft
    4. Review and edit
    5. Prepare for posting (image, excerpt, tags)
    """
    openai_service = Services.openai_service
    memory_service = Services.memory_service

    try:
        user_id = current_user.email if current_user else "anonymous_user"
        print(f"[API] Generating Aigis Marketing content for topic: {request.topic} (Style: {request.style}, User: {user_id})")

        if not openai_service:
            raise HTTPException(
                status_code=400,
                detail="OpenAI API key is required. Please set OPENAI_API_KEY in your .env file."
            )

        # Get user context if available
        user_context = ""
        if memory_service.is_available():
            user_context = await get_memory_context(
                memory_service=memory_service,
                query=f"user content style preferences brand context {request.topic}",
                user_email=user_id if current_user else None
            )

        # Build style-specific instructions
        style_instructions = {
            "thought-leadership": """Create educational, evidence-based content for health tech and healthcare professionals.
            Focus on teaching and providing education on evidence generation for value creation.
            Tone: Professional, authoritative, educational, easy to understand.
            Structure: Framework-based, structured, concise with clear call to action.""",
            "company-content": """Create brand-focused content for company marketing.
            Tone: Professional, engaging, aligned with company values.
            Structure: Clear value proposition, benefits, call to action.""",
            "personal-blog": """Create personal insights and experiences content.
            Tone: Conversational, authentic, relatable.
            Structure: Story-driven, personal anecdotes, lessons learned."""
        }

        style_guide = style_instructions.get(request.style, style_instructions["thought-leadership"])

        # Generate outline and draft in one call
        content_prompt = f"""You are an expert content creator helping create high-quality {request.style} content in 5 minutes.

TOPIC: {request.topic}

STYLE GUIDE:
{style_guide}

USER CONTEXT:
{user_context if user_context else "No specific user context available."}

TASK: Create a complete article following these steps:

1. OUTLINE: Provide 5-7 key points/takeaways as a bulleted list
2. DRAFT: Write a complete, well-structured article (800-1200 words) that:
   - Follows the outline
   - Is engaging and easy to understand
   - Includes a clear call to action
   - Uses the appropriate tone for {request.style}
   - Is suitable for LinkedIn and blog posting

3. IMAGE PROMPT: Suggest an appropriate image description for this article
4. EXCERPT: Create a 2-3 sentence excerpt for blog preview (150-200 characters)
5. TAGS: Suggest 5-7 relevant tags/hashtags

Return your response in this JSON format:
{{
  "outline": ["point 1", "point 2", ...],
  "draft": "full article text here...",
  "imagePrompt": "description of image to use",
  "excerpt": "brief excerpt for blog",
  "tags": ["tag1", "tag2", ...]
}}"""

        print(f"[API] Generating content with OpenAI...")
        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert content creator specializing in creating high-quality, engaging content for LinkedIn and blogs."
                },
                {
                    "role": "user",
                    "content": content_prompt
                }
            ],
            temperature=0.7,
            max_tokens=3000,
            response_format={"type": "json_object"}
        )

        content_data = json.loads(response.choices[0].message.content)
        print(f"[API] Content generated successfully")

        return AigisMarketingResponse(
            success=True,
            outline=content_data.get("outline", []),
            draft=content_data.get("draft", ""),
            imagePrompt=content_data.get("imagePrompt", ""),
            excerpt=content_data.get("excerpt", ""),
            tags=content_data.get("tags", []),
            content=content_data.get("draft", "")
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[API] Error generating Aigis Marketing content: {e}")
        return AigisMarketingResponse(
            success=False,
            error=f"Failed to generate content: {str(e)}"
        )


@router.post("/api/aigis-marketing/brainstorm")
async def brainstorm_topics(
    request: AigisMarketingRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Step 1: Brainstorm topic ideas based on the initial topic."""
    openai_service = Services.openai_service
    memory_service = Services.memory_service

    try:
        user_id = current_user.email if current_user else "anonymous_user"
        print(f"[API] Brainstorming topics for: {request.topic}")

        if not openai_service:
            raise HTTPException(status_code=400, detail="OpenAI API key is required.")

        user_context = ""
        if memory_service.is_available():
            user_context = await get_memory_context(
                memory_service=memory_service,
                query=f"content topics expertise brand {request.topic}",
                user_email=user_id if current_user else None
            )

        prompt = f"""Based on the topic "{request.topic}", brainstorm 5 specific content ideas.

USER CONTEXT:
{user_context if user_context else "No specific context."}

For each idea, provide:
1. A catchy title
2. A brief description (1-2 sentences)
3. Target audience

Return as JSON array."""

        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are a content strategist."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        return json.loads(response.choices[0].message.content)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/aigis-marketing/outline")
async def create_outline(
    request: AigisMarketingRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Step 2: Create an outline for the selected topic."""
    openai_service = Services.openai_service

    try:
        print(f"[API] Creating outline for: {request.topic}")

        if not openai_service:
            raise HTTPException(status_code=400, detail="OpenAI API key is required.")

        prompt = f"""Create a detailed outline for an article about: {request.topic}

Style: {request.style}

Include:
1. 5-7 main sections
2. Key points under each section
3. Suggested call to action

Return as JSON."""

        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are an expert content strategist."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        return json.loads(response.choices[0].message.content)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/aigis-marketing/draft")
async def create_draft(
    request: AigisMarketingRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Step 3: Write a draft based on the outline."""
    openai_service = Services.openai_service

    try:
        print(f"[API] Creating draft for: {request.topic}")

        if not openai_service:
            raise HTTPException(status_code=400, detail="OpenAI API key is required.")

        outline = request.outline if hasattr(request, 'outline') else None

        prompt = f"""Write a complete article about: {request.topic}

Style: {request.style}
{f'Outline: {outline}' if outline else ''}

Requirements:
- 800-1200 words
- Engaging and professional
- Include a call to action
- Suitable for LinkedIn"""

        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are an expert content writer."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )

        return {"draft": response.choices[0].message.content}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/aigis-marketing/suggestions", response_model=AigisMarketingSuggestionsResponse)
async def get_aigis_suggestions(
    request: AigisMarketingRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get AI suggestions to improve the draft."""
    openai_service = Services.openai_service

    try:
        print(f"[API] Getting suggestions for: {request.topic}")

        if not openai_service:
            raise HTTPException(status_code=400, detail="OpenAI API key is required.")

        draft = request.draft if hasattr(request, 'draft') else ""

        prompt = f"""Review this article draft and provide improvement suggestions:

TOPIC: {request.topic}
STYLE: {request.style}
DRAFT: {draft}

Provide:
1. 3-5 specific improvement suggestions
2. Grammar/style fixes
3. Engagement tips

Return as JSON."""

        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are an expert content editor."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        suggestions = json.loads(response.choices[0].message.content)
        return AigisMarketingSuggestionsResponse(suggestions=suggestions)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/aigis-marketing/post")
async def post_aigis_content(
    request: dict,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Post the finalized Aigis content to connected platforms."""
    posting_service = Services.posting_service

    try:
        content = request.get("content", "")
        platforms = request.get("platforms", [])
        image_url = request.get("image_url")

        if not content:
            raise HTTPException(status_code=400, detail="Content is required")

        results = []
        errors = []

        for platform in platforms:
            try:
                # Get connection for platform
                connection = db.query(SocialMediaConnection).filter(
                    SocialMediaConnection.platform == platform,
                    SocialMediaConnection.is_active == True
                ).first()

                if not connection:
                    errors.append({"platform": platform, "error": "Not connected"})
                    continue

                if platform == "linkedin":
                    result = await posting_service.post_text_to_linkedin(
                        access_token=connection.access_token,
                        text=content,
                        image_url=image_url,
                        person_urn=f"urn:li:person:{connection.account_id}"
                    )
                    results.append({"platform": platform, "status": "success", "post_id": result.get("post_id")})
                else:
                    errors.append({"platform": platform, "error": "Platform not supported for text posts"})

            except Exception as e:
                errors.append({"platform": platform, "error": str(e)})

        return {"success": len(results) > 0, "posted": results, "errors": errors}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/marketing-post/update-performance")
async def update_post_performance(
    request: dict,
    current_user: Optional[User] = Depends(get_current_user)
):
    """Update performance metrics for a post (for learning and optimization)."""
    memory_service = Services.memory_service

    try:
        post_id = request.get("post_id")
        metrics = request.get("metrics", {})

        if not post_id:
            raise HTTPException(status_code=400, detail="post_id is required")

        user_id = current_user.email if current_user else "anonymous_user"

        # Save performance data to memory
        if memory_service.is_available():
            performance_memory = f"""POST PERFORMANCE UPDATE: {post_id}

Metrics:
- Likes: {metrics.get('likes', 0)}
- Comments: {metrics.get('comments', 0)}
- Shares: {metrics.get('shares', 0)}
- Impressions: {metrics.get('impressions', 0)}
- Engagement Rate: {metrics.get('engagement_rate', 0)}%

Updated: {datetime.now().isoformat()}"""

            await memory_service.append_to_unified_brand_context(
                user_id=user_id,
                new_content=performance_memory,
                content_type="post_performance"
            )

        return {"success": True, "message": "Performance metrics updated"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/marketing-post/suggestions", response_model=MarketingPostSuggestionsResponse)
async def get_marketing_suggestions(
    current_user: Optional[User] = Depends(get_current_user)
):
    """Get AI-powered suggestions for marketing posts based on past performance."""
    openai_service = Services.openai_service
    memory_service = Services.memory_service

    try:
        if not openai_service:
            raise HTTPException(status_code=400, detail="OpenAI API key is required.")

        user_id = current_user.email if current_user else "anonymous_user"

        # Get post performance context
        performance_context = ""
        if memory_service.is_available():
            performance_context = await get_post_performance_context(
                memory_service=memory_service,
                user_id=user_id
            )

        prompt = f"""Based on this post performance history, suggest 5 topics for new marketing posts:

PERFORMANCE HISTORY:
{performance_context if performance_context else "No previous post data available."}

For each suggestion, provide:
1. Topic
2. Why this would perform well
3. Best time to post
4. Recommended platforms

Return as JSON."""

        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are a marketing strategist."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        suggestions = json.loads(response.choices[0].message.content)
        return MarketingPostSuggestionsResponse(suggestions=suggestions.get("suggestions", []))

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
