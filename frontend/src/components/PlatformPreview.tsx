/**
 * PlatformPreview component for displaying and editing platform-adapted content
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { platformApi } from '../services/api'
import { PublishScheduler } from './PublishScheduler'

interface PlatformContent {
  id: string
  draft_id: string
  platform_type: string
  adapted_content: string
  user_edits: string | null
  final_content: string
  metadata: Record<string, unknown>
  is_approved: boolean
  compliance_passed: boolean | null
  compliance_issues: string[]
  character_count: number
  created_at: string
  updated_at: string
}

interface PlatformPreviewProps {
  draftId: string
  onAdaptationComplete?: () => void
}

const PLATFORM_INFO: Record<string, { label: string; icon: string; color: string }> = {
  twitter: { label: 'Twitter', icon: '🐦', color: '#1DA1F2' },
  youtube: { label: 'YouTube', icon: '📺', color: '#FF0000' },
  xiaohongshu: { label: '小红书', icon: '📕', color: '#FE2C55' },
  douyin: { label: '抖音', icon: '🎵', color: '#000000' },
  wechat: { label: '微信', icon: '💬', color: '#07C160' },
}

export function PlatformPreview({ draftId, onAdaptationComplete }: PlatformPreviewProps) {
  const queryClient = useQueryClient()
  const [selectedPlatform, setSelectedPlatform] = useState<string | null>(null)
  const [editMode, setEditMode] = useState(false)
  const [editContent, setEditContent] = useState('')

  // Fetch adaptations
  const { data: adaptations, isLoading } = useQuery<PlatformContent[]>({
    queryKey: ['adaptations', draftId],
    queryFn: () => platformApi.getDraftAdaptations(draftId),
  })

  // Adapt draft mutation
  const adaptMutation = useMutation({
    mutationFn: () => platformApi.adaptDraft(draftId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['adaptations', draftId] })
      onAdaptationComplete?.()
    },
  })

  // Update content mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: { user_edits?: string; is_approved?: boolean } }) =>
      platformApi.updateContent(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['adaptations', draftId] })
      setEditMode(false)
    },
  })

  // Approve mutation
  const approveMutation = useMutation({
    mutationFn: (id: string) => platformApi.approveContent(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['adaptations', draftId] })
    },
  })

  const selectedContent = adaptations?.find(a => a.platform_type === selectedPlatform)

  const handleAdapt = async () => {
    await adaptMutation.mutateAsync()
  }

  const handleSaveEdit = async () => {
    if (!selectedContent) return
    await updateMutation.mutateAsync({
      id: selectedContent.id,
      data: { user_edits: editContent },
    })
  }

  const handleApprove = async (content: PlatformContent) => {
    await approveMutation.mutateAsync(content.id)
  }

  const handleStartEdit = () => {
    if (!selectedContent) return
    setEditContent(selectedContent.final_content)
    setEditMode(true)
  }

  const isLoading_ = adaptMutation.isPending || updateMutation.isPending || approveMutation.isPending

  return (
    <div style={{ border: '1px solid #ddd', borderRadius: '8px', overflow: 'hidden' }}>
      {/* Header */}
      <div style={{ padding: '1rem', backgroundColor: '#f5f5f5', borderBottom: '1px solid #ddd' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 style={{ margin: 0 }}>Platform Adaptations</h3>
          <button
            onClick={handleAdapt}
            disabled={isLoading_}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#9C27B0',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: isLoading_ ? 'not-allowed' : 'pointer',
            }}
          >
            {adaptMutation.isPending ? 'Adapting...' : adaptations?.length ? 'Re-adapt All' : 'Adapt to Platforms'}
          </button>
        </div>
      </div>

      {/* Platform tabs */}
      {adaptations && adaptations.length > 0 && (
        <div style={{ display: 'flex', borderBottom: '1px solid #ddd', overflowX: 'auto' }}>
          {adaptations.map(content => {
            const info = PLATFORM_INFO[content.platform_type] || { label: content.platform_type, icon: '📱', color: '#666' }
            const isSelected = selectedPlatform === content.platform_type
            return (
              <button
                key={content.id}
                onClick={() => {
                  setSelectedPlatform(content.platform_type)
                  setEditMode(false)
                }}
                style={{
                  padding: '0.75rem 1rem',
                  border: 'none',
                  borderBottom: isSelected ? `3px solid ${info.color}` : '3px solid transparent',
                  backgroundColor: isSelected ? '#f0f0f0' : 'white',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                  whiteSpace: 'nowrap',
                }}
              >
                <span>{info.icon}</span>
                <span>{info.label}</span>
                {content.is_approved && <span style={{ color: '#4CAF50' }}>✓</span>}
                {content.compliance_passed === false && <span style={{ color: '#f44336' }}>⚠</span>}
              </button>
            )
          })}
        </div>
      )}

      {/* Content area */}
      <div style={{ padding: '1rem' }}>
        {isLoading ? (
          <p>Loading adaptations...</p>
        ) : !adaptations || adaptations.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '2rem', color: '#666' }}>
            <p>No platform adaptations yet.</p>
            <p>Click "Adapt to Platforms" to generate content for all platforms.</p>
          </div>
        ) : !selectedPlatform ? (
          <div style={{ textAlign: 'center', padding: '2rem', color: '#666' }}>
            <p>Select a platform tab above to preview the adapted content.</p>
          </div>
        ) : selectedContent ? (
          <div>
            {/* Metadata bar */}
            <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
              <span style={{ padding: '0.25rem 0.5rem', backgroundColor: '#e0e0e0', borderRadius: '4px', fontSize: '0.85rem' }}>
                {selectedContent.character_count} chars
              </span>
              {selectedContent.metadata.tweet_count != null && (
                <span style={{ padding: '0.25rem 0.5rem', backgroundColor: '#e0e0e0', borderRadius: '4px', fontSize: '0.85rem' }}>
                  {String(selectedContent.metadata.tweet_count)} tweets
                </span>
              )}
              {Array.isArray(selectedContent.metadata.hashtags) && selectedContent.metadata.hashtags.length > 0 && (
                <span style={{ padding: '0.25rem 0.5rem', backgroundColor: '#e0e0e0', borderRadius: '4px', fontSize: '0.85rem' }}>
                  {selectedContent.metadata.hashtags.length} hashtags
                </span>
              )}
              <span
                style={{
                  padding: '0.25rem 0.5rem',
                  backgroundColor: selectedContent.compliance_passed ? '#c8e6c9' : selectedContent.compliance_passed === false ? '#ffcdd2' : '#fff9c4',
                  borderRadius: '4px',
                  fontSize: '0.85rem',
                }}
              >
                {selectedContent.compliance_passed ? '✓ Compliant' : selectedContent.compliance_passed === false ? '⚠ Issues' : '? Unchecked'}
              </span>
            </div>

            {/* Compliance issues */}
            {selectedContent.compliance_issues.length > 0 && (
              <div style={{ padding: '0.75rem', backgroundColor: '#fff3e0', borderRadius: '4px', marginBottom: '1rem' }}>
                <strong style={{ color: '#e65100' }}>Compliance Issues:</strong>
                <ul style={{ margin: '0.5rem 0 0 1.5rem', padding: 0 }}>
                  {selectedContent.compliance_issues.map((issue, i) => (
                    <li key={i} style={{ fontSize: '0.9rem' }}>{issue}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Content display/edit */}
            {editMode ? (
              <div>
                <textarea
                  value={editContent}
                  onChange={e => setEditContent(e.target.value)}
                  style={{
                    width: '100%',
                    minHeight: '300px',
                    padding: '1rem',
                    border: '1px solid #ddd',
                    borderRadius: '4px',
                    fontFamily: 'inherit',
                    lineHeight: '1.6',
                    resize: 'vertical',
                  }}
                />
                <div style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem' }}>
                  <button
                    onClick={handleSaveEdit}
                    disabled={updateMutation.isPending}
                    style={{
                      padding: '0.5rem 1rem',
                      backgroundColor: '#4CAF50',
                      color: 'white',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                    }}
                  >
                    {updateMutation.isPending ? 'Saving...' : 'Save Changes'}
                  </button>
                  <button
                    onClick={() => setEditMode(false)}
                    style={{
                      padding: '0.5rem 1rem',
                      backgroundColor: '#e0e0e0',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                    }}
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div>
                <div
                  style={{
                    padding: '1rem',
                    backgroundColor: '#fafafa',
                    border: '1px solid #ddd',
                    borderRadius: '4px',
                    whiteSpace: 'pre-wrap',
                    lineHeight: '1.6',
                    maxHeight: '400px',
                    overflow: 'auto',
                  }}
                >
                  {selectedContent.final_content}
                </div>
                {selectedContent.user_edits && (
                  <div style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: '#666' }}>
                    * Content has been manually edited
                  </div>
                )}
                <div style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem' }}>
                  <button
                    onClick={handleStartEdit}
                    style={{
                      padding: '0.5rem 1rem',
                      backgroundColor: '#2196F3',
                      color: 'white',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                    }}
                  >
                    Edit Content
                  </button>
                  <button
                    onClick={() => handleApprove(selectedContent)}
                    disabled={selectedContent.is_approved || approveMutation.isPending}
                    style={{
                      padding: '0.5rem 1rem',
                      backgroundColor: selectedContent.is_approved ? '#c8e6c9' : '#4CAF50',
                      color: selectedContent.is_approved ? '#2e7d32' : 'white',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: selectedContent.is_approved ? 'default' : 'pointer',
                    }}
                  >
                    {selectedContent.is_approved ? '✓ Approved' : 'Approve for Publishing'}
                  </button>
                </div>

                {/* Publishing section - shown when approved */}
                {selectedContent.is_approved && (
                  <div style={{ marginTop: '1.5rem' }}>
                    <PublishScheduler
                      platformContentId={selectedContent.id}
                      platformType={PLATFORM_INFO[selectedContent.platform_type]?.label || selectedContent.platform_type}
                    />
                  </div>
                )}
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  )
}
