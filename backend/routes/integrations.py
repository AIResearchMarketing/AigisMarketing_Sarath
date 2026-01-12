"""
Integration endpoints (Notion, Google Drive, JIRA).
"""

import os
import json
import secrets
import tempfile
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import get_db, User, IntegrationConnection
from auth_utils import get_current_user
from dependencies import Services
from utils.user_id_helper import normalize_user_id
from models.schemas import (
    IntegrationConnectionResponse,
    NotionPageResponse,
    GoogleDriveFileResponse,
    JiraIssueResponse,
    ImportContentRequest
)

router = APIRouter(prefix="/api/integrations", tags=["Integrations"])


def _extract_notion_title(page: dict) -> str:
    """Extract title from Notion page object"""
    properties = page.get("properties", {})
    for prop_name, prop_data in properties.items():
        if prop_data.get("type") == "title":
            title_array = prop_data.get("title", [])
            if title_array:
                return "".join([item.get("plain_text", "") for item in title_array])
    # Fallback to page URL or ID
    return page.get("url", "").split("/")[-1] or page.get("id", "")


async def process_content_with_claude(content: str, source_name: str, source_type: str = "document") -> str:
    """
    Process content with Claude to extract key information and enhance it for brand context.
    Uses Claude (Bedrock or Anthropic API) to summarize and extract important details.
    """
    bedrock_service = Services.bedrock_service
    openai_service = Services.openai_service

    try:
        system_message = f"""You are an expert at extracting and summarizing key information from {source_type} content for brand context.

Your task is to:
1. Extract key brand information (company details, products, services, values, mission)
2. Identify important facts, statistics, and claims
3. Summarize the content concisely while preserving critical details
4. Structure the information clearly for use in brand context

Return a well-structured summary that captures the essential information from the content."""

        prompt = f"""Please process and summarize the following {source_type} content from {source_name}:

{content[:8000]}

Extract and organize the key information that would be useful for brand context and marketing content generation."""

        processed_content = None

        # Try Bedrock (Claude Sonnet 4.5) first
        if bedrock_service and bedrock_service.is_available():
            try:
                sonnet_4_5_arn = "arn:aws:bedrock:us-east-1:222634391096:inference-profile/global.anthropic.claude-sonnet-4-5-20250929-v1:0"
                print(f"[Integration] Using AWS Bedrock (Claude Sonnet 4.5) to process {source_type} from {source_name}...")
                processed_content = await bedrock_service.generate_text(
                    prompt=prompt,
                    system_message=system_message,
                    max_tokens=2000,
                    temperature=0.3,
                    model=sonnet_4_5_arn,
                    use_converse_api=True
                )
                if processed_content:
                    print(f"[Integration] Content processed with Claude Sonnet 4.5 ({len(processed_content)} chars)")
                    return processed_content
            except Exception as bedrock_error:
                print(f"[Integration] AWS Bedrock failed, trying Anthropic Claude API: {bedrock_error}")

        # Fallback to Anthropic Claude API
        if not processed_content and openai_service and openai_service.claude_available:
            try:
                print(f"[Integration] Using Anthropic Claude API to process {source_type} from {source_name}...")
                processed_content = await openai_service.generate_text_with_claude(
                    prompt=prompt,
                    system_message=system_message,
                    max_tokens=2000,
                    temperature=0.3
                )
                if processed_content:
                    print(f"[Integration] Content processed with Claude API ({len(processed_content)} chars)")
                    return processed_content
            except Exception as claude_error:
                print(f"[Integration] Anthropic Claude API failed, using original content: {claude_error}")

        # If Claude processing fails, return original content with a note
        print(f"[Integration] Claude processing not available, using original content")
        return f"[Content from {source_name}]\n\n{content}"

    except Exception as e:
        print(f"[Integration] Error processing content with Claude: {e}")
        return f"[Content from {source_name}]\n\n{content}"


