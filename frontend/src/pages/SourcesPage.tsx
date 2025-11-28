/**
 * Content Sources management page
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { sourceApi } from '../services/api'

interface ContentSource {
  id: string
  source_type: string
  url_or_keyword: string
  display_name: string
  status: string
  last_fetched_at: string | null
  created_at: string
}

export function SourcesPage() {
  const queryClient = useQueryClient()
  const [showCreateForm, setShowCreateForm] = useState(false)

  // Fetch sources
  const { data: sources, isLoading } = useQuery<ContentSource[]>({
    queryKey: ['sources'],
    queryFn: sourceApi.list,
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: sourceApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
    },
  })

  // Trigger collection mutation
  const collectMutation = useMutation({
    mutationFn: sourceApi.triggerCollection,
    onSuccess: () => {
      alert('Collection started! Resources will be fetched in the background.')
    },
  })

  const handleDelete = async (id: string, name: string) => {
    if (confirm(`Delete source "${name}"?`)) {
      await deleteMutation.mutateAsync(id)
    }
  }

  const handleCollect = async (id: string) => {
    await collectMutation.mutateAsync(id)
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '2rem' }}>
        <h1>Content Sources</h1>
        <button
          onClick={() => setShowCreateForm(true)}
          style={{
            padding: '0.75rem 1.5rem',
            backgroundColor: '#4CAF50',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            fontSize: '1rem',
          }}
        >
          + Add Source
        </button>
      </div>

      {showCreateForm && <CreateSourceForm onClose={() => setShowCreateForm(false)} />}

      {isLoading ? (
        <p>Loading sources...</p>
      ) : sources && sources.length > 0 ? (
        <div style={{ display: 'grid', gap: '1rem' }}>
          {sources.map(source => (
            <SourceCard
              key={source.id}
              source={source}
              onDelete={handleDelete}
              onCollect={handleCollect}
            />
          ))}
        </div>
      ) : (
        <div
          style={{
            padding: '3rem',
            textAlign: 'center',
            backgroundColor: '#f9f9f9',
            borderRadius: '8px',
          }}
        >
          <p style={{ color: '#666', marginBottom: '1rem' }}>No content sources yet.</p>
          <p style={{ color: '#999' }}>
            Add an RSS feed or web page to start collecting content!
          </p>
        </div>
      )}
    </div>
  )
}

function SourceCard({
  source,
  onDelete,
  onCollect,
}: {
  source: ContentSource
  onDelete: (id: string, name: string) => void
  onCollect: (id: string) => void
}) {
  return (
    <div
      style={{
        padding: '1.5rem',
        backgroundColor: 'white',
        border: '1px solid #ddd',
        borderRadius: '8px',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start' }}>
        <div style={{ flex: 1 }}>
          <h3 style={{ margin: '0 0 0.5rem 0' }}>{source.display_name}</h3>
          <p style={{ color: '#666', fontSize: '0.9rem', margin: '0.25rem 0' }}>
            <strong>Type:</strong> {source.source_type}
          </p>
          <p
            style={{
              color: '#666',
              fontSize: '0.9rem',
              margin: '0.25rem 0',
              wordBreak: 'break-all',
            }}
          >
            <strong>URL:</strong> {source.url_or_keyword}
          </p>
          <p style={{ color: '#666', fontSize: '0.9rem', margin: '0.25rem 0' }}>
            <strong>Status:</strong>{' '}
            <span
              style={{
                color: source.status === 'active' ? '#4CAF50' : '#999',
                fontWeight: 'bold',
              }}
            >
              {source.status}
            </span>
          </p>
          {source.last_fetched_at && (
            <p style={{ color: '#999', fontSize: '0.85rem', margin: '0.5rem 0 0 0' }}>
              Last fetched: {new Date(source.last_fetched_at).toLocaleString()}
            </p>
          )}
        </div>

        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button
            onClick={() => onCollect(source.id)}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#2196F3',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            Collect Now
          </button>
          <button
            onClick={() => onDelete(source.id, source.display_name)}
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

function CreateSourceForm({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient()
  const [formData, setFormData] = useState({
    source_type: 'rss_feed',
    url_or_keyword: '',
    display_name: '',
    fetch_frequency_minutes: 60,
  })

  const createMutation = useMutation({
    mutationFn: sourceApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
      onClose()
    },
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    await createMutation.mutateAsync(formData)
  }

  return (
    <div
      style={{
        padding: '2rem',
        backgroundColor: 'white',
        border: '2px solid #4CAF50',
        borderRadius: '8px',
        marginBottom: '2rem',
      }}
    >
      <h2 style={{ marginTop: 0 }}>Add New Source</h2>
      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
            Source Type
          </label>
          <select
            value={formData.source_type}
            onChange={e => setFormData({ ...formData, source_type: e.target.value })}
            style={{ width: '100%', padding: '0.5rem', fontSize: '1rem' }}
          >
            <option value="rss_feed">RSS Feed</option>
            <option value="web_page">Web Page</option>
          </select>
        </div>

        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
            Display Name
          </label>
          <input
            type="text"
            required
            value={formData.display_name}
            onChange={e => setFormData({ ...formData, display_name: e.target.value })}
            placeholder="e.g., Hacker News, TechCrunch"
            style={{ width: '100%', padding: '0.5rem', fontSize: '1rem' }}
          />
        </div>

        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
            URL
          </label>
          <input
            type="url"
            required
            value={formData.url_or_keyword}
            onChange={e => setFormData({ ...formData, url_or_keyword: e.target.value })}
            placeholder="https://..."
            style={{ width: '100%', padding: '0.5rem', fontSize: '1rem' }}
          />
        </div>

        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
          <button
            type="button"
            onClick={onClose}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: '#ccc',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
            }}
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={createMutation.isPending}
            style={{
              padding: '0.75rem 1.5rem',
              backgroundColor: '#4CAF50',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: createMutation.isPending ? 'not-allowed' : 'pointer',
            }}
          >
            {createMutation.isPending ? 'Creating...' : 'Create Source'}
          </button>
        </div>
      </form>
    </div>
  )
}
