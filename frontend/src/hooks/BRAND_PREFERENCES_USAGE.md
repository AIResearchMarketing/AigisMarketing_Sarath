# useBrandPreferences Hook - Usage Guide

## Overview

The `useBrandPreferences` hook provides a comprehensive solution for managing brand context user preferences in React components. It handles storage, retrieval, and synchronization of user preferences across the application.

## Features

- ✅ **User-specific storage** - Preferences tied to authenticated users or guest sessions
- ✅ **Auto-persistence** - Saves to localStorage (authenticated) or sessionStorage (guests)
- ✅ **Backend sync** - Optionally syncs preferences to API
- ✅ **Type-safe** - Default preference structure with validation
- ✅ **Change tracking** - Knows when preferences have unsaved changes
- ✅ **Import/Export** - Download and upload preferences as JSON
- ✅ **Nested updates** - Easy updates for complex nested structures

## Installation

The hook is already created at:
```
frontend/src/hooks/useBrandPreferences.js
```

## Basic Usage

### 1. Import the Hook

```jsx
import { useBrandPreferences } from '../hooks/useBrandPreferences'
```

### 2. Use in Your Component

```jsx
function MyComponent() {
  const {
    preferences,
    loading,
    saving,
    hasChanges,
    updatePreference,
    savePreferences
  } = useBrandPreferences()

  if (loading) return <div>Loading preferences...</div>

  return (
    <div>
      <input
        value={preferences.brandName}
        onChange={(e) => updatePreference('brandName', e.target.value)}
      />

      {hasChanges && (
        <button onClick={savePreferences}>
          Save Changes
        </button>
      )}
    </div>
  )
}
```

## Available State

| Property | Type | Description |
|----------|------|-------------|
| `preferences` | Object | Current preference values |
| `loading` | Boolean | True while loading from storage |
| `saving` | Boolean | True while saving to storage |
| `error` | String\|null | Error message if operation failed |
| `hasChanges` | Boolean | True if preferences have unsaved changes |

## Available Actions

### Basic Operations

#### `updatePreference(key, value)`
Update a single top-level preference:
```jsx
updatePreference('brandName', 'Acme Inc')
updatePreference('brandTone', 'professional')
```

#### `updateNestedPreference(parentKey, childKey, value)`
Update nested preferences:
```jsx
updateNestedPreference('targetAudience', 'demographics', '25-45, tech professionals')
```

#### `updatePreferences(updates)`
Batch update multiple preferences:
```jsx
updatePreferences({
  brandName: 'Acme Inc',
  brandTone: 'professional',
  contentStyle: 'educational'
})
```

#### `savePreferences()`
Save current preferences to storage:
```jsx
await savePreferences()
```

### Competitors Management

#### `addCompetitor(name)`
Add a competitor to the list:
```jsx
addCompetitor('CompetitorX Inc')
```

#### `removeCompetitor(name)`
Remove a competitor:
```jsx
removeCompetitor('CompetitorX Inc')
```

### Documents Management

#### `addDocument(doc)`
Add an uploaded document:
```jsx
addDocument({
  id: 'doc-123',
  name: 'brand-guidelines.pdf',
  size: 1024000
})
```

#### `removeDocument(docId)`
Remove a document:
```jsx
removeDocument('doc-123')
```

### Platform Management

#### `togglePlatform(platform)`
Toggle a preferred social media platform:
```jsx
togglePlatform('instagram') // Adds if not present, removes if present
```

### Import/Export

#### `exportPreferences()`
Download preferences as JSON file:
```jsx
<button onClick={exportPreferences}>
  Download Preferences
</button>
```

#### `importPreferences(jsonData)`
Import preferences from JSON:
```jsx
const handleFileUpload = (e) => {
  const file = e.target.files[0]
  const reader = new FileReader()

  reader.onload = (event) => {
    const json = event.target.result
    importPreferences(json)
  }

  reader.readAsText(file)
}
```

### Other Actions

#### `resetPreferences()`
Reset to default preferences:
```jsx
<button onClick={resetPreferences}>
  Reset to Defaults
</button>
```

#### `loadPreferences()`
Manually reload preferences from storage:
```jsx
useEffect(() => {
  loadPreferences()
}, [])
```

#### `getPreferencesSummary()`
Get a summary of current preferences:
```jsx
const summary = getPreferencesSummary()
console.log(summary)
// {
//   hasBrandInfo: true,
//   hasTargetAudience: true,
//   competitorCount: 5,
//   documentCount: 3,
//   platformCount: 2,
//   lastUpdated: "2026-01-09T..."
// }
```

## Preference Structure

```javascript
{
  // Brand identity
  brandName: '',
  brandDescription: '',
  brandTone: 'professional', // professional, casual, friendly, authoritative, playful
  brandVoice: 'informative', // informative, persuasive, inspiring, educational, entertaining

  // Target audience
  targetAudience: {
    demographics: '',
    interests: '',
    painPoints: '',
    goals: ''
  },

  // Content preferences
  contentStyle: 'educational', // educational, promotional, storytelling, data-driven, conversational
  preferredPlatforms: [], // ['instagram', 'linkedin', 'twitter', 'tiktok']
  contentLength: 'medium', // short, medium, long
  useEmojis: true,
  useHashtags: true,

  // Competitors
  competitors: [],
  competitorAnalysisEnabled: true,

  // Documents
  uploadedDocuments: [],
  documentSummaryEnabled: true,

  // Integrations
  integrationsEnabled: {
    notion: false,
    googleDrive: false,
    jira: false
  },

  // AI preferences
  llmProvider: 'openai', // openai, claude
  temperature: 0.7, // 0-1
  includeContext: true,

  // Metadata
  lastUpdated: null,
  version: '1.0'
}
```

