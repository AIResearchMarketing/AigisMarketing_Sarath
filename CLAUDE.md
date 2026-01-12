# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Sora Social Media** (VideoHook) is a full-stack AI-powered social media content generation platform that:
- Analyzes top-performing videos from social platforms (Instagram, X/Twitter)
- Uses multiple AI models (OpenAI GPT-4, Whisper, Claude, Google Gemini) to generate video scripts and marketing content
- Generates videos using Sora and Veo 3
- Manages persistent memory/context using Mem0 with S3 vector storage
- Posts content to Instagram, LinkedIn, X/Twitter, and TikTok via OAuth
- Provides marketing tools powered by web research and LLM analysis

## Development Commands

### Starting the Application

**Start everything (recommended):**
```bash
npm start
# Or use the PowerShell script:
powershell -ExecutionPolicy Bypass -File ./start.ps1
```

**Start backend only:**
```bash
cd backend
python -m venv venv  # First time only
source venv/bin/activate  # On Mac/Linux
# OR
.\venv\Scripts\Activate.ps1  # On Windows
pip install -r requirements.txt  # First time only
python main.py
```
Backend runs on `http://localhost:8000`

**Start frontend only:**
```bash
cd frontend
npm install  # First time only
npm run dev
```
Frontend runs on `http://localhost:3000`

### Testing & Utilities

**Check environment configuration:**
```bash
cd backend
python check_env.py
```

**Test specific AI services:**
```bash
python test_sora.py                  # Test Sora video generation
python test_veo3.py                  # Test Veo 3 video generation
python test_bedrock_claude.py        # Test AWS Bedrock Claude
python test_sonnet_4_5_final.py      # Test Claude Sonnet 4.5
```

**Verify AWS/GCP credentials:**
```bash
python check_aws_identity.py         # Verify AWS credentials
python verify_bedrock_permissions.py # Check Bedrock access
python create_gcs_bucket.py          # Set up Google Cloud Storage
```

**Database management:**
```bash
# Database file location: backend/videohook.db (SQLite)
# To reset: rm backend/videohook.db
# Database auto-creates on first run via SQLAlchemy
```

## Architecture Overview

### Tech Stack

**Backend:**
- FastAPI (Python async web framework)
- SQLAlchemy ORM with SQLite (dev) / PostgreSQL (prod)
- Pydantic for schema validation
- JWT authentication (optional - endpoints work without auth)
- Multiple AI services: OpenAI, Anthropic, AWS Bedrock, Google Gemini

**Frontend:**
- React 18 with Vite
- React Router for SPA navigation
- Tailwind CSS + Framer Motion
- Axios with custom interceptors

### Key Architectural Patterns

**Service Layer Architecture:**
All business logic lives in `/backend/services/`. Each service has a single responsibility:
- `openai_service.py` - GPT-4, Whisper, Vision API, Structured Outputs
- `veo3_service.py` - Google Veo 3 video generation
- `mem0_service.py` - Memory/context management with vector search
- `s3_service.py` - AWS S3 file storage
- `oauth_service.py` - Social media OAuth flows (4 platforms)
- `posting_service.py` - Publish to social platforms
- `web_research_service.py` - Web search and content research
- `bedrock_service.py` - AWS Bedrock Claude access

**Request Flow:**
```
Frontend (Axios) → FastAPI Routes → Service Layer → External APIs
                                  ↓
                               Database (SQLAlchemy)
                                  ↓
                            S3/Mem0 Storage
```

**Authentication (Optional):**
- JWT tokens stored in localStorage/sessionStorage
- Tokens auto-injected via Axios interceptors
- `get_current_user()` dependency returns `None` if no token
- Most endpoints work without authentication

**Memory/Context System:**
- Mem0 with S3 vector storage (persistent across deployments)
- ChromaDB fallback (local, not persistent)
- Context automatically injected into LLM prompts
- Stores: user preferences, post history, performance metrics

**Local Context Storage (Frontend):**
- `contextStorage` utility for user-specific browser storage
- localStorage for authenticated users (persistent)
- sessionStorage for guests (session-only)
- `useBrandPreferences` hook for brand context management
- Auto-sync to backend API (optional, non-blocking)

### Multi-LLM Support

The codebase supports multiple LLM providers that can be switched per request:

