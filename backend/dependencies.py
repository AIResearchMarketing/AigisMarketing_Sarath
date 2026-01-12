"""
Shared dependencies for FastAPI route modules.

This module centralizes:
- Database session management
- Authentication dependencies
- Service instances (initialized once, shared across routes)
"""

import os
from typing import Optional
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db, User
from auth_utils import get_current_user

# Re-export database and auth dependencies for use in route modules
__all__ = [
    'get_db',
    'get_current_user',
    'get_services',
    'Services',
]


class Services:
    """
    Container for all initialized services.
    Services are initialized once in main.py and accessed via this container.
    """
    instagram_service = None
    linkedin_service = None
    linkedin_scraper = None
    oauth_service = None
    posting_service = None
    email_service = None
    browser_automation_service = None
    veo3_service = None
    image_generation_service = None
    video_composition_service = None
    document_service = None
    memory_service = None
    notion_service = None
    google_drive_service = None
    jira_service = None
    user_context_service = None
    openai_service = None
    seo_aeo_service = None
    bedrock_service = None
    web_research_service = None

    # OAuth states (in production, use Redis)
    oauth_states = {}


def get_services() -> Services:
    """
    Dependency to access initialized services.
    Services must be initialized in main.py before routes are used.
    """
    return Services


# Helper function to require OpenAI service
def require_openai_service():
    """Dependency that ensures OpenAI service is available"""
    if Services.openai_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI service not available. Please configure OPENAI_API_KEY."
        )
    return Services.openai_service


# Helper function to require memory service
def require_memory_service():
    """Dependency that ensures memory service is available"""
    if Services.memory_service is None or not Services.memory_service.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Memory service not available. Please check S3 and Mem0 configuration."
        )
    return Services.memory_service
