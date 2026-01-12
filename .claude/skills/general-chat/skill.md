# General Chat Skill

## Purpose
Provide open-ended conversational AI assistance for platform guidance, feature explanations, and general help.

## Triggers
- User asks general questions
- User needs help understanding features
- User wants guidance on platform usage
- User has questions not matching other skills

## Capabilities

### 1. Platform Guidance
- Explain video generation features
- Guide through Instagram/LinkedIn tools
- Describe marketing workflows
- Help with brand context setup

### 2. Feature Explanations
- Sora vs Veo 3 differences
- Multi-step workflow guidance
- Integration setup help
- Best practices advice

### 3. Troubleshooting Help
- Common error resolution
- Configuration guidance
- OAuth flow assistance
- API connection debugging

### 4. General AI Chat
- Multi-turn conversations
- Context-aware responses
- Rich message formatting
- Real-time streaming

## Backend Endpoints

```
POST /api/chat/general               # General conversational AI
```

## Key Files

### Frontend Pages
- `frontend/src/pages/GeneralChat.jsx` - Chat interface

### Backend Services
- `backend/services/openai_service.py` - GPT-4 chat
- `backend/services/memory_service.py` - Context retrieval

### Backend (main.py sections)
- Lines 1571-1690: General chat endpoint

## Workflow

### Chat Flow
1. User sends message
2. Retrieve user context (if available)
3. Build system prompt with platform knowledge
4. Send to GPT-4 with context
5. Stream response back to user
6. Display with markdown formatting
7. Auto-scroll to latest message

## System Prompt Context

The chat system is aware of:
- Platform features and capabilities
- Video generation workflows
- Marketing content creation
- Social media integrations
- Brand context management
- SEO/AEO tracking features

## UI Features
- Multi-turn conversation history
- Markdown rendering
- Code block formatting
- Loading indicators
- Auto-scroll behavior
- Message timestamps

## Integration Points
- Can reference other skills
- Links to relevant features
- Guides users to appropriate tools
- Provides contextual help

## Dependencies
- OpenAI API (GPT-4)
- Memory Service (optional context)
- User Context Service (preferences)