@router.get("/{platform}/authorize")
async def integration_authorize(
    platform: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initiate OAuth flow for Notion, Google Drive, or Jira"""
    notion_service = Services.notion_service
    google_drive_service = Services.google_drive_service
    jira_service = Services.jira_service
    oauth_states = Services.oauth_states

    if platform not in ["notion", "google_drive", "jira"]:
        raise HTTPException(status_code=400, detail="Invalid platform. Supported: notion, google_drive, jira")

    # Generate state token
    state = secrets.token_urlsafe(32)
    oauth_states[state] = {
        "user_id": current_user.id,
        "platform": platform,
        "created_at": datetime.utcnow()
    }

    try:
        if platform == "notion":
            if not notion_service.client_id or not notion_service.client_secret:
                raise HTTPException(
                    status_code=400,
                    detail="Notion OAuth not configured. Please set NOTION_CLIENT_ID and NOTION_CLIENT_SECRET in your environment variables."
                )
            auth_url = notion_service.get_authorization_url(state)
        elif platform == "google_drive":
            if not google_drive_service.client_id:
                raise HTTPException(
                    status_code=400,
                    detail="Google Drive OAuth not configured. Set GOOGLE_DRIVE_CLIENT_ID and GOOGLE_DRIVE_CLIENT_SECRET"
                )
            auth_url = google_drive_service.get_authorization_url(state)
        elif platform == "jira":
            if not jira_service.client_id:
                raise HTTPException(
                    status_code=400,
                    detail="Jira OAuth not configured. Set JIRA_CLIENT_ID and JIRA_CLIENT_SECRET"
                )
            auth_url = jira_service.get_authorization_url(state)

        return {"auth_url": auth_url, "state": state}
    except Exception as e:
        print(f"[Integration] Error generating auth URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{platform}/callback")
async def integration_callback(
    platform: str,
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    """Handle OAuth callback for integrations"""
    notion_service = Services.notion_service
    google_drive_service = Services.google_drive_service
    jira_service = Services.jira_service
    oauth_states = Services.oauth_states

    if platform not in ["notion", "google_drive", "jira"]:
        raise HTTPException(status_code=400, detail="Invalid platform")

    # Verify state
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state token")

    state_data = oauth_states[state]
    user_id = state_data.get("user_id")

    if not user_id:
        raise HTTPException(status_code=400, detail="User not found in state")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Exchange code for token
    try:
        if platform == "notion":
            token_data = await notion_service.exchange_code_for_token(code)
            if not token_data:
                raise HTTPException(status_code=400, detail="Failed to exchange code for token")

            access_token = token_data.get("access_token")
            user_info = await notion_service.get_user_info(access_token)

            expires_in = token_data.get("expires_in", 3600)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            existing = db.query(IntegrationConnection).filter(
                IntegrationConnection.user_id == user_id,
                IntegrationConnection.platform == "notion"
            ).first()

            if existing:
                existing.access_token = access_token
                existing.token_expires_at = expires_at
                existing.is_active = True
                existing.platform_user_id = user_info.get("id") if user_info else None
                existing.platform_user_email = user_info.get("email") if user_info else None
            else:
                existing = IntegrationConnection(
                    user_id=user_id,
                    platform="notion",
                    access_token=access_token,
                    token_expires_at=expires_at,
                    platform_user_id=user_info.get("id") if user_info else None,
                    platform_user_email=user_info.get("email") if user_info else None
                )
                db.add(existing)

            db.commit()

        elif platform == "google_drive":
            token_data = await google_drive_service.exchange_code_for_token(code)
            if not token_data:
                error_detail = "Failed to exchange code for token. Common causes: redirect_uri mismatch, invalid client credentials, or code already used/expired."
                print(f"[API] Google Drive OAuth error: {error_detail}")
                raise HTTPException(status_code=400, detail=f"400: {error_detail}")

            access_token = token_data.get("access_token")
            refresh_token = token_data.get("refresh_token")

            expires_in = token_data.get("expires_in", 3600)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            existing = db.query(IntegrationConnection).filter(
                IntegrationConnection.user_id == user_id,
                IntegrationConnection.platform == "google_drive"
            ).first()

            if existing:
                existing.access_token = access_token
                existing.refresh_token = refresh_token
                existing.token_expires_at = expires_at
                existing.is_active = True
            else:
                existing = IntegrationConnection(
                    user_id=user_id,
                    platform="google_drive",
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_expires_at=expires_at
                )
                db.add(existing)

            db.commit()

        elif platform == "jira":
            token_data = await jira_service.exchange_code_for_token(code)
            if not token_data:
                raise HTTPException(status_code=400, detail="Failed to exchange code for token")

            access_token = token_data.get("access_token")
            refresh_token = token_data.get("refresh_token")

            resources = await jira_service.get_accessible_resources(access_token)
            if not resources:
                raise HTTPException(status_code=400, detail="No accessible Jira sites found")

            cloud_id = resources[0].get("id")
            site_url = resources[0].get("url", "")

            user_info = await jira_service.get_user_info(access_token, cloud_id)

            expires_in = token_data.get("expires_in", 3600)
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

            existing = db.query(IntegrationConnection).filter(
                IntegrationConnection.user_id == user_id,
                IntegrationConnection.platform == "jira"
            ).first()

            if existing:
                existing.access_token = access_token
                existing.refresh_token = refresh_token
                existing.token_expires_at = expires_at
                existing.is_active = True
                existing.platform_user_id = cloud_id
                existing.platform_user_email = user_info.get("emailAddress") if user_info else None
                if hasattr(existing, 'metadata'):
                    existing.metadata = json.dumps({"cloud_id": cloud_id, "site_url": site_url})
            else:
                existing = IntegrationConnection(
                    user_id=user_id,
                    platform="jira",
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_expires_at=expires_at,
                    platform_user_id=cloud_id,
                    platform_user_email=user_info.get("emailAddress") if user_info else None
                )
                db.add(existing)

            db.commit()

        # Clean up state
        del oauth_states[state]

        # Redirect to frontend
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        return RedirectResponse(url=f"{frontend_url}/dashboard?tab=brand-context&connected={platform}")

    except Exception as e:
        print(f"[Integration] Error in callback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=List[IntegrationConnectionResponse])
async def get_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all active integrations for the current user"""
    connections = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == current_user.id,
        IntegrationConnection.is_active == True
    ).all()

    return [
        IntegrationConnectionResponse(
            id=conn.id,
            platform=conn.platform,
            platform_user_email=conn.platform_user_email,
            is_active=conn.is_active,
            connected_at=conn.connected_at.isoformat(),
            last_synced_at=conn.last_synced_at.isoformat() if conn.last_synced_at else None
        )
        for conn in connections
    ]


