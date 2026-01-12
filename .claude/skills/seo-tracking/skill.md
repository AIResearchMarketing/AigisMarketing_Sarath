# SEO/AEO Tracking Skill

## Purpose
Monitor search engine visibility, track keyword rankings, and analyze AI Overview (AEO) presence for brand and competitors.

## Triggers
- User mentions "SEO", "AEO", "search ranking"
- User wants to track keyword performance
- User asks about AI Overview mentions
- User wants competitive search analysis

## Capabilities

### 1. SEO Analysis
- Keyword ranking tracking
- SERP position monitoring
- Competitor comparison
- Optimization recommendations

### 2. AEO (AI-Enabled Optimization) Tracking
- AI Overview mention detection
- Prompt-based analysis (100+ prompts)
- Brand mention tracking
- Competitor mention comparison

### 3. Performance Analytics
- Historical tracking
- Trend analysis
- Mention rate calculations
- Competitive benchmarking

### 4. Prompt Generation
- Auto-generate 100+ tracking prompts
- Industry-specific queries
- Brand-focused questions
- Competitor comparison queries

## Backend Endpoints

```
POST /api/seo-aeo/analyze            # Full SEO/AEO analysis
POST /api/seo-aeo/full-analysis      # Comprehensive analysis
GET  /api/user/context               # Load user context
```

## Key Files

### Frontend Pages
- `frontend/src/pages/SEOAEOTracker.jsx` - Main tracking interface

### Backend Services
- `backend/services/seo_aeo_service.py` - SEO/AEO analysis
- `backend/services/web_research_service.py` - Search research
- `backend/services/openai_service.py` - Analysis generation

### Backend (main.py sections)
- Lines 6785-6918+: SEO/AEO endpoints

## Workflow

### SEO/AEO Analysis
1. User provides brand name and URL
2. Load competitors from brand context
3. Add tracking topics
4. Generate 100+ analysis prompts
5. Run prompts against AI systems
6. Detect brand/competitor mentions
7. Calculate mention rates
8. Generate recommendations
9. Display analytics dashboard

### Results Analysis
1. Filter by mentioned vs not mentioned
2. Compare brand vs competitors
3. Identify content gaps
4. Generate optimization suggestions

## Data Model

### Analysis Input
```javascript
{
  brandName: 'Company X',
  brandUrl: 'https://companyx.com',
  competitors: ['Competitor A', 'Competitor B'],
  topics: ['AI tools', 'automation', 'productivity']
}
```

### Analysis Output
```javascript
{
  totalPrompts: 100,
  brandMentions: 45,
  mentionRate: 0.45,
  competitorMentions: {
    'Competitor A': 52,
    'Competitor B': 38
  },
  promptResults: [
    {
      prompt: 'What is the best AI tool for X?',
      mentioned: true,
      position: 2,
      snippet: '...'
    }
  ],
  recommendations: [...]
}
```

## Integration with Brand Context
- Auto-loads competitors from localStorage
- Uses brand context for topic suggestions
- Stores results in memory for trending
- Informs content generation strategy

## Dependencies
- OpenAI API (analysis)
- Web Research Service
- Memory Service (brand context)
- User Context Service (preferences)
