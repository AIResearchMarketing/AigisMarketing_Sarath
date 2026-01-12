# Content Generation Skill

## Purpose
Create AI-powered marketing content, articles, and social media posts with brand context awareness.

## Triggers
- User wants to create marketing posts
- User needs thought leadership articles
- User mentions "content", "article", "post", "marketing"
- User wants to generate images with captions

## Capabilities

### 1. Quick Marketing Posts
- Simple topic input
- AI-generated image (Google Imagen)
- Marketing caption with hashtags
- Platform-optimized formatting
- Optional direct posting to Instagram

### 2. AIGIS Multi-Step Article Workflow
Full thought leadership content creation:

**Step 1: Suggestions**
- AI brainstorms topic ideas based on brand context
- Returns 5-10 relevant topics

**Step 2: Topic Selection**
- User selects from brainstormed options
- Or provides custom topic

**Step 3: Outline Generation**
- AI creates structured outline
- Key points editable by user

**Step 4: Draft Writing**
- Full article draft generation
- Editable in real-time

**Step 5: Final Review**
- Add image prompt
- Generate excerpt
- Add tags/categories

**Step 6: Image Generation**
- AI generates featured image
- Based on article content

**Step 7: Publishing**
- Post to LinkedIn
- Publish to blog
- Share across platforms

## Backend Endpoints

```
POST /api/marketing-post/create          # Quick marketing post
GET  /api/marketing-post/suggestions     # Topic suggestions
POST /api/aigis-marketing/suggestions    # Brainstorm suggestions
POST /api/aigis-marketing/brainstorm     # Topic brainstorming
POST /api/aigis-marketing/outline        # Outline generation
POST /api/aigis-marketing/draft          # Draft writing
POST /api/aigis-marketing/post           # Publish content
POST /api/image/generate                 # Generate images
POST /api/marketing-post/update-performance  # Track performance
```

## Key Files

### Frontend Pages
- `frontend/src/pages/MarketingPost.jsx` - Quick post generation
- `frontend/src/pages/AigisMarketing.jsx` - Multi-step article workflow

### Backend Services
- `backend/services/openai_service.py` - GPT-4 content generation
- `backend/services/image_generation_service.py` - Google Imagen
- `backend/services/web_research_service.py` - Topic research
- `backend/services/memory_service.py` - Brand context

### Backend (main.py sections)
- Lines 3568-4740: Marketing endpoints

## Workflow

### Quick Marketing Post
1. User provides topic
2. Fetch brand context from memory
3. Generate marketing caption (GPT-4)
4. Generate image (Imagen)
5. Return post with download option
6. Optional: Post to Instagram

### AIGIS Article Workflow
1. Load brand context and preferences
2. Brainstorm topics (web research + AI)
3. User selects topic
4. Generate outline with key points
5. User edits outline
6. Generate full draft
7. User refines draft
8. Generate image prompt and excerpt
9. Create featured image
10. Publish to selected platforms

## Brand Context Integration
- Uses `MemoryService.get_context_summary()`
- Incorporates brand tone, voice, audience
- Applies content style preferences
- Includes competitor awareness
- Leverages past performance data

## Dependencies
- OpenAI API (GPT-4)
- Google Imagen (image generation)
- Memory Service (brand context)
- Web Research Service (topic research)
- LinkedIn API (publishing)
