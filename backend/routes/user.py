"""
User context and preferences endpoints.
"""

import json
from fastapi import APIRouter, HTTPException

from dependencies import Services
from models.schemas import UserPreferencesRequest, UserPreferencesResponse, UserContextResponse

router = APIRouter(prefix="/api/user", tags=["User"])


@router.post("/preferences", response_model=UserPreferencesResponse)
async def update_user_preferences(request: UserPreferencesRequest):
    """
    Update user preferences for personalized content generation.
    These preferences will be used to enhance future script and video generation.
    """
    try:
        user_context_service = Services.user_context_service

        # TODO: Get user_id from authentication token
        user_id = "guest_user"  # Placeholder - replace with actual user ID from auth

        # Update preferences
        preferences_dict = request.dict(exclude_none=True)
        user_context_service.update_preferences(user_id, preferences_dict)

        return UserPreferencesResponse(
            preferences=preferences_dict,
            message="Preferences updated successfully. These will be used to personalize future content generation."
        )
    except Exception as e:
        print(f"[API] Error updating user preferences: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/context", response_model=UserContextResponse)
async def get_user_context():
    """
    Get comprehensive user context including preferences, content history, and behavioral patterns.
    """
    try:
        user_context_service = Services.user_context_service

        # TODO: Get user_id from authentication token
        user_id = "guest_user"  # Placeholder - replace with actual user ID from auth

        context_dict = user_context_service.get_user_context(user_id)

        # Convert dict to JSON string for the response
        context_str = json.dumps(context_dict, indent=2)

        return UserContextResponse(context=context_str)
    except Exception as e:
        print(f"[API] Error getting user context: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/preferred-settings")
async def get_preferred_settings():
    """
    Get user's preferred settings for auto-filling forms (video model, duration, platform, etc.)
    """
    try:
        user_context_service = Services.user_context_service

        # TODO: Get user_id from authentication token
        user_id = "guest_user"  # Placeholder - replace with actual user ID from auth

        settings = user_context_service.get_preferred_settings(user_id)

        return settings
    except Exception as e:
        print(f"[API] Error getting preferred settings: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