@router.get("/notion/pages", response_model=List[NotionPageResponse])
async def list_notion_pages(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all pages from user's Notion workspace"""
    notion_service = Services.notion_service

    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == current_user.id,
        IntegrationConnection.platform == "notion",
        IntegrationConnection.is_active == True
    ).first()

    if not connection or not connection.access_token:
        raise HTTPException(
            status_code=404,
            detail="Notion not connected. Please connect your Notion account first."
        )

    pages = await notion_service.search_pages(connection.access_token)

    return [
        NotionPageResponse(
            id=page.get("id", ""),
            title=_extract_notion_title(page),
            url=page.get("url"),
            last_edited_time=page.get("last_edited_time")
        )
        for page in pages
    ]


@router.get("/google-drive/files", response_model=List[GoogleDriveFileResponse])
async def list_google_drive_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    mime_type: Optional[str] = None
):
    """List files from user's Google Drive"""
    google_drive_service = Services.google_drive_service

    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == current_user.id,
        IntegrationConnection.platform == "google_drive",
        IntegrationConnection.is_active == True
    ).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Google Drive not connected")

    # Refresh token if needed
    access_token = connection.access_token
    if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
        if connection.refresh_token:
            token_data = await google_drive_service.refresh_access_token(connection.refresh_token)
            if token_data:
                access_token = token_data.get("access_token")
                connection.access_token = access_token
                expires_in = token_data.get("expires_in", 3600)
                connection.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                db.commit()

    files = await google_drive_service.list_files(access_token, mime_type)

    return [
        GoogleDriveFileResponse(
            id=file.get("id", ""),
            name=file.get("name", ""),
            mimeType=file.get("mimeType", ""),
            webViewLink=file.get("webViewLink")
        )
        for file in files
    ]


@router.get("/jira/issues", response_model=List[JiraIssueResponse])
async def list_jira_issues(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    jql: Optional[str] = None
):
    """List issues from user's Jira workspace"""
    jira_service = Services.jira_service

    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.user_id == current_user.id,
        IntegrationConnection.platform == "jira",
        IntegrationConnection.is_active == True
    ).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Jira not connected")

    cloud_id = connection.platform_user_id
    if not cloud_id:
        raise HTTPException(status_code=400, detail="Jira cloud ID not found. Please reconnect.")

    # Refresh token if needed
    access_token = connection.access_token
    if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
        if connection.refresh_token:
            token_data = await jira_service.refresh_access_token(connection.refresh_token)
            if token_data:
                access_token = token_data.get("access_token")
                connection.access_token = access_token
                expires_in = token_data.get("expires_in", 3600)
                connection.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                db.commit()

    issues = await jira_service.search_issues(access_token, cloud_id, jql or "")

    return [
        JiraIssueResponse(
            id=issue.get("id", ""),
            key=issue.get("key", ""),
            summary=issue.get("fields", {}).get("summary", ""),
            status=issue.get("fields", {}).get("status", {}).get("name") if issue.get("fields", {}).get("status") else None,
            project=issue.get("fields", {}).get("project", {}).get("name") if issue.get("fields", {}).get("project") else None,
            issue_type=issue.get("fields", {}).get("issuetype", {}).get("name") if issue.get("fields", {}).get("issuetype") else None,
            priority=issue.get("fields", {}).get("priority", {}).get("name") if issue.get("fields", {}).get("priority") else None,
            assignee=issue.get("fields", {}).get("assignee", {}).get("displayName") if issue.get("fields", {}).get("assignee") else None,
            reporter=issue.get("fields", {}).get("reporter", {}).get("displayName") if issue.get("fields", {}).get("reporter") else None,
            created=issue.get("fields", {}).get("created"),
            updated=issue.get("fields", {}).get("updated"),
            url=None
        )
        for issue in issues
    ]