**OpenAI** (default):
- GPT-4o with Structured Outputs
- Whisper for transcription
- Vision API for image analysis
- Optional fine-tuned models

**Anthropic Claude:**
- Direct API: `openai_service.generate_text_with_claude()`
- AWS Bedrock: `bedrock_service` (same models via AWS)
- Model: claude-3-5-sonnet-20241022

**Google Gemini:**
- Used for Veo 3.1 extensions
- Accessed via `veo3_service`

**Provider Selection:**
```python
# In API requests, specify:
{
  "llm_provider": "openai",  # or "claude"
  "model": "gpt-4o"          # optional override
}
```

### Video Generation Workflow

**Sora (OpenAI):**
1. Scrape source videos (Instagram/YouTube)
2. Transcribe with Whisper
3. Analyze thumbnails with Vision API
4. Generate scripts (text or structured JSON)
5. Submit to Sora API → poll for completion
6. Download to `/static/videos/`

**Veo 3 (Google):**
1. Generate prompt (can integrate images via video_composition_service)
2. Submit to Vertex AI → job_id
3. Poll status endpoint
4. Supports video extensions (up to 20x)
5. Download when complete

**Smart Composition (Images → Video):**
1. Upload images + provide prompt
2. `video_composition_service` creates "composition script"
3. GPT-4o determines timing, transitions, narrative
4. Enhanced prompt → Veo 3 generation

### Social Media Integrations

**OAuth Flow:**
```
GET /api/oauth/{platform}/authorize
  ↓ User redirects to OAuth provider
  ↓ User approves
GET /api/oauth/{platform}/callback
  ↓ Exchange code for access token
  ↓ Store in SocialMediaConnection table
  ↓ Redirect to frontend
```

**Supported Platforms:**
- Instagram (Facebook Graph API)
- LinkedIn (official API)
- X/Twitter (API v2)
- TikTok (official API)

**Posting:**
```
POST /api/post/video
{
  "connection_id": 5,
  "caption": "...",
  "video_url": "s3://..."
}
→ Routes to platform-specific posting service
→ Updates PostHistory with status
→ Sends email notification (if enabled)
```

## Important File Locations

### Backend Core
- `backend/main.py` - FastAPI app with 100+ endpoints (320KB file!)
- `backend/database.py` - SQLAlchemy models and DB setup
- `backend/auth_utils.py` - JWT authentication helpers
- `backend/.env.example` - Required environment variables

### Frontend Core
- `frontend/src/App.jsx` - Main router and layout
- `frontend/src/pages/` - Page components (Dashboard, AigisMarketing, etc.)
- `frontend/src/components/` - Reusable UI components
- `frontend/src/utils/api.js` - Axios client with auth interceptors
- `frontend/src/utils/contextStorage.js` - User-specific localStorage/sessionStorage manager

### Frontend Hooks
- `frontend/src/hooks/useBrandPreferences.js` - Brand context preferences management
- `frontend/src/hooks/useHyperspell.js` - Memory/context retrieval via Mem0
- `frontend/src/hooks/BRAND_PREFERENCES_USAGE.md` - Comprehensive hook documentation

### Example Components
- `frontend/src/components/BrandPreferencesPanel.jsx` - Full working example of brand preferences UI

### Key Services (Backend)
- `backend/services/openai_service.py` - GPT-4, Whisper, Vision
- `backend/services/veo3_service.py` - Google video generation
- `backend/services/mem0_service.py` - Memory management
- `backend/services/video_composition_service.py` - Image-to-video intelligence
- `backend/services/oauth_service.py` - Social media authentication
- `backend/services/posting_service.py` - Social media publishing

### Utilities
- `backend/utils/post_memory_helper.py` - Context retrieval for posts
- `backend/utils/veo_helper.py` - Veo 3 polling and completion
- `backend/utils/user_id_helper.py` - User ID normalization

### Documentation
- `SETUP_GUIDE.md` - Detailed setup instructions
- `BACKEND_URL_GUIDE.md` - Configuring backend URLs
- `DEPLOYMENT.md` - Deployment to Vercel/Render
- `SORA_USAGE.md` - Sora API usage guide
- `VEO3_SETUP.md` - Veo 3 configuration
- `INSTAGRAM_GRAPH_API_SETUP.md` - Instagram OAuth setup

