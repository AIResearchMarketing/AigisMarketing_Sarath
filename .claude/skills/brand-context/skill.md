# Brand Context Skill

## Purpose
Manage brand information, documents, competitors, and integrations to provide persistent context for AI-powered content generation.

## Triggers
- User uploads documents (PDF, DOCX, TXT)
- User adds/removes competitors
- User connects integrations (Notion, Drive, JIRA)
- User asks about brand context or preferences
- User wants to update brand settings

## Capabilities

### 1. Document Management
- Upload brand documents (guidelines, messaging, etc.)
- Extract text from PDFs and DOCX
- Store in local storage and Mem0 memory
- Generate document summaries
- Remove outdated documents

### 2. Competitor Management
- Manual competitor addition
- AI-powered competitor discovery
- Competitor relationship tracking
- Competitive analysis summaries

### 3. Integration Connections
- **Notion**: Import pages and databases
- **Google Drive**: Import documents
- **JIRA**: Import issues and projects
- OAuth authentication flows
- Content synchronization

### 4. Context Summaries
Four summary types:
- **Overall**: Complete brand context
- **Brand**: Brand identity and voice
- **Competitor**: Competitive landscape
- **Market**: Market insights and trends

### 5. User Preferences
- Brand tone and voice settings
- Target audience configuration
- Content style preferences
- Platform preferences
- LLM provider selection

## Backend Endpoints

```
# Documents
POST /api/documents/upload           # Local document storage
POST /api/memory/upload              # Mem0 memory storage
GET  /api/documents                  # List documents
GET  /api/documents/{id}             # Get document
GET  /api/documents/{id}/text        # Get extracted text
DELETE /api/documents/{id}           # Remove document

# Memory
POST /api/memory/add-memory          # Add to memory
POST /api/memory/query               # Query memories
POST /api/memory/summaries           # Generate summaries
GET  /api/memory/status              # Check memory service

# Competitors
POST /api/competitors/find           # AI competitor discovery

# Integrations
GET  /api/integrations               # List integrations
GET  /api/integrations/{platform}/authorize  # Start OAuth
GET  /api/integrations/{platform}/callback   # OAuth callback
GET  /api/integrations/notion/pages         # List Notion pages
GET  /api/integrations/google-drive/files   # List Drive files
GET  /api/integrations/jira/issues          # List JIRA issues
POST /api/integrations/import               # Import content
DELETE /api/integrations/{id}               # Disconnect

# User Preferences
POST /api/user/preferences           # Save preferences
GET  /api/user/context               # Get user context
GET  /api/user/preferred-settings    # Get default settings
```

## Key Files

### Frontend Pages
- `frontend/src/pages/BrandContext.jsx` - Central brand hub
- `frontend/src/pages/Settings.jsx` - User settings

### Frontend Hooks
- `frontend/src/hooks/useBrandPreferences.js` - Preferences management
- `frontend/src/hooks/useMemory.js` - Memory operations
- `frontend/src/utils/contextStorage.js` - Browser storage

### Frontend Components
- `frontend/src/components/BrandPreferencesPanel.jsx` - Preferences UI
- `frontend/src/components/DocumentUpload.jsx` - File uploads
- `frontend/src/components/SocialMediaConnections.jsx` - Integrations

### Backend Services
- `backend/services/memory_service.py` - Unified memory facade
- `backend/services/mem0_service.py` - Mem0 vector storage
- `backend/services/user_context_service.py` - User tracking
- `backend/services/document_service.py` - Document processing
- `backend/services/notion_service.py` - Notion integration
- `backend/services/google_drive_service.py` - Drive integration
- `backend/services/jira_service.py` - JIRA integration

## Data Model

### Brand Preferences Structure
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
  contentStyle: 'educational',
  preferredPlatforms: [],
  competitors: [],
  uploadedDocuments: [],
  integrationsEnabled: {
    notion: false,
    googleDrive: false,
    jira: false
  },
  llmProvider: 'openai',
  temperature: 0.7
}
```

## Storage Architecture

### Multi-Layer Storage
1. **Browser Storage** (contextStorage.js)
   - localStorage for authenticated users
   - sessionStorage for guests
   - Fast, local access

2. **Mem0 Vector Storage** (mem0_service.py)
   - S3-backed persistence
   - Semantic search capability
   - Survives deployments

3. **Backend API** (optional sync)
   - Database persistence
   - Cross-device access

## Workflow

### Document Upload
1. User selects file
2. Upload to local storage
3. Extract text content
4. Add to Mem0 memory with metadata
5. Update document list
6. Generate summary

### Integration Connection
1. User clicks "Connect"
2. Redirect to OAuth provider
3. User authorizes access
4. Callback with tokens
5. Store connection in database
6. List available content
7. User selects items to import

## Dependencies
- Mem0 SDK (vector storage)
- S3 Service (file storage)
- Notion API
- Google Drive API
- JIRA API
- OpenAI (summaries)
