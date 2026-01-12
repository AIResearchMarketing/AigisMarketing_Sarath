"""
Memory management endpoints (S3 + Mem0).
"""

import os
import tempfile
import asyncio
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from database import User
from auth_utils import get_current_user
from dependencies import Services
from utils.user_id_helper import normalize_user_id

router = APIRouter(prefix="/api/memory", tags=["Memory"])


@router.post("/query")
async def query_memories(
    query: dict,
    current_user: User = Depends(get_current_user)
):
    """
    Query memory layer for relevant context.

    Request body:
    {
        "query": "What is the project deadline?",
        "max_results": 5
    }
    """
    try:
        memory_service = Services.memory_service

        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")

        if not memory_service.is_available():
            raise HTTPException(
                status_code=503,
                detail="Memory service is not available. Please check S3 and Mem0 configuration."
            )

        user_id = normalize_user_id(current_user)
        query_text = query.get("query", "")
        max_results = query.get("max_results", 5)

        if not query_text:
            raise HTTPException(status_code=400, detail="Query text is required")

        result = await memory_service.query_memories(user_id, query_text, max_results)

        if result is None:
            raise HTTPException(
                status_code=500,
                detail="Failed to query memories. Please ensure memories are stored."
            )

        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error querying memories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_to_memory(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a document to memory layer.
    Supported formats: PDF, DOCX, TXT, etc.
    """
    try:
        memory_service = Services.memory_service
        document_service = Services.document_service

        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")

        if not memory_service.is_available():
            raise HTTPException(
                status_code=503,
                detail="Memory service is not available. Please check S3 and Mem0 configuration."
            )

        user_id = normalize_user_id(current_user)
        print(f"[API] Uploading document to Memory (S3 + Mem0) for user: {user_id}")

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name

        try:
            # Extract text from document first (for PDFs, DOCX, etc.)
            file_ext = os.path.splitext(file.filename)[1].lower()
            text_content = None

            # For PDF, DOCX, DOC, TXT - extract text and save as text memory
            if file_ext in ('.pdf', '.docx', '.doc', '.txt', '.md'):
                try:
                    text_content = await document_service.extract_text(tmp_path, file.content_type or '')
                    print(f"[API] Extracted {len(text_content)} characters from {file.filename}")
                except Exception as e:
                    print(f"[API] Warning: Failed to extract text from {file.filename}: {e}")

            # If we have extracted text, append it to unified brand context memory
            if text_content and len(text_content.strip()) > 0:
                print(f"[API] Appending document to unified brand context memory")
                document_content = f"Document: {file.filename}\n\n{text_content}"
                result = await memory_service.append_to_unified_brand_context(
                    user_id=user_id,
                    new_content=document_content,
                    content_type="document"
                )

                if result is None:
                    raise HTTPException(
                        status_code=500,
                        detail="Failed to save document to unified brand context."
                    )

                resource_id = result.get("resource_id")
                if not resource_id:
                    raise HTTPException(
                        status_code=500,
                        detail="Failed to save document: Invalid resource_id returned."
                    )

                return {
                    "success": True,
                    "resource_id": resource_id,
                    "filename": file.filename,
                    "message": "Document added to unified brand context successfully",
                    "context_updated": True,
                    "verified": True
                }
            else:
                # Fallback: Upload binary file to S3
                print(f"[API] Uploading binary file to S3 (text extraction not available)")
                result = await memory_service.upload_document(
                    user_id=user_id,
                    file_path=tmp_path,
                    filename=file.filename
                )

                if result is None:
                    raise HTTPException(
                        status_code=500,
                        detail="Failed to upload document."
                    )

                return {
                    "success": True,
                    "resource_id": result.get("resource_id"),
                    "filename": result.get("filename"),
                    "message": "Document uploaded successfully to memory layer",
                    "verified": True
                }
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error uploading to memory: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add-memory")
async def add_memory(
    request: dict,
    current_user: User = Depends(get_current_user)
):
    """
    Add a text memory to memory layer.
    For brand context related content (competitors, brand info, etc.), uses unified brand context.
    For other content, uses regular memory storage.

    Request body:
    {
        "text": "Your memory text here...",
        "collection": "optional_collection_name"
    }
    """
    try:
        memory_service = Services.memory_service

        if not memory_service.is_available():
            raise HTTPException(
                status_code=503,
                detail="Memory service is not available. Please check S3 and Mem0 configuration."
            )

        text = request.get("text", "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")

        collection = request.get("collection", "user_memories")
        user_id = normalize_user_id(current_user) if current_user else "anonymous"

        # Brand context related collections should use unified brand context
        brand_context_collections = ["competitors", "brand_context", "brand", "documents", "company", "market"]
        use_unified = collection.lower() in [c.lower() for c in brand_context_collections]

        if use_unified:
            print(f"[API] Adding to unified brand context for user: {user_id} (collection: {collection})")
            result = await memory_service.append_to_unified_brand_context(
                user_id=user_id,
                new_content=text,
                content_type=collection
            )
            message = "Content added to unified brand context successfully"
        else:
            print(f"[API] Adding text memory for user: {user_id} (collection: {collection})")
            result = await memory_service.add_text_memory(
                user_id=user_id,
                text=text,
                collection=collection
            )
            message = "Memory added successfully"

        if result is None:
            raise HTTPException(
                status_code=500,
                detail="Failed to add memory."
            )

        resource_id = result.get("resource_id")
        if not resource_id:
            raise HTTPException(
                status_code=500,
                detail="Failed to add memory: Invalid resource_id returned."
            )

        return {
            "success": True,
            "resource_id": resource_id,
            "message": message,
            "text_preview": text[:100] + "..." if len(text) > 100 else text,
            "collection": collection,
            "context_updated": use_unified,
            "verified": True
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error adding memory: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to add memory: {str(e)}")


@router.get("/status")
async def get_memory_status():
    """
    Check memory service status and availability.
    Public endpoint - no authentication required.
    """
    try:
        memory_service = Services.memory_service

        available = memory_service.is_available()
        s3_available = memory_service.s3_service.is_available() if hasattr(memory_service, 's3_service') else False
        mem0_available = memory_service.mem0_service.is_available() if hasattr(memory_service, 'mem0_service') else False

        return {
            "available": available,
            "s3_available": s3_available,
            "mem0_available": mem0_available,
            "message": "Memory service is available" if available else "Memory service is not configured. Check S3 and Mem0 configuration."
        }
    except Exception as e:
        print(f"[API] Error checking memory status: {str(e)}")
        return {
            "available": False,
            "message": f"Error checking status: {str(e)}"
        }


@router.post("/summaries")
async def get_context_summaries(
    current_user: User = Depends(get_current_user)
):
    """
    Get all 4 context summaries (Overall, Brand, Competitor, Market) using the same approach as marketing posts.
    Uses get_all_memories_context() to get all memories, then GPT to summarize for each section.
    """
    try:
        memory_service = Services.memory_service
        openai_service = Services.openai_service
        bedrock_service = Services.bedrock_service

        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")

        if not memory_service.is_available():
            raise HTTPException(
                status_code=503,
                detail="Memory service is not available. Please check S3 and Mem0 configuration."
            )

        if not openai_service:
            raise HTTPException(
                status_code=503,
                detail="OpenAI service is not available. Please set OPENAI_API_KEY environment variable."
            )

        user_id = normalize_user_id(current_user)
        print(f"[API] Getting context summaries for user: {user_id}")

        # Step 1: Get unified brand context from Memory (S3 + Mem0)
        print(f"[API] Getting unified brand context from Memory (S3 + Mem0)...")
        all_memories_context = await memory_service.get_all_memories_context(user_id)

        if not all_memories_context or len(all_memories_context.strip()) < 10:
            print(f"[API] No unified brand context found for user: {user_id}")
            return {
                "overall_summary": "No context available. Upload documents, add competitors, or generate posts to build your brand context.",
                "brand_context": "No brand context available. Upload documents about your brand, products, or services.",
                "competitor_context": "No competitor information available. Add competitors to see competitive analysis.",
                "market_context": "No market context available. Add market research or industry information."
            }

        print(f"[API] ✓ Retrieved unified brand context ({len(all_memories_context)} chars)")

        combined_brand_context = all_memories_context
        combined_competitor_context = all_memories_context

        # Step 2: Use GPT to generate summaries for each section
        async def generate_summary(prompt: str, section_name: str) -> str:
            """Helper to generate a summary using Claude (Bedrock) or OpenAI"""
            try:
                system_message = f"You are an expert at analyzing and summarizing brand context. Extract and summarize relevant information for {section_name}."
                if "competitor" in section_name.lower():
                    system_message = "You are an expert at identifying and summarizing competitor information. Your task is to extract ALL competitor names, competitive analysis, and competitive landscape information from the provided context. Be thorough and list specific competitor names when found."
                elif "brand" in section_name.lower():
                    system_message = "You are an expert at identifying and summarizing brand information. Your task is to extract ALL brand-specific details including brand guidelines, company information, products, services, company values, brand identity, and business context from the provided context. Be thorough and include specific brand details when found."

                summary = None

                # Try Bedrock (Claude Sonnet 4.5) first
                if bedrock_service and bedrock_service.is_available():
                    try:
                        sonnet_4_5_arn = "arn:aws:bedrock:us-east-1:222634391096:inference-profile/global.anthropic.claude-sonnet-4-5-20250929-v1:0"
                        print(f"[API] Using AWS Bedrock (Claude Sonnet 4.5) for {section_name} summary...")
                        summary = await bedrock_service.generate_text(
                            prompt=prompt,
                            system_message=system_message,
                            max_tokens=500,
                            temperature=0.7,
                            model=sonnet_4_5_arn,
                            use_converse_api=True
                        )
                        if summary:
                            print(f"[API] ✅ {section_name} summary generated with AWS Bedrock ({len(summary)} chars)")
                            return summary
                    except Exception as bedrock_error:
                        print(f"[API] ⚠️ AWS Bedrock failed for {section_name}: {bedrock_error}")

                # Fallback to Anthropic Claude API
                if not summary and openai_service and openai_service.claude_available:
                    try:
                        print(f"[API] Using Anthropic Claude API for {section_name} summary...")
                        summary = await openai_service.generate_text_with_claude(
                            prompt=prompt,
                            system_message=system_message,
                            max_tokens=500,
                            temperature=0.7
                        )
                        if summary:
                            print(f"[API] ✅ {section_name} summary generated with Anthropic Claude ({len(summary)} chars)")
                            return summary
                    except Exception as claude_error:
                        print(f"[API] ⚠️ Anthropic Claude API failed for {section_name}: {claude_error}")

                # Final fallback to OpenAI
                if not summary:
                    print(f"[API] Using OpenAI ({openai_service.model}) for {section_name} summary...")
                    completion = await openai_service.client.chat.completions.create(
                        model=openai_service.model,
                        messages=[
                            {"role": "system", "content": system_message},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.7,
                        max_tokens=500
                    )
                    summary = completion.choices[0].message.content.strip()
                    print(f"[API] ✅ {section_name} summary generated with OpenAI ({len(summary)} chars)")

                return summary
            except Exception as e:
                print(f"[API] Error generating {section_name} summary: {e}")
                return f"Error generating {section_name} summary. Please try again."

        # Generate all 4 summaries in parallel
        prompts = {
            "overall_summary": f"""Based on the following brand context from all stored memories, provide a comprehensive overall summary (2-3 sentences) that captures the key information about this brand, business, and context:

{all_memories_context[:8000]}

Provide a concise overall summary that gives a high-level view of the brand, business, and stored context.""",

            "brand_context": f"""Based on the following context from all stored memories, extract and summarize ONLY the brand-specific information (brand guidelines, company information, products, services, company values, brand identity, business context):

{combined_brand_context[:8000]}

Focus on brand identity, company information, products, services, and brand values. Provide a clear summary (2-3 sentences).""",

            "competitor_context": f"""Based on the following context from all stored memories, extract and summarize ALL competitor information:

{combined_competitor_context[:8000]}

Look for competitor names, competing companies, brands, or products. If you find ANY competitor names, include them. Provide a clear summary (2-4 sentences).""",

            "market_context": f"""Based on the following context from all stored memories, extract and summarize ONLY the market information (market trends, industry analysis, market research, target audience, industry context):

{all_memories_context[:8000]}

Focus on market trends, industry analysis, target audience, and market research. Provide a clear summary (2-3 sentences)."""
        }

        # Run all summaries in parallel
        tasks = [
            generate_summary(prompts["overall_summary"], "Overall Summary"),
            generate_summary(prompts["brand_context"], "Brand Context"),
            generate_summary(prompts["competitor_context"], "Competitor Context"),
            generate_summary(prompts["market_context"], "Market Context")
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        overall_summary = results[0] if not isinstance(results[0], Exception) else "Error generating overall summary."
        brand_context = results[1] if not isinstance(results[1], Exception) else "Error generating brand context summary."
        competitor_context = results[2] if not isinstance(results[2], Exception) else "Error generating competitor context summary."
        market_context = results[3] if not isinstance(results[3], Exception) else "Error generating market context summary."

        return {
            "overall_summary": overall_summary,
            "brand_context": brand_context,
            "competitor_context": competitor_context,
            "market_context": market_context
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error generating context summaries: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