@router.post("/import")
async def import_content(
    request: ImportContentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Import content from Notion, Google Drive, or Jira to unified brand context"""
    notion_service = Services.notion_service
    google_drive_service = Services.google_drive_service
    jira_service = Services.jira_service
    memory_service = Services.memory_service
    document_service = Services.document_service

    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.id == request.integration_id,
        IntegrationConnection.user_id == current_user.id,
        IntegrationConnection.is_active == True
    ).first()

    platform = connection.platform if connection else "notion"

    if not connection and platform != "notion":
        raise HTTPException(status_code=404, detail="Integration not found")

    if platform == "notion" and not connection and not notion_service.internal_token:
        raise HTTPException(status_code=404, detail="Notion not connected and no internal token configured")

    user_id = normalize_user_id(current_user)
    imported_items = []
    errors = []

    try:
        if platform == "notion":
            access_token = connection.access_token if connection else None
            for page_id in request.item_ids:
                try:
                    raw_content = await notion_service.get_page_content(access_token, page_id)
                    if not raw_content:
                        errors.append({"id": page_id, "error": "Failed to fetch content"})
                        continue

                    page_name = f"Notion Page {page_id}"
                    try:
                        import httpx
                        async with httpx.AsyncClient() as client:
                            token = notion_service.get_token(access_token)
                            if token:
                                page_response = await client.get(
                                    f"https://api.notion.com/v1/pages/{page_id}",
                                    headers={
                                        "Authorization": f"Bearer {token}",
                                        "Notion-Version": "2022-06-28"
                                    }
                                )
                                if page_response.status_code == 200:
                                    page_data = page_response.json()
                                    properties = page_data.get("properties", {})
                                    for prop_name, prop_data in properties.items():
                                        if prop_data.get("type") == "title":
                                            title_array = prop_data.get("title", [])
                                            if title_array:
                                                page_name = "".join([item.get("plain_text", "") for item in title_array])
                                                break
                    except Exception as title_error:
                        print(f"[Integration] Could not get Notion page title: {title_error}")

                    print(f"[Integration] Processing Notion page '{page_name}' with Claude...")
                    processed_content = await process_content_with_claude(
                        content=raw_content,
                        source_name=page_name,
                        source_type="notion page"
                    )

                    document_content = f"Notion Page: {page_name}\n\n{processed_content}"
                    result = await memory_service.append_to_unified_brand_context(
                        user_id=user_id,
                        new_content=document_content,
                        content_type="notion_page"
                    )

                    if result is None:
                        errors.append({"id": page_id, "error": "Failed to save to unified brand context"})
                        continue

                    resource_id = result.get("resource_id")
                    imported_items.append({
                        "id": page_id,
                        "resource_id": resource_id,
                        "name": page_name,
                        "context_updated": True
                    })
                    print(f"[Integration] Notion page '{page_name}' added to unified brand context")
                except Exception as e:
                    print(f"[Integration] Error importing Notion page {page_id}: {e}")
                    errors.append({"id": page_id, "error": str(e)})

        elif connection.platform == "google_drive":
            access_token = connection.access_token
            if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
                if connection.refresh_token:
                    token_data = await google_drive_service.refresh_access_token(connection.refresh_token)
                    if token_data:
                        access_token = token_data.get("access_token")

            for file_id in request.item_ids:
                try:
                    metadata = await google_drive_service.get_file_metadata(access_token, file_id)
                    if not metadata:
                        errors.append({"id": file_id, "error": "Failed to fetch metadata"})
                        continue

                    file_name = metadata.get("name", f"Google Drive File {file_id}")
                    mime_type = metadata.get("mimeType", "")

                    raw_content = await google_drive_service.get_file_content(access_token, file_id, mime_type)
                    if not raw_content:
                        errors.append({"id": file_id, "error": "Failed to fetch content"})
                        continue

                    processed_content = raw_content
                    if mime_type in ('application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                     'application/msword', 'application/vnd.google-apps.document'):
                        try:
                            import httpx
                            async with httpx.AsyncClient() as client:
                                file_response = await client.get(
                                    f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media",
                                    headers={"Authorization": f"Bearer {access_token}"},
                                    timeout=30.0
                                )
                                file_response.raise_for_status()
                                file_bytes = file_response.content

                            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file_name)[1]) as tmp_file:
                                tmp_file.write(file_bytes)
                                tmp_path = tmp_file.name

                            try:
                                extracted_text = await document_service.extract_text(tmp_path, mime_type)
                                if extracted_text and len(extracted_text.strip()) > 0:
                                    processed_content = extracted_text
                                    print(f"[Integration] Extracted {len(extracted_text)} characters from {file_name}")
                            except Exception as extract_error:
                                print(f"[Integration] Warning: Failed to extract text from {file_name}: {extract_error}")
                            finally:
                                try:
                                    os.unlink(tmp_path)
                                except:
                                    pass
                        except Exception as download_error:
                            print(f"[Integration] Warning: Failed to download file for text extraction: {download_error}")

                    print(f"[Integration] Processing Google Drive file '{file_name}' with Claude...")
                    enhanced_content = await process_content_with_claude(
                        content=processed_content,
                        source_name=file_name,
                        source_type="google drive file"
                    )

                    document_content = f"Google Drive File: {file_name}\n\n{enhanced_content}"
                    result = await memory_service.append_to_unified_brand_context(
                        user_id=user_id,
                        new_content=document_content,
                        content_type="google_drive_file"
                    )

                    if result is None:
                        errors.append({"id": file_id, "error": "Failed to save to unified brand context"})
                        continue

                    resource_id = result.get("resource_id")
                    imported_items.append({
                        "id": file_id,
                        "resource_id": resource_id,
                        "name": file_name,
                        "context_updated": True
                    })
                    print(f"[Integration] Google Drive file '{file_name}' added to unified brand context")
                except Exception as e:
                    print(f"[Integration] Error importing Google Drive file {file_id}: {e}")
                    errors.append({"id": file_id, "error": str(e)})

        elif connection.platform == "jira":
            cloud_id = connection.platform_user_id
            if not cloud_id:
                errors.append({"error": "Jira cloud ID not found. Please reconnect."})
            else:
                access_token = connection.access_token
                if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
                    if connection.refresh_token:
                        token_data = await jira_service.refresh_access_token(connection.refresh_token)
                        if token_data:
                            access_token = token_data.get("access_token")
                            connection.access_token = access_token
                            expires_in = token_data.get("expires_in", 3600)
                            connection.token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                            db.commit()

                for issue_key in request.item_ids:
                    try:
                        raw_content = await jira_service.get_issue_content(access_token, cloud_id, issue_key)
                        if not raw_content:
                            errors.append({"id": issue_key, "error": "Failed to fetch content"})
                            continue

                        print(f"[Integration] Processing Jira issue '{issue_key}' with Claude...")
                        processed_content = await process_content_with_claude(
                            content=raw_content,
                            source_name=issue_key,
                            source_type="jira issue"
                        )

                        document_content = f"Jira Issue: {issue_key}\n\n{processed_content}"
                        result = await memory_service.append_to_unified_brand_context(
                            user_id=user_id,
                            new_content=document_content,
                            content_type="jira_issue"
                        )

                        if result is None:
                            errors.append({"id": issue_key, "error": "Failed to save to unified brand context"})
                            continue

                        resource_id = result.get("resource_id")
                        imported_items.append({
                            "id": issue_key,
                            "resource_id": resource_id,
                            "name": issue_key,
                            "context_updated": True
                        })
                        print(f"[Integration] Jira issue '{issue_key}' added to unified brand context")
                    except Exception as e:
                        print(f"[Integration] Error importing Jira issue {issue_key}: {e}")
                        errors.append({"id": issue_key, "error": str(e)})

        # Update last_synced_at
        if connection:
            connection.last_synced_at = datetime.utcnow()
            db.commit()

        return {
            "success": True,
            "imported": imported_items,
            "errors": errors
        }
    except Exception as e:
        print(f"[Integration] Error importing content: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{integration_id}")
async def disconnect_integration(
    integration_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Disconnect an integration"""
    connection = db.query(IntegrationConnection).filter(
        IntegrationConnection.id == integration_id,
        IntegrationConnection.user_id == current_user.id
    ).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Integration not found")

    connection.is_active = False
    db.commit()

    return {"message": "Integration disconnected successfully"}
