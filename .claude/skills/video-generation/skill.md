# Video Generation Skill

## Purpose
Generate videos from social media profiles, documents, or text prompts using Sora (OpenAI) and Veo 3 (Google).

## Triggers
- User mentions "video", "Sora", "Veo", "generate video"
- User uploads document for video conversion
- User provides Instagram/YouTube URL for analysis
- User wants to create informational or marketing videos

## Capabilities

### 1. Instagram Profile Analysis + Sora Video
- Scrape Instagram profiles for top-performing content
- Transcribe audio using Whisper
- Analyze thumbnails with Vision API
- Generate viral-style scripts with structured outputs
- Create videos via Sora API

### 2. Multi-User Style Fusion
- Analyze 2-5 Instagram creators
- Blend styles and approaches
- Generate unified script combining best elements

### 3. Document-to-Video Conversion
- Upload PDF/DOCX/TXT documents
- Extract key content and themes
- Generate video options (4 choices)
- Script approval workflow
- Generate via Sora or Veo 3

### 4. Veo 3 Direct Generation
- Text-to-video generation
- Duration control (up to 60 seconds)
- Video extensions (up to 20x)
- Context-aware generation with brand preferences

### 5. Smart Composition
- Convert images + prompts into video narratives
- AI determines timing, transitions, narrative flow
- Enhanced prompts for better video output

## Backend Endpoints

```
POST /api/analyze                    # Single Instagram analysis + Sora
POST /api/analyze/multi              # Multi-user fusion
POST /api/video/informational        # Informational video generation
POST /api/video/options              # Document video options
POST /api/video/smart-composition    # Image composition script
POST /api/sora/generate              # Submit Sora job
GET  /api/sora/status/{job_id}       # Poll Sora status
GET  /api/sora/download/{job_id}     # Download completed video
POST /api/veo3/generate              # Submit Veo 3 job
POST /api/veo3/generate-with-context # Veo 3 with brand context
GET  /api/veo3/status/{job_id}       # Poll Veo 3 status
GET  /api/veo3/download/{job_id}     # Download Veo 3 video
POST /api/veo3/extend                # Extend video duration
```

## Key Files

### Frontend Pages
- `frontend/src/pages/InstagramTools.jsx` - Instagram analysis UI (3 modes)
- `frontend/src/pages/VeoVideo.jsx` - Veo 3 direct generation
- `frontend/src/pages/DocumentVideo.jsx` - Document-to-video workflow

### Frontend Components
- `frontend/src/components/SoraVideoPlayer.jsx` - Video playback with job polling
- `frontend/src/components/VideoGenerationLoader.jsx` - Loading animations
- `frontend/src/components/ScriptApprovalModal.jsx` - Script review interface
- `frontend/src/components/VideoOptionsSelector.jsx` - Video option selection

### Backend Services
- `backend/services/openai_service.py` - GPT-4, Whisper, Vision, Sora
- `backend/services/veo3_service.py` - Google Veo 3 integration
- `backend/services/video_composition_service.py` - Smart composition logic
- `backend/services/instagram_graph_api.py` - Instagram scraping

### Backend Utilities
- `backend/utils/veo_helper.py` - Veo 3 polling and completion

## Workflow

### Sora Workflow
1. Receive input (Instagram URL or document)
2. Scrape/extract content
3. Transcribe audio (Whisper)
4. Analyze visuals (Vision API)
5. Generate structured script (GPT-4)
6. User approves/edits script
7. Submit to Sora API
8. Poll for completion (2-5 minutes)
9. Return video URL

### Veo 3 Workflow
1. Receive prompt + optional images
2. Enhance prompt with brand context
3. Submit to Vertex AI
4. Poll for completion
5. Optional: Extend video duration
6. Return video URL

## Dependencies
- OpenAI API (GPT-4, Whisper, Vision, Sora)
- Google Vertex AI (Veo 3)
- Memory Service (brand context)
- S3 Service (video storage)
