/**
 * BrandPreferencesPanel - Example component demonstrating useBrandPreferences hook
 *
 * This component shows how to integrate the brand preferences hook into your UI
 */
import { useEffect } from 'react'
import { Save, Download, Upload, RotateCcw, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react'
import { useBrandPreferences } from '../hooks/useBrandPreferences'

export function BrandPreferencesPanel() {
  const {
    preferences,
    loading,
    saving,
    error,
    hasChanges,
    updatePreference,
    updateNestedPreference,
    addCompetitor,
    removeCompetitor,
    togglePlatform,
    savePreferences,
    resetPreferences,
    exportPreferences,
    importPreferences,
    getPreferencesSummary
  } = useBrandPreferences()

  // Auto-save when changes are made (optional - you can also save manually)
  useEffect(() => {
    if (hasChanges) {
      const timer = setTimeout(() => {
        savePreferences()
      }, 2000) // Auto-save after 2 seconds of inactivity

      return () => clearTimeout(timer)
    }
  }, [hasChanges, savePreferences])

  const handleFileImport = (e) => {
    const file = e.target.files?.[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (event) => {
        const json = event.target?.result
        if (json) {
          importPreferences(json)
        }
      }
      reader.readAsText(file)
    }
  }

  const summary = getPreferencesSummary()

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-600">Loading preferences...</span>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      {/* Header with actions */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Brand Preferences</h2>
          <p className="text-sm text-gray-500 mt-1">
            Customize your brand context and content preferences
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={exportPreferences}
            className="flex items-center gap-2 px-3 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg transition"
            title="Export preferences"
          >
            <Download className="w-4 h-4" />
            Export
          </button>

          <label className="flex items-center gap-2 px-3 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg cursor-pointer transition">
            <Upload className="w-4 h-4" />
            Import
            <input
              type="file"
              accept=".json"
              onChange={handleFileImport}
              className="hidden"
            />
          </label>

          <button
            onClick={resetPreferences}
            className="flex items-center gap-2 px-3 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg transition"
            title="Reset to defaults"
          >
            <RotateCcw className="w-4 h-4" />
            Reset
          </button>

          <button
            onClick={() => savePreferences()}
            disabled={!hasChanges || saving}
            className="flex items-center gap-2 px-4 py-2 text-sm bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 text-white rounded-lg transition"
          >
            {saving ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Save className="w-4 h-4" />
            )}
            {saving ? 'Saving...' : hasChanges ? 'Save Changes' : 'Saved'}
          </button>
        </div>
      </div>

      {/* Status messages */}
      {error && (
        <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5" />
          <span>{error}</span>
        </div>
      )}

      {!hasChanges && !error && summary.lastUpdated && (
        <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700">
          <CheckCircle2 className="w-5 h-5" />
          <span>Preferences saved • Last updated: {new Date(summary.lastUpdated).toLocaleString()}</span>
        </div>
      )}

      {/* Brand Identity Section */}
      <div className="bg-white border rounded-lg p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Brand Identity</h3>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Brand Name
          </label>
          <input
            type="text"
            value={preferences.brandName}
            onChange={(e) => updatePreference('brandName', e.target.value)}
            placeholder="Enter your brand name"
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Brand Description
          </label>
          <textarea
            value={preferences.brandDescription}
            onChange={(e) => updatePreference('brandDescription', e.target.value)}
            placeholder="Describe your brand, mission, and values"
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Brand Tone
            </label>
            <select
              value={preferences.brandTone}
              onChange={(e) => updatePreference('brandTone', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="professional">Professional</option>
              <option value="casual">Casual</option>
              <option value="friendly">Friendly</option>
              <option value="authoritative">Authoritative</option>
              <option value="playful">Playful</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Brand Voice
            </label>
            <select
              value={preferences.brandVoice}
              onChange={(e) => updatePreference('brandVoice', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="informative">Informative</option>
              <option value="persuasive">Persuasive</option>
              <option value="inspiring">Inspiring</option>
              <option value="educational">Educational</option>
              <option value="entertaining">Entertaining</option>
            </select>
          </div>
        </div>
      </div>

      {/* Target Audience Section */}
      <div className="bg-white border rounded-lg p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Target Audience</h3>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Demographics
            </label>
            <input
              type="text"
              value={preferences.targetAudience.demographics}
              onChange={(e) => updateNestedPreference('targetAudience', 'demographics', e.target.value)}
              placeholder="e.g., 25-45, tech professionals"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Interests
            </label>
            <input
              type="text"
              value={preferences.targetAudience.interests}
              onChange={(e) => updateNestedPreference('targetAudience', 'interests', e.target.value)}
              placeholder="e.g., AI, productivity, innovation"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Pain Points
            </label>
            <input
              type="text"
              value={preferences.targetAudience.painPoints}
              onChange={(e) => updateNestedPreference('targetAudience', 'painPoints', e.target.value)}
              placeholder="e.g., time management, scaling"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Goals
            </label>
            <input
              type="text"
              value={preferences.targetAudience.goals}
              onChange={(e) => updateNestedPreference('targetAudience', 'goals', e.target.value)}
              placeholder="e.g., increase efficiency, grow revenue"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>
      </div>

      {/* Content Preferences Section */}
      <div className="bg-white border rounded-lg p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Content Preferences</h3>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Content Style
            </label>
            <select
              value={preferences.contentStyle}
              onChange={(e) => updatePreference('contentStyle', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="educational">Educational</option>
              <option value="promotional">Promotional</option>
              <option value="storytelling">Storytelling</option>
              <option value="data-driven">Data-Driven</option>
              <option value="conversational">Conversational</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Content Length
            </label>
            <select
              value={preferences.contentLength}
              onChange={(e) => updatePreference('contentLength', e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="short">Short (Quick reads)</option>
              <option value="medium">Medium (Balanced)</option>
              <option value="long">Long (In-depth)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Preferred Platforms
          </label>
          <div className="flex flex-wrap gap-2">
            {['instagram', 'linkedin', 'twitter', 'tiktok'].map((platform) => (
              <button
                key={platform}
                onClick={() => togglePlatform(platform)}
                className={`px-4 py-2 rounded-lg border transition ${
                  preferences.preferredPlatforms.includes(platform)
                    ? 'bg-blue-500 text-white border-blue-500'
                    : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50'
                }`}
              >
                {platform.charAt(0).toUpperCase() + platform.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <div className="flex gap-4">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={preferences.useEmojis}
              onChange={(e) => updatePreference('useEmojis', e.target.checked)}
              className="w-4 h-4 text-blue-500 border-gray-300 rounded focus:ring-blue-500"
            />
            <span className="text-sm text-gray-700">Use Emojis</span>
          </label>

          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={preferences.useHashtags}
              onChange={(e) => updatePreference('useHashtags', e.target.checked)}
              className="w-4 h-4 text-blue-500 border-gray-300 rounded focus:ring-blue-500"
            />
            <span className="text-sm text-gray-700">Use Hashtags</span>
          </label>
        </div>
      </div>

      {/* Competitors Section */}
      <div className="bg-white border rounded-lg p-6 space-y-4">
        <h3 className="text-lg font-semibold text-gray-900">Competitors</h3>

        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Add competitor name"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && e.target.value.trim()) {
                addCompetitor(e.target.value)
                e.target.value = ''
              }
            }}
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {preferences.competitors.map((competitor) => (
            <div
              key={competitor}
              className="flex items-center gap-2 px-3 py-1 bg-gray-100 rounded-lg"
            >
              <span className="text-sm">{competitor}</span>
              <button
                onClick={() => removeCompetitor(competitor)}
                className="text-gray-500 hover:text-red-500"
              >
                ×
              </button>
            </div>
          ))}
        </div>

        {preferences.competitors.length === 0 && (
          <p className="text-sm text-gray-500">
            No competitors added. Press Enter to add.
          </p>
        )}
      </div>

      {/* Summary Stats */}
      <div className="bg-gray-50 border rounded-lg p-4">
        <h4 className="text-sm font-semibold text-gray-700 mb-2">Preferences Summary</h4>
        <div className="grid grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-gray-600">Brand Info:</span>{' '}
            <span className={summary.hasBrandInfo ? 'text-green-600 font-medium' : 'text-gray-400'}>
              {summary.hasBrandInfo ? 'Complete' : 'Incomplete'}
            </span>
          </div>
          <div>
            <span className="text-gray-600">Competitors:</span>{' '}
            <span className="font-medium">{summary.competitorCount}</span>
          </div>
          <div>
            <span className="text-gray-600">Documents:</span>{' '}
            <span className="font-medium">{summary.documentCount}</span>
          </div>
          <div>
            <span className="text-gray-600">Platforms:</span>{' '}
            <span className="font-medium">{summary.platformCount}</span>
          </div>
        </div>
      </div>
    </div>
  )
}