## Environment Configuration

### Critical Environment Variables

**Backend (`backend/.env`):**
```bash
# Core
DATABASE_URL=sqlite:///./videohook.db
JWT_SECRET_KEY=your-secret-key

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_ORG_ID=org-...  # Optional

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# AWS (for S3 and Bedrock)
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_S3_BUCKET=your-bucket-name
AWS_REGION=us-east-1

# Google Cloud (for Veo 3)
GOOGLE_CLOUD_PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
# OR
VEO3_API_KEY=...
VEO3_USE_GCLOUD_AUTH=true

# Social Media OAuth
INSTAGRAM_CLIENT_ID=...
INSTAGRAM_CLIENT_SECRET=...
LINKEDIN_CLIENT_ID=...
LINKEDIN_CLIENT_SECRET=...
X_CLIENT_ID=...
X_CLIENT_SECRET=...
TIKTOK_CLIENT_ID=...
TIKTOK_CLIENT_SECRET=...

# URLs
BASE_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000

# Email (optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

**Frontend (`frontend/.env`):**
```bash
VITE_API_URL=http://localhost:8000
```

### Service Authentication Patterns

**AWS Bedrock:**
- Prefers: `BEDROCK_AWS_ACCESS_KEY_ID` / `BEDROCK_AWS_SECRET_ACCESS_KEY`
- Falls back to: `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`
- Region: Configurable via `BEDROCK_AWS_REGION` or `AWS_REGION`

**Google Veo 3:**
Three auth methods (in order of precedence):
1. Direct API key: `VEO3_API_KEY=...`
2. gcloud CLI: `VEO3_USE_GCLOUD_AUTH=true`
3. Service account: `GOOGLE_APPLICATION_CREDENTIALS` or `GOOGLE_SERVICE_ACCOUNT_JSON`

**Mem0 Vector Storage:**
- S3-backed (persistent): Requires AWS credentials + `AWS_S3_BUCKET`
- ChromaDB (local, non-persistent): Automatic fallback
- Check status: `mem0_service.is_available()`

## Common Development Patterns

### Adding a New AI Service

1. Create service class in `backend/services/your_service.py`:
```python
class YourService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = YourClient(api_key=api_key)

    async def your_method(self, params):
        # Implementation
        pass
