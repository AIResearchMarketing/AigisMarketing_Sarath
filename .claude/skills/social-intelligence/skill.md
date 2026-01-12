# Social Intelligence Skill

## Purpose
Discover trends, analyze social media performance, and generate trend-based content across platforms.

## Triggers
- User asks about "trends", "trending", "what's hot"
- User wants to analyze LinkedIn/Instagram content
- User mentions competitor analysis
- User wants to understand social performance

## Capabilities

### 1. LinkedIn Trend Discovery
- Conversational AI interface for trend queries
- Real-time trend identification
- Example posts with links
- Auto-generated Sora scripts from trends
- Automatic video generation

### 2. Instagram Analysis
- Profile scraping and analysis
- Top-performing content identification
- Engagement pattern analysis
- Content style extraction
- Thumbnail effectiveness scoring

### 3. Competitor Analysis
- AI-powered competitor discovery
- Social presence analysis
- Content strategy comparison
- Performance benchmarking

### 4. Performance Tracking
- Post history tracking
- Engagement metrics
- Platform comparison
- Optimization recommendations

## Backend Endpoints

```
POST /api/linkedin/chat              # Chat for LinkedIn trends
POST /api/linkedin/scrape-and-score  # Scrape and score posts
POST /api/analyze                    # Instagram profile analysis
POST /api/competitors/find           # AI competitor discovery
POST /api/marketing-post/update-performance  # Track performance
GET  /api/posts/history              # Post history
```

## Key Files

### Frontend Pages
- `frontend/src/pages/LinkedInTools.jsx` - LinkedIn trend chat
- `frontend/src/pages/InstagramTools.jsx` - Instagram analysis

### Frontend Components
- `frontend/src/components/LinkedInTrendingChat.jsx` - Chat interface

### Backend Services
- `backend/services/linkedin_api.py` - LinkedIn API integration
- `backend/services/linkedin_scraper.py` - LinkedIn content scraping
- `backend/services/instagram_graph_api.py` - Instagram scraping
- `backend/services/web_research_service.py` - Trend research
- `backend/services/openai_service.py` - Trend analysis

## Workflow

### LinkedIn Trend Discovery
1. User asks about trends (e.g., "What's trending in AI?")
2. AI searches LinkedIn for relevant content
3. Identifies top-performing posts
4. Extracts trend themes
5. Returns trends with example links
6. Generates Sora script based on trend
7. Auto-creates video (optional)

### Instagram Analysis
1. User provides Instagram handle
2. Scrape recent posts (up to 12)
3. Analyze engagement patterns
4. Extract content style characteristics
5. Identify top-performing content types
6. Generate recommendations

### Competitor Discovery
1. User provides brand/industry context
2. AI searches for relevant competitors
3. Analyzes competitor social presence
4. Extracts competitor strategies
5. Returns ranked competitor list
6. Stores in brand context

## Data Flow

```
Social Platform → Scraper → Analysis (GPT-4) → Insights → Memory
                                              ↓
                                        Content Generation
```

## Dependencies
- LinkedIn API / Scraper
- Instagram Graph API
- OpenAI API (analysis)
- Web Research Service
- Memory Service (storage)
