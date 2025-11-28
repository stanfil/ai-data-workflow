/**
 * DraftEditor component for creating and editing drafts
 */

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { draftApi } from '../services/api'
import { PlatformPreview } from './PlatformPreview'

interface Resource {
  id: string
  title: string
  url: string
  ai_summary: string | null
}

interface FeedbackEntry {
  version: number
  feedback: string
  timestamp: string
}

interface Draft {
  id: string
  title: string
  body: string
  topic: string | null
  angle: string | null
  status: string
  version: number
  word_count: number
  feedback_history: FeedbackEntry[]
  resources: Resource[]
  created_at: string
  updated_at: string
  finalized_at: string | null
}

interface DraftEditorProps {
  draft?: Draft
  selectedResources?: Resource[]
  onClose?: () => void
  onSave?: (draft: Draft) => void
}

export function DraftEditor({
  draft,
  selectedResources = [],
  onClose,
  onSave,
}: DraftEditorProps) {
  const queryClient = useQueryClient()
  const [topic, setTopic] = useState(draft?.topic || '')
  const [angle, setAngle] = useState(draft?.angle || '')
  const [title, setTitle] = useState(draft?.title || '')
  const [body, setBody] = useState(draft?.body || '')
  const [feedback, setFeedback] = useState('')
  const [showHistory, setShowHistory] = useState(false)

  const isNew = !draft
  const isFinalized = draft?.status === 'finalized'

  // Create draft mutation
  const createMutation = useMutation({
    mutationFn: (data: { resource_ids: string[]; topic: string; angle: string }) =>
      draftApi.create(data),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['drafts'] })
      onSave?.(data)
    },
  })

  // Update draft mutation
  const updateMutation = useMutation({
    mutationFn: (data: { title?: string; body?: string }) =>
      draftApi.update(draft!.id, data),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['drafts'] })
      setTitle(data.title)
      setBody(data.body)
      onSave?.(data)
    },
  })

  // Refine draft mutation
  const refineMutation = useMutation({
    mutationFn: (feedbackText: string) => draftApi.refine(draft!.id, feedbackText),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['drafts'] })
      setTitle(data.title)
      setBody(data.body)
      setFeedback('')
      onSave?.(data)
    },
  })

  // Finalize draft mutation
  const finalizeMutation = useMutation({
    mutationFn: () => draftApi.finalize(draft!.id),
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ['drafts'] })
      onSave?.(data)
    },
  })

  const handleCreate = async () => {
    if (!topic || !angle || selectedResources.length === 0) {
      alert('Please provide topic, angle, and select at least one resource')
      return
    }
    await createMutation.mutateAsync({
      resource_ids: selectedResources.map(r => r.id),
      topic,
      angle,
    })
  }

  const handleSave = async () => {
    if (!draft) return
    await updateMutation.mutateAsync({ title, body })
  }

  const handleRefine = async () => {
    if (!draft || !feedback.trim()) return
    await refineMutation.mutateAsync(feedback)
  }

  const handleFinalize = async () => {
    if (!draft) return
    if (window.confirm('Are you sure you want to finalize this draft? It will be ready for platform adaptation.')) {
      await finalizeMutation.mutateAsync()
    }
  }

  const isLoading = createMutation.isPending || updateMutation.isPending || refineMutation.isPending || finalizeMutation.isPending

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div style={{ padding: '1rem', borderBottom: '1px solid #ddd', backgroundColor: '#f5f5f5' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ margin: 0 }}>{isNew ? 'Create New Draft' : `Edit Draft (v${draft?.version})`}</h2>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            {!isNew && !isFinalized && (
              <button
                onClick={handleFinalize}
                disabled={isLoading}
                style={{
                  padding: '0.5rem 1rem',
                  backgroundColor: '#9C27B0',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: isLoading ? 'not-allowed' : 'pointer',
                }}
              >
                Finalize
              </button>
            )}
            {onClose && (
              <button
                onClick={onClose}
                style={{
                  padding: '0.5rem 1rem',
                  backgroundColor: '#e0e0e0',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: 'pointer',
                }}
              >
                Close
              </button>
            )}
          </div>
        </div>

        {/* Status badge */}
        {draft && (
          <div style={{ marginTop: '0.5rem' }}>
            <span
              style={{
                padding: '0.25rem 0.75rem',
                backgroundColor: isFinalized ? '#4CAF50' : '#FF9800',
                color: 'white',
                borderRadius: '12px',
                fontSize: '0.85rem',
              }}
            >
              {draft.status}
            </span>
            <span style={{ marginLeft: '1rem', color: '#666' }}>
              {draft.word_count} words
            </span>
          </div>
        )}
      </div>

      {/* Form for new draft */}
      {isNew && (
        <div style={{ padding: '1rem', borderBottom: '1px solid #ddd' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 'bold' }}>
                Topic *
              </label>
              <input
                type="text"
                value={topic}
                onChange={e => setTopic(e.target.value)}
                placeholder="e.g., AI Trends in 2024"
                style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 'bold' }}>
                Angle/Perspective *
              </label>
              <input
                type="text"
                value={angle}
                onChange={e => setAngle(e.target.value)}
                placeholder="e.g., Developer perspective"
                style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
              />
            </div>
          </div>

          {/* Selected resources */}
          <div style={{ marginTop: '1rem' }}>
            <strong>Selected Resources ({selectedResources.length}):</strong>
            {selectedResources.length === 0 ? (
              <p style={{ color: '#666', marginTop: '0.5rem' }}>No resources selected. Go to Resources page to select some.</p>
            ) : (
              <ul style={{ marginTop: '0.5rem', paddingLeft: '1.5rem' }}>
                {selectedResources.map(r => (
                  <li key={r.id} style={{ marginBottom: '0.25rem' }}>{r.title}</li>
                ))}
              </ul>
            )}
          </div>

          <button
            onClick={handleCreate}
            disabled={isLoading || !topic || !angle || selectedResources.length === 0}
            style={{
              marginTop: '1rem',
              padding: '0.75rem 1.5rem',
              backgroundColor: '#4CAF50',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: isLoading ? 'not-allowed' : 'pointer',
              fontWeight: 'bold',
            }}
          >
            {isLoading ? 'Generating...' : 'Generate Draft with AI'}
          </button>
        </div>
      )}

      {/* Editor area for existing draft */}
      {!isNew && (
        <>
          <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
            {/* Main editor */}
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', padding: '1rem' }}>
              <input
                type="text"
                value={title}
                onChange={e => setTitle(e.target.value)}
                disabled={isFinalized}
                placeholder="Title"
                style={{
                  fontSize: '1.5rem',
                  fontWeight: 'bold',
                  padding: '0.5rem',
                  border: '1px solid #ddd',
                  borderRadius: '4px',
                  marginBottom: '1rem',
                }}
              />
              <textarea
                value={body}
                onChange={e => setBody(e.target.value)}
                disabled={isFinalized}
                style={{
                  flex: 1,
                  padding: '1rem',
                  border: '1px solid #ddd',
                  borderRadius: '4px',
                  resize: 'none',
                  fontFamily: 'inherit',
                  lineHeight: '1.6',
                }}
              />
            </div>

            {/* Sidebar */}
            <div style={{ width: '300px', borderLeft: '1px solid #ddd', overflow: 'auto' }}>
              {/* Resources */}
              <div style={{ padding: '1rem', borderBottom: '1px solid #ddd' }}>
                <strong>Source Resources</strong>
                <ul style={{ marginTop: '0.5rem', paddingLeft: '1rem', fontSize: '0.85rem' }}>
                  {draft?.resources.map((r, i) => (
                    <li key={r.id} style={{ marginBottom: '0.5rem' }}>
                      <a href={r.url} target="_blank" rel="noopener noreferrer" style={{ color: '#2196F3' }}>
                        [Source {i + 1}] {r.title}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Version History */}
              <div style={{ padding: '1rem' }}>
                <div
                  style={{ cursor: 'pointer', display: 'flex', justifyContent: 'space-between' }}
                  onClick={() => setShowHistory(!showHistory)}
                >
                  <strong>Feedback History ({draft?.feedback_history.length || 0})</strong>
                  <span>{showHistory ? '▼' : '▶'}</span>
                </div>
                {showHistory && draft?.feedback_history.map((entry, i) => (
                  <div key={i} style={{ marginTop: '0.5rem', padding: '0.5rem', backgroundColor: '#f5f5f5', borderRadius: '4px', fontSize: '0.85rem' }}>
                    <div style={{ color: '#666' }}>Version {entry.version}</div>
                    <div>{entry.feedback}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Footer actions */}
          {!isFinalized && (
            <div style={{ padding: '1rem', borderTop: '1px solid #ddd', backgroundColor: '#f5f5f5' }}>
              <div style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ display: 'block', marginBottom: '0.25rem', fontWeight: 'bold' }}>
                    Refinement Feedback
                  </label>
                  <input
                    type="text"
                    value={feedback}
                    onChange={e => setFeedback(e.target.value)}
                    placeholder="e.g., Make it more technical, add more examples..."
                    style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
                  />
                </div>
                <button
                  onClick={handleRefine}
                  disabled={isLoading || !feedback.trim() || draft!.version >= 5}
                  style={{
                    padding: '0.5rem 1rem',
                    backgroundColor: '#2196F3',
                    color: 'white',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: isLoading || !feedback.trim() ? 'not-allowed' : 'pointer',
                  }}
                >
                  {isLoading ? 'Refining...' : `Refine (${5 - draft!.version} left)`}
                </button>
                <button
                  onClick={handleSave}
                  disabled={isLoading}
                  style={{
                    padding: '0.5rem 1rem',
                    backgroundColor: '#4CAF50',
                    color: 'white',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: isLoading ? 'not-allowed' : 'pointer',
                  }}
                >
                  Save Changes
                </button>
              </div>
            </div>
          )}

          {/* Platform Adaptations - shown for finalized drafts */}
          {isFinalized && (
            <div style={{ padding: '1rem', borderTop: '1px solid #ddd' }}>
              <PlatformPreview draftId={draft!.id} />
            </div>
          )}
        </>
      )}
    </div>
  )
}