## Advanced Examples

### Auto-Save Pattern

Automatically save preferences after user stops typing:

```jsx
function MyComponent() {
  const { preferences, hasChanges, updatePreference, savePreferences } = useBrandPreferences()

  useEffect(() => {
    if (hasChanges) {
      const timer = setTimeout(() => {
        savePreferences()
      }, 2000) // Save 2 seconds after last change

      return () => clearTimeout(timer)
    }
  }, [hasChanges, savePreferences])

  return (
    <input
      value={preferences.brandName}
      onChange={(e) => updatePreference('brandName', e.target.value)}
    />
  )
}
```

### Save with Confirmation

Show confirmation after successful save:

```jsx
function MyComponent() {
  const [showSuccess, setShowSuccess] = useState(false)
  const { savePreferences } = useBrandPreferences()

  const handleSave = async () => {
    const success = await savePreferences()
    if (success) {
      setShowSuccess(true)
      setTimeout(() => setShowSuccess(false), 3000)
    }
  }

  return (
    <div>
      <button onClick={handleSave}>Save</button>
      {showSuccess && <div>✓ Saved successfully!</div>}
    </div>
  )
}
```

### Conditional Rendering Based on Preferences

```jsx
function ContentGenerator() {
  const { preferences } = useBrandPreferences()

  return (
    <div>
      {preferences.preferredPlatforms.includes('instagram') && (
        <InstagramPreview />
      )}

      {preferences.useEmojis && (
        <EmojiPicker />
      )}

      {preferences.competitors.length > 0 && (
        <CompetitorAnalysis competitors={preferences.competitors} />
      )}
    </div>
  )
}
```

### Using Preferences in API Calls

```jsx
function GenerateContent() {
  const { preferences } = useBrandPreferences()

  const generatePost = async () => {
    const response = await api.post('/api/generate-post', {
      brandContext: {
        name: preferences.brandName,
        tone: preferences.brandTone,
        voice: preferences.brandVoice,
        targetAudience: preferences.targetAudience
      },
      preferences: {
        style: preferences.contentStyle,
        length: preferences.contentLength,
        platforms: preferences.preferredPlatforms
      }
    })

    return response.data
  }

  return (
    <button onClick={generatePost}>
      Generate Post
    </button>
  )
}
```

## Integration with Existing BrandContext Page

To integrate with the existing `BrandContext.jsx` page:

```jsx
// In BrandContext.jsx, add the hook
import { useBrandPreferences } from '../hooks/useBrandPreferences'

function BrandContext() {
  const {
    preferences,
    updatePreference,
    addCompetitor,
    addDocument,
    savePreferences
  } = useBrandPreferences()

  // When user uploads a document
  const handleDocumentUpload = async (doc) => {
    // ... existing upload logic
    addDocument({
      id: doc.id,
      name: doc.name,
      uploadedAt: new Date().toISOString()
    })
    await savePreferences()
  }

  // When user adds a competitor
  const handleAddCompetitor = async (name) => {
    addCompetitor(name)
    await savePreferences()
  }

  // Rest of component...
}
```

## Storage Behavior

### Authenticated Users
- Preferences saved to **localStorage** (persistent across sessions)
- Synced to backend API (optional, non-critical)
- Keyed by user ID: `user_context_{userId}_brand_preferences`

### Guest Users
- Preferences saved to **sessionStorage** (cleared when browser closes)
- Not synced to backend
- Keyed by guest session ID: `user_context_guest_{sessionId}_brand_preferences`

## Error Handling

The hook handles errors gracefully:

```jsx
function MyComponent() {
  const { error, savePreferences } = useBrandPreferences()

  return (
    <div>
      {error && (
        <div className="error-message">
          ⚠️ {error}
        </div>
      )}

      <button onClick={savePreferences}>Save</button>
    </div>
  )
}
```

## Performance Considerations

- **Lazy loading**: Preferences load only when component mounts
- **Debounced saves**: Use setTimeout for auto-save to avoid excessive writes
- **Local first**: Storage operations are synchronous, API sync is async and non-blocking
- **Change tracking**: Only saves when `hasChanges` is true

## Backend API (Optional)

If you want to sync to backend, create this endpoint:

```python
@app.post("/api/user/preferences")
async def save_user_preferences(
    request: dict,
    current_user: Optional[User] = Depends(get_current_user)
):
    if current_user:
        # Save to database
        user_preferences = UserPreferences(
            user_id=current_user.id,
            category=request.get('category', 'brand_context'),
            preferences=request.get('preferences'),
            updated_at=datetime.utcnow()
        )
        db.add(user_preferences)
        db.commit()

    return {"success": True}
```

## Complete Example Component

See `BrandPreferencesPanel.jsx` for a complete working example that demonstrates all features of the hook.

## Troubleshooting

### Preferences not persisting
- Check that `contextStorage` is working
- Verify user is authenticated or guest session exists
- Check browser console for errors

### Changes not saving
- Ensure `savePreferences()` is being called
- Check `saving` and `error` states
- Verify localStorage/sessionStorage permissions

### Import fails
- Ensure JSON format matches preference structure
- Check for invalid or missing required fields
- Look for browser console errors

## Best Practices

1. **Save explicitly** - Don't auto-save on every keystroke, use debouncing
2. **Show status** - Display `saving` and `hasChanges` states to users
3. **Handle errors** - Always display `error` messages to users
4. **Validate inputs** - Validate before calling update functions
5. **Test both modes** - Test with authenticated and guest users

## Support

For issues or questions, check:
- Browser console for error messages
- `contextStorage.js` for storage utilities
- `CLAUDE.md` for project architecture

---

Generated by Claude Code
