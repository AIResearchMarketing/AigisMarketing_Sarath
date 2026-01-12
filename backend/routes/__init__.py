"""
Route module aggregation for FastAPI application.

All route modules are imported and their routers are collected here
for easy inclusion in the main FastAPI app.

Route Modules (extracted from monolithic main.py):
- health: Health check endpoints (/, /api/health)
- auth: Authentication (signup, login, me)
- user: User preferences and context
- memory: Memory/context management (Mem0, S3)
- connections: Social media OAuth connections
- documents: Document upload and management
- integrations: Notion, Google Drive, JIRA integrations
- seo_aeo: SEO/AEO analysis endpoints
- chat: LinkedIn chat, general chat, fine-tuning
- video_sora: Sora video generation
- video_veo3: Veo 3 video generation and extensions
- video_composition: Smart composition, document-to-video
- marketing: AIGIS marketing, posting, suggestions
"""

from fastapi import APIRouter

# Import individual route modules
from .health import router as health_router
from .auth import router as auth_router
from .user import router as user_router
from .memory import router as memory_router
from .connections import router as connections_router
from .documents import router as documents_router
from .integrations import router as integrations_router
from .seo_aeo import router as seo_aeo_router
from .chat import router as chat_router
from .video_sora import router as video_sora_router
from .video_veo3 import router as video_veo3_router
from .video_composition import router as video_composition_router
from .marketing import router as marketing_router

# Collect all routers for inclusion in main app
all_routers = [
    health_router,
    auth_router,
    user_router,
    memory_router,
    connections_router,
    documents_router,
    integrations_router,
    seo_aeo_router,
    chat_router,
    video_sora_router,
    video_veo3_router,
    video_composition_router,
    marketing_router,
]


def include_all_routers(app):
    """
    Include all routers in the FastAPI application.

    Usage in main.py:
        from routes import include_all_routers
        include_all_routers(app)

    This replaces 74+ endpoint definitions in main.py with modular route files.
    After calling this function, you can remove the corresponding endpoints from main.py.
    """
    for router in all_routers:
        app.include_router(router)
    print(f"[Routes] Included {len(all_routers)} route modules")
