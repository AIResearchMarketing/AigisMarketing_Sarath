/**
 * useBrandPreferences - React hook for managing brand context user preferences
 *
 * Stores and retrieves user preferences for:
 * - Brand documents
 * - Competitors
 * - Tone/voice settings
 * - Target audience
 * - Preferred content styles
 * - Integration settings
 *
 * Uses contextStorage for user-specific persistence (localStorage for auth users, sessionStorage for guests)
 */
import { useState, useCallback, useEffect } from 'react'
import { contextStorage } from '../utils/contextStorage'
import { api } from '../utils/api'

const BRAND_PREFS_KEY = 'brand_preferences'

// Default preferences structure
const DEFAULT_PREFERENCES = {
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
  preferredPlatforms: [], // instagram, linkedin, twitter, tiktok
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
  temperature: 0.7, // creativity level (0-1)
  includeContext: true, // use memory/context in generation

  // Metadata
  lastUpdated: null,
  version: '1.0'
}

export function useBrandPreferences() {
  const [preferences, setPreferences] = useState(DEFAULT_PREFERENCES)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [hasChanges, setHasChanges] = useState(false)

  /**
   * Load preferences from contextStorage on mount
   */
  useEffect(() => {
    loadPreferences()
  }, [])

  /**
   * Load preferences from storage
   */
  const loadPreferences = useCallback(() => {
    try {
      setLoading(true)
      setError(null)

      const stored = contextStorage.getContext(BRAND_PREFS_KEY)

      if (stored) {
        // Merge stored preferences with defaults (in case new fields were added)
        setPreferences({
          ...DEFAULT_PREFERENCES,
          ...stored,
          targetAudience: {
            ...DEFAULT_PREFERENCES.targetAudience,
            ...(stored.targetAudience || {})
          },
          integrationsEnabled: {
            ...DEFAULT_PREFERENCES.integrationsEnabled,
            ...(stored.integrationsEnabled || {})
          }
        })
        console.log('[BrandPreferences] Loaded preferences from storage')
      } else {
        console.log('[BrandPreferences] No stored preferences found, using defaults')
        setPreferences(DEFAULT_PREFERENCES)
      }

      setHasChanges(false)
    } catch (err) {
      console.error('[BrandPreferences] Error loading preferences:', err)
      setError('Failed to load preferences')
    } finally {
      setLoading(false)
    }
  }, [])

  /**
   * Save preferences to storage
   */
  const savePreferences = useCallback(async (prefsToSave = null) => {
    try {
      setSaving(true)
      setError(null)

      const prefsData = prefsToSave || preferences
      const dataToSave = {
        ...prefsData,
        lastUpdated: new Date().toISOString()
      }

      // Save to local storage
      const success = contextStorage.saveContext(BRAND_PREFS_KEY, dataToSave)

      if (!success) {
        throw new Error('Failed to save to storage')
      }

      // Optionally save to backend API (if user is authenticated)
      try {
        await api.post('/api/user/preferences', {
          preferences: dataToSave,
          category: 'brand_context'
        })
        console.log('[BrandPreferences] Synced preferences to backend')
      } catch (apiError) {
        // Don't fail if backend sync fails - local storage is primary
        console.warn('[BrandPreferences] Backend sync failed (non-critical):', apiError)
      }

      setHasChanges(false)
      console.log('[BrandPreferences] Saved preferences')
      return true
    } catch (err) {
      console.error('[BrandPreferences] Error saving preferences:', err)
      setError('Failed to save preferences')
      return false
    } finally {
      setSaving(false)
    }
  }, [preferences])

  /**
   * Update a specific preference field
   */
  const updatePreference = useCallback((key, value) => {
    setPreferences(prev => {
      const updated = { ...prev, [key]: value }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Update nested preference (e.g., targetAudience.demographics)
   */
  const updateNestedPreference = useCallback((parentKey, childKey, value) => {
    setPreferences(prev => {
      const updated = {
        ...prev,
        [parentKey]: {
          ...prev[parentKey],
          [childKey]: value
        }
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Batch update multiple preferences
   */
  const updatePreferences = useCallback((updates) => {
    setPreferences(prev => {
      const updated = { ...prev, ...updates }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Add a competitor to the list
   */
  const addCompetitor = useCallback((competitor) => {
    if (!competitor || !competitor.trim()) return

    setPreferences(prev => {
      const competitors = prev.competitors || []
      if (competitors.includes(competitor.trim())) {
        return prev // Already exists
      }

      const updated = {
        ...prev,
        competitors: [...competitors, competitor.trim()]
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Remove a competitor from the list
   */
  const removeCompetitor = useCallback((competitor) => {
    setPreferences(prev => {
      const updated = {
        ...prev,
        competitors: (prev.competitors || []).filter(c => c !== competitor)
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Add an uploaded document to the list
   */
  const addDocument = useCallback((doc) => {
    setPreferences(prev => {
      const documents = prev.uploadedDocuments || []
      const updated = {
        ...prev,
        uploadedDocuments: [
          ...documents,
          {
            id: doc.id,
            name: doc.name,
            uploadedAt: new Date().toISOString(),
            ...doc
          }
        ]
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Remove a document from the list
   */
  const removeDocument = useCallback((docId) => {
    setPreferences(prev => {
      const updated = {
        ...prev,
        uploadedDocuments: (prev.uploadedDocuments || []).filter(d => d.id !== docId)
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Toggle a preferred platform
   */
  const togglePlatform = useCallback((platform) => {
    setPreferences(prev => {
      const platforms = prev.preferredPlatforms || []
      const updated = {
        ...prev,
        preferredPlatforms: platforms.includes(platform)
          ? platforms.filter(p => p !== platform)
          : [...platforms, platform]
      }
      setHasChanges(true)
      return updated
    })
  }, [])

  /**
   * Reset preferences to defaults
   */
  const resetPreferences = useCallback(() => {
    setPreferences(DEFAULT_PREFERENCES)
    setHasChanges(true)
  }, [])

  /**
   * Export preferences as JSON
   */
  const exportPreferences = useCallback(() => {
    const dataStr = JSON.stringify(preferences, null, 2)
    const dataBlob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(dataBlob)
    const link = document.createElement('a')
    link.href = url
    link.download = `brand-preferences-${new Date().toISOString().split('T')[0]}.json`
    link.click()
    URL.revokeObjectURL(url)
  }, [preferences])

  /**
   * Import preferences from JSON
   */
  const importPreferences = useCallback((jsonData) => {
    try {
      const imported = typeof jsonData === 'string' ? JSON.parse(jsonData) : jsonData

      // Validate imported data
      if (!imported || typeof imported !== 'object') {
        throw new Error('Invalid preferences format')
      }

      // Merge with defaults to ensure all fields exist
      const merged = {
        ...DEFAULT_PREFERENCES,
        ...imported,
        targetAudience: {
          ...DEFAULT_PREFERENCES.targetAudience,
          ...(imported.targetAudience || {})
        },
        integrationsEnabled: {
          ...DEFAULT_PREFERENCES.integrationsEnabled,
          ...(imported.integrationsEnabled || {})
        }
      }

      setPreferences(merged)
      setHasChanges(true)
      return true
    } catch (err) {
      console.error('[BrandPreferences] Error importing preferences:', err)
      setError('Failed to import preferences')
      return false
    }
  }, [])

  /**
   * Get a summary of current preferences
   */
  const getPreferencesSummary = useCallback(() => {
    return {
      hasBrandInfo: !!(preferences.brandName && preferences.brandDescription),
      hasTargetAudience: !!(preferences.targetAudience.demographics || preferences.targetAudience.interests),
      competitorCount: (preferences.competitors || []).length,
      documentCount: (preferences.uploadedDocuments || []).length,
      platformCount: (preferences.preferredPlatforms || []).length,
      lastUpdated: preferences.lastUpdated
    }
  }, [preferences])

  return {
    // State
    preferences,
    loading,
    saving,
    error,
    hasChanges,

    // Actions
    loadPreferences,
    savePreferences,
    updatePreference,
    updateNestedPreference,
    updatePreferences,
    addCompetitor,
    removeCompetitor,
    addDocument,
    removeDocument,
    togglePlatform,
    resetPreferences,
    exportPreferences,
    importPreferences,

    // Helpers
    getPreferencesSummary
  }
}
