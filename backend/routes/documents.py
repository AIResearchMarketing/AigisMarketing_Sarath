"""
Document management endpoints.
"""

import json
import re
from typing import List
from fastapi import APIRouter, HTTPException, UploadFile, File

from dependencies import Services
from models.schemas import FindCompetitorsRequest

router = APIRouter(prefix="/api", tags=["Documents"])


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document (PDF, DOCX, TXT)"""
    try:
        document_service = Services.document_service

        # Validate file type
        allowed_types = [
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain'
        ]

        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"File type not supported. Allowed types: PDF, DOC, DOCX, TXT"
            )

        # Read file content
        file_content = await file.read()

        # Validate file size (10MB limit)
        max_size = 10 * 1024 * 1024
        if len(file_content) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"File size exceeds {max_size / (1024 * 1024)}MB limit"
            )

        # Save and process document
        result = await document_service.save_document(
            file_content=file_content,
            filename=file.filename,
            content_type=file.content_type
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Document upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def list_documents():
    """List all uploaded documents"""
    try:
        document_service = Services.document_service
        documents = document_service.get_all_documents()
        return {"documents": documents}
    except Exception as e:
        print(f"[API] Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """Get document metadata and text content"""
    try:
        document_service = Services.document_service
        document = document_service.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        return document
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error getting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}/text")
async def get_document_text(document_id: str):
    """Get just the text content of a document"""
    try:
        document_service = Services.document_service
        text = document_service.get_document_text(document_id)
        if text is None:
            raise HTTPException(status_code=404, detail="Document not found")
        return {"text": text}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error getting document text: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/competitors/find")
async def find_competitors(request: FindCompetitorsRequest):
    """
    Find competitors based on brand context document.
    Analyzes the document to understand the brand and suggests relevant competitors.
    """
    try:
        document_service = Services.document_service
        openai_service = Services.openai_service

        document_id = request.document_id

        # Get document text
        document_text = document_service.get_document_text(document_id)
        if not document_text:
            raise HTTPException(status_code=404, detail="Document not found or has no text content")

        if not openai_service:
            raise HTTPException(
                status_code=400,
                detail="OpenAI API key is required for competitor analysis. Please set OPENAI_API_KEY in your backend/.env file."
            )

        print(f"[API] Finding competitors based on document: {document_id}")
        print(f"[API] Document text length: {len(document_text)} characters")

        # Use OpenAI to analyze brand context and find competitors
        prompt = f"""Based on the following brand context document, identify and suggest relevant competitors that this brand would be trying to beat or learn from.

BRAND CONTEXT DOCUMENT:
{document_text[:8000]}

Your task:
1. Analyze the brand's industry, target audience, products/services, and positioning
2. Identify 5-10 relevant competitors that:
   - Operate in the same or similar space
   - Target similar audiences
   - Offer similar products/services
   - Would be direct or indirect competitors
3. For each competitor, provide:
   - Company/brand name
   - Brief reason why they're a competitor (1-2 sentences)
   - Platform handles if relevant (Instagram, LinkedIn, etc.)

Return your response as a JSON array of objects with this structure:
[
  {{
    "name": "Competitor Name",
    "reason": "Why this is a relevant competitor",
    "platforms": ["instagram_handle", "linkedin_handle"]
  }}
]

Focus on competitors that would be valuable to analyze and learn from. Be specific and actionable."""

        # Call OpenAI to find competitors
        response = await openai_service.client.chat.completions.create(
            model=openai_service.model,
            messages=[
                {"role": "system", "content": "You are an expert market researcher who identifies competitors based on brand context. Return only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )

        # Parse the response
        response_text = response.choices[0].message.content.strip()

        # Try to extract JSON from the response
        json_match = re.search(r'```(?:json)?\s*(\[.*?\])\s*```', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(1)
        else:
            json_match = re.search(r'(\[.*\])', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1)

        competitors = json.loads(response_text)

        if not isinstance(competitors, list):
            raise ValueError("Response is not a list")

        # Limit to 10 competitors
        competitors = competitors[:10]

        print(f"[API] Found {len(competitors)} competitors")

        return {
            "competitors": competitors,
            "document_id": document_id
        }

    except json.JSONDecodeError as e:
        print(f"[API] JSON decode error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to parse competitor analysis: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error finding competitors: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to find competitors: {str(e)}")


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document"""
    try:
        document_service = Services.document_service
        success = document_service.delete_document(document_id)
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        return {"status": "success", "message": "Document deleted"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[API] Error deleting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/context")
async def get_documents_context(document_ids: List[str]):
    """Get combined text context from multiple documents"""
    try:
        document_service = Services.document_service
        context = document_service.get_documents_context(document_ids)
        return {"context": context}
    except Exception as e:
        print(f"[API] Error getting documents context: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