```

2. Initialize in `backend/main.py`:
```python
your_service = YourService(api_key=os.getenv("YOUR_API_KEY"))
```

3. Add endpoint:
```python
@app.post("/api/your-endpoint")
async def your_endpoint(
    request: YourRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    result = await your_service.your_method(request.params)
    return YourResponse(result=result)
```

### Using Structured Outputs (OpenAI)

Define Pydantic schema:
```python
class MyStructuredOutput(BaseModel):
    field1: str
    field2: int
    nested: NestedModel

# In service:
response = await openai_service.client.beta.chat.completions.parse(
    model="gpt-4o-2024-08-06",
    messages=[...],
    response_format=MyStructuredOutput
)
structured_data = response.choices[0].message.parsed
```

### Accessing Memory/Context

```python
from utils.post_memory_helper import get_post_performance_context

# Get user's post history context
context = await get_post_performance_context(
    user_id=user.id,
    query="previous Instagram posts",
    mem0_service=mem0_service
)

# Context is automatically injected into LLM prompts
```

### Using Brand Preferences (Frontend)

The `useBrandPreferences` hook manages user-specific brand context preferences:

```jsx
import { useBrandPreferences } from '../hooks/useBrandPreferences'

function MyComponent() {
  const {
    preferences,       // Current preference values
    loading,           // True while loading
    saving,            // True while saving
    hasChanges,        // True if unsaved changes exist
    updatePreference,  // Update single field
    savePreferences,   // Save to storage
    addCompetitor,     // Add to competitors list
    togglePlatform,    // Toggle preferred platform
    exportPreferences, // Download as JSON
    importPreferences  // Import from JSON
  } = useBrandPreferences()

  return (
    <input
      value={preferences.brandName}
      onChange={(e) => updatePreference('brandName', e.target.value)}
    />
  )
}
```

**Preference Structure:**
```javascript
{
  brandName: '',
  brandDescription: '',
  brandTone: 'professional',      // professional, casual, friendly, authoritative, playful
  brandVoice: 'informative',      // informative, persuasive, inspiring, educational, entertaining
  targetAudience: {
    demographics: '',
    interests: '',
    painPoints: '',
    goals: ''
  },
  contentStyle: 'educational',    // educational, promotional, storytelling, data-driven, conversational
  preferredPlatforms: [],         // instagram, linkedin, twitter, tiktok
  competitors: [],
  uploadedDocuments: [],
  llmProvider: 'openai',          // openai, claude
  temperature: 0.7
}
```

**Storage Behavior:**
- Authenticated users: localStorage (persistent)
- Guest users: sessionStorage (cleared on browser close)
- Storage key: `user_context_{userId}_brand_preferences`
- Optional backend sync to `/api/user/preferences`

### Handling OAuth Callbacks

All OAuth callbacks follow this pattern:
1. User clicks "Connect {Platform}" in frontend
2. Frontend calls `GET /api/oauth/{platform}/authorize`
3. Backend generates OAuth URL with state parameter
4. User redirects to provider, approves
5. Provider redirects to `GET /api/oauth/{platform}/callback?code=...&state=...`
6. Backend exchanges code for access token
7. Stores token in `SocialMediaConnection` table
8. Redirects to frontend with success message

### Video Generation Endpoints

**Quick Sora generation:**
```
POST /api/sora/generate
{
  "prompt": "A cat playing piano",
  "duration": 10,
  "model": "sora-2"  // or "sora-2-pro"
}
→ Returns job_id
→ Poll: GET /api/sora/status/{job_id}
→ Download: GET /api/sora/download/{job_id}
```

**Veo 3 with image composition:**
```
POST /api/video/smart-composition
{
  "image_urls": ["s3://...", "s3://..."],
  "prompt": "Create educational video about AI",
  "style": "cinematic"
}
→ Returns composition_script
→ Use in: POST /api/veo3/generate
```

## Database Schema

### Core Tables

**users:**
- id, username (unique), email (unique), password_hash
- email_notifications_enabled
- created_at

**social_media_connections:**
- user_id, platform (enum: instagram/linkedin/x/tiktok)
- access_token, refresh_token, token_expires_at
- account_username, is_active

**post_history:**
- user_id, connection_id
- platform, post_id, video_url, caption
- status (draft/posted/failed), posted_at

**integration_connections:**
- user_id, integration_type (notion/google_drive/jira)
- access_token, refresh_token
- metadata (JSON)

### Database Migrations

No formal migration system. Schema changes:
1. Update SQLAlchemy models in `backend/database.py`
2. Delete `backend/videohook.db` (dev only)
3. Restart backend → auto-creates tables

For production: Use Alembic or manual SQL migrations.

## Frontend Routing

**Main Routes:**
- `/` - Landing page (public)
- `/login` - Authentication
- `/dashboard` - Main dashboard (requires auth)
- `/aigis-marketing` - Marketing content generator
- `/general-chat` - General AI chat interface
- `/veo-video` - Veo 3 video generation
- `/document-video` - Document-to-video
- `/settings` - User settings & social connections
- `/seo-aeo-tracker` - SEO/AEO tracking
- `/instagram-tools` - Instagram-specific tools
- `/linkedin-tools` - LinkedIn-specific tools
- `/x-tools` - X/Twitter-specific tools

**Protected Routes:**
Most routes use `<ProtectedRoute>` wrapper that checks for JWT token. If missing, redirects to `/login`.

## Common Gotchas & Tips

### API Request Timeouts
- Default Axios timeout: 90 seconds (for Render cold starts)
- Video generation can take 2-5 minutes → use polling pattern
- Frontend shows loading states during long operations

### Memory/Context Availability
- S3-backed Mem0 requires AWS credentials
- ChromaDB fallback loses data on deployment
- Always check `mem0_service.is_available()` before using

### OAuth Token Expiration
- Instagram long-lived tokens: 60 days
- LinkedIn tokens: Vary by app approval status
- TikTok tokens: 24 hours (requires refresh)
- Backend doesn't auto-refresh → implement token refresh logic

### Video URL Accessibility
- Generated videos must be publicly accessible for posting
- S3 URLs use presigned URLs (time-limited)
- Consider using public buckets or CDN for posted content

### Structured Outputs Compatibility
- Only works with `gpt-4o-2024-08-06` and later
- Earlier models: Parse JSON manually from text response
- Always validate Pydantic schema before using

### Large Files
- `backend/main.py` is 320KB with 6000+ lines
- Use search/grep to find specific endpoints
- Service layer is more modular for faster navigation

### Environment Variable Precedence
- Service-specific vars take priority (e.g., `BEDROCK_AWS_ACCESS_KEY_ID`)
- Falls back to generic vars (e.g., `AWS_ACCESS_KEY_ID`)
- Check service initialization logs for which credentials are used

## API Endpoint Reference

### Authentication
- `POST /api/auth/signup` - Create account
- `POST /api/auth/login` - Login with JWT
- `GET /api/auth/me` - Get current user

### Video Analysis & Generation
- `POST /api/analyze` - Analyze Instagram/YouTube videos
- `POST /api/sora/generate` - Generate Sora video
- `GET /api/sora/status/{job_id}` - Check Sora job status
- `POST /api/veo3/generate` - Generate Veo 3 video
- `POST /api/veo3/extend` - Extend video duration
- `POST /api/video/smart-composition` - Create composition script

### Marketing & Content
- `POST /api/aigis-marketing/generate` - Generate marketing post
- `POST /api/aigis-marketing/suggestions` - Get post suggestions
- `POST /api/marketing/post` - Create marketing post with images
- `POST /api/web-research` - Perform web research
- `POST /api/seo-aeo/track` - Track SEO/AEO performance

### Social Media
- `GET /api/oauth/{platform}/authorize` - Start OAuth flow
- `GET /api/oauth/{platform}/callback` - Handle OAuth callback
- `GET /api/connections` - List user's connections
- `DELETE /api/connections/{id}` - Disconnect account
- `POST /api/post/video` - Post video to platform
- `GET /api/posts/history` - Get post history

### Integrations
- `GET /api/integrations` - List integrations (Notion, Drive, JIRA)
- `POST /api/integrations/notion/oauth` - Connect Notion
- `POST /api/integrations/google-drive/oauth` - Connect Drive
- `POST /api/integrations/jira/oauth` - Connect JIRA

### Context & Memory
- `POST /api/context/save` - Save user context
- `GET /api/context/retrieve` - Retrieve context
- `POST /api/hyperspell/memories` - Store memory (legacy endpoint)
- `POST /api/user/preferences` - Save user preferences (brand context, settings)

## Deployment Targets

This codebase supports multiple deployment platforms:

**Vercel (Frontend Only):**
- Uses `vercel.json.backup` configuration
- Requires separate backend deployment (Render/Railway)
- Environment variable: `VITE_API_URL` → backend URL

**Render (Full Stack):**
- `render.yaml` defines backend + frontend services
- Supports PostgreSQL database
- Auto-deploys from Git

**Railway:**
- `railway.toml` configuration
- Supports both services

**Local Development:**
- Vite dev server (3000) + FastAPI (8000)
- Use npm scripts for easy startup

## Testing Strategy

No formal test suite currently. To test:

1. **Manual Testing:**
   - Use frontend UI for end-to-end flows
   - Test OAuth flows with real accounts
   - Verify video generation with sample prompts

2. **Service Testing:**
   - Run individual test scripts: `test_sora.py`, `test_veo3.py`, etc.
   - Check service availability: `python check_env.py`

3. **API Testing:**
   - Use Postman/Insomnia with sample requests
   - FastAPI auto-docs: `http://localhost:8000/docs`
   - Test endpoints without auth first

## Performance Considerations

- **Video Generation:** Sora/Veo3 can take 2-5 minutes → always use async polling
- **Parallel Processing:** Use `asyncio.gather()` for multiple videos
- **Memory Context:** S3 vector search adds 200-500ms to LLM calls
- **Database:** SQLite is fine for dev, use PostgreSQL for production
- **Static Files:** Serve from S3/CDN in production, not from FastAPI

## Security Notes

- JWT tokens stored in localStorage (consider httpOnly cookies for production)
- OAuth tokens in database are NOT encrypted (add encryption for production)
- CORS allows all origins in dev (`allow_origins=["*"]`)
- No rate limiting implemented (add in production)
- S3 buckets should have proper IAM policies
- Service account JSONs should never be committed to Git
