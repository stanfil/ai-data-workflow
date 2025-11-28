/**
 * Drafts listing and management page
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { draftApi } from '../services/api'
import { DraftEditor } from '../components/DraftEditor'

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

interface DraftListResponse {
  drafts: Draft[]
  total: number
  page: number
  page_size: number
  has_next: boolean
}

export function DraftsPage() {
  const queryClient = useQueryClient()
  const [selectedDraft, setSelectedDraft] = useState<Draft | null>(null)
  const [showEditor, setShowEditor] = useState(false)
  const [filters, setFilters] = useState({
    page: 1,
    page_size: 10,
    status: '',
  })

  // Fetch drafts
  const { data, isLoading } = useQuery<DraftListResponse>({
    queryKey: ['drafts', filters],
    queryFn: () =>
      draftApi.list({
        page: filters.page,
        page_size: filters.page_size,
        status: filters.status || undefined,
      }),
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => draftApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['drafts'] })
    },
  })

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this draft?')) {
      await deleteMutation.mutateAsync(id)
    }
  }

  const handleOpenDraft = (draft: Draft) => {
    setSelectedDraft(draft)
    setShowEditor(true)
  }

  const handleCloseDraft = () => {
    setSelectedDraft(null)
    setShowEditor(false)
    queryClient.invalidateQueries({ queryKey: ['drafts'] })
  }

  // Show editor full screen if selected
  if (showEditor) {
    return (
      <div style={{ height: 'calc(100vh - 60px)' }}>
        <DraftEditor
          draft={selectedDraft || undefined}
          onClose={handleCloseDraft}
          onSave={draft => {
            setSelectedDraft(draft)
          }}
        />
      </div>
    )
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h1 style={{ margin: 0 }}>Drafts</h1>
        <a
          href="/resources"
          style={{
            padding: '0.75rem 1.5rem',
            backgroundColor: '#4CAF50',
            color: 'white',
            textDecoration: 'none',
            borderRadius: '6px',
            fontWeight: 'bold',
          }}
        >
          + Create New Draft
        </a>
      </div>

      {/* Filters */}
      <div
        style={{
          padding: '1rem',
          backgroundColor: '#f5f5f5',
          borderRadius: '8px',
          marginBottom: '1.5rem',
        }}
      >
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <div>
            <label style={{ marginRight: '0.5rem' }}>Status:</label>
            <select
              value={filters.status}
              onChange={e => setFilters({ ...filters, status: e.target.value, page: 1 })}
              style={{ padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
            >
              <option value="">All</option>
              <option value="in_progress">In Progress</option>
              <option value="finalized">Finalized</option>
            </select>
          </div>
          <button
            onClick={() => setFilters({ page: 1, page_size: 10, status: '' })}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#e0e0e0',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            Clear
          </button>
        </div>
      </div>

      {/* Results */}
      {isLoading ? (
        <p>Loading drafts...</p>
      ) : data && data.drafts.length > 0 ? (
        <>
          <p style={{ color: '#666', marginBottom: '1rem' }}>
            Showing {data.drafts.length} of {data.total} drafts
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {data.drafts.map(draft => (
              <DraftCard
                key={draft.id}
                draft={draft}
                onOpen={() => handleOpenDraft(draft)}
                onDelete={() => handleDelete(draft.id)}
              />
            ))}
          </div>

          {/* Pagination */}
          {(data.page > 1 || data.has_next) && (
            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', marginTop: '2rem' }}>
              <button
                disabled={data.page === 1}
                onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
                style={{
                  padding: '0.5rem 1rem',
                  backgroundColor: data.page === 1 ? '#e0e0e0' : '#4CAF50',
                  color: data.page === 1 ? '#666' : 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: data.page === 1 ? 'not-allowed' : 'pointer',
                }}
              >
                Previous
              </button>
              <span style={{ padding: '0.5rem', alignSelf: 'center' }}>Page {data.page}</span>
              <button
                disabled={!data.has_next}
                onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
                style={{
                  padding: '0.5rem 1rem',
                  backgroundColor: !data.has_next ? '#e0e0e0' : '#4CAF50',
                  color: !data.has_next ? '#666' : 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: !data.has_next ? 'not-allowed' : 'pointer',
                }}
              >
                Next
              </button>
            </div>
          )}
        </>
      ) : (
        <div
          style={{
            padding: '3rem',
            textAlign: 'center',
            backgroundColor: '#f9f9f9',
            borderRadius: '8px',
          }}
        >
          <p style={{ color: '#666', marginBottom: '1rem' }}>No drafts found.</p>
          <p style={{ color: '#999' }}>
            Select resources from the Resources page to create your first draft.
          </p>
        </div>
      )}
    </div>
  )
}

function DraftCard({
  draft,
  onOpen,
  onDelete,
}: {
  draft: Draft
  onOpen: () => void
  onDelete: () => void
}) {
  const isFinalized = draft.status === 'finalized'

  return (
    <div
      style={{
        padding: '1.5rem',
        backgroundColor: 'white',
        border: '1px solid #ddd',
        borderRadius: '8px',
        cursor: 'pointer',
        transition: 'box-shadow 0.2s',
      }}
      onClick={onOpen}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
        <div style={{ flex: 1 }}>
          <h3 style={{ margin: '0 0 0.5rem 0' }}>{draft.title}</h3>

          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.5rem' }}>
            <span
              style={{
                padding: '0.2rem 0.5rem',
                backgroundColor: isFinalized ? '#4CAF50' : '#FF9800',
                color: 'white',
                borderRadius: '4px',
                fontSize: '0.75rem',
              }}
            >
              {draft.status}
            </span>
            <span
              style={{
                padding: '0.2rem 0.5rem',
                backgroundColor: '#e0e0e0',
                borderRadius: '4px',
                fontSize: '0.75rem',
              }}
            >
              v{draft.version}
            </span>
            <span
              style={{
                padding: '0.2rem 0.5rem',
                backgroundColor: '#e0e0e0',
                borderRadius: '4px',
                fontSize: '0.75rem',
              }}
            >
              {draft.word_count} words
            </span>
            <span
              style={{
                padding: '0.2rem 0.5rem',
                backgroundColor: '#e0e0e0',
                borderRadius: '4px',
                fontSize: '0.75rem',
              }}
            >
              {draft.resources.length} sources
            </span>
          </div>

          {draft.topic && (
            <p style={{ margin: '0.5rem 0', color: '#666', fontSize: '0.9rem' }}>
              <strong>Topic:</strong> {draft.topic}
              {draft.angle && <> &bull; <strong>Angle:</strong> {draft.angle}</>}
            </p>
          )}

          <p style={{ margin: '0.5rem 0', color: '#555', fontSize: '0.9rem', lineHeight: '1.5' }}>
            {draft.body.slice(0, 200)}...
          </p>

          <div style={{ fontSize: '0.8rem', color: '#999' }}>
            Updated: {new Date(draft.updated_at).toLocaleString()}
          </div>
        </div>

        <div style={{ display: 'flex', gap: '0.5rem' }} onClick={e => e.stopPropagation()}>
          <button
            onClick={onOpen}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#2196F3',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            Edit
          </button>
          <button
            onClick={onDelete}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#f44336',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  )
}
