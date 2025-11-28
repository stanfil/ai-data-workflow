/**
 * Resources browsing and curation page
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { resourceApi } from '../services/api'

interface Resource {
  id: string
  title: string
  url: string
  content: string
  ai_summary: string | null
  relevance_score: number | null
  topic_tags: string[]
  status: string
  is_duplicate: boolean
  author: string | null
  published_at: string | null
  collected_at: string
}

interface ResourceListResponse {
  resources: Resource[]
  total: number
  page: number
  page_size: number
  has_next: boolean
}

export function ResourcesPage() {
  const queryClient = useQueryClient()
  const [filters, setFilters] = useState({
    page: 1,
    page_size: 20,
    status: '',
    min_score: '',
  })
  const [selectedResources, setSelectedResources] = useState<Set<string>>(new Set())

  // Fetch resources
  const { data, isLoading } = useQuery<ResourceListResponse>({
    queryKey: ['resources', filters],
    queryFn: () =>
      resourceApi.list({
        page: filters.page,
        page_size: filters.page_size,
        status: filters.status || undefined,
        min_score: filters.min_score ? parseFloat(filters.min_score) : undefined,
      }),
  })

  // Update status mutation
  const updateStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      resourceApi.updateStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
    },
  })

  const handleStatusChange = async (id: string, status: string) => {
    await updateStatusMutation.mutateAsync({ id, status })
  }

  // Handle resource selection
  const handleToggleResource = (id: string) => {
    setSelectedResources(prev => {
      const newSet = new Set(prev)
      if (newSet.has(id)) {
        newSet.delete(id)
      } else {
        newSet.add(id)
      }
      return newSet
    })
  }

  // Handle select all/none
  const handleSelectAll = () => {
    if (data && data.resources.length > 0) {
      const allIds = new Set(data.resources.map(r => r.id))
      setSelectedResources(allIds)
    }
  }

  const handleSelectNone = () => {
    setSelectedResources(new Set())
  }

  // Generate draft from selected resources
  const generateDraftMutation = useMutation({
    mutationFn: async (resourceIds: string[]) => {
      const response = await fetch('http://localhost:8000/api/v1/drafts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          resource_ids: resourceIds,
          topic: 'Selected Resources Summary',
          angle: 'Comprehensive overview and analysis',
        }),
      })
      if (!response.ok) {
        throw new Error('Failed to generate draft')
      }
      return response.json()
    },
    onSuccess: (data) => {
      // Navigate to drafts page or show the new draft
      window.location.href = `/drafts/${data.id}`
    },
  })

  const handleGenerateDraft = () => {
    if (selectedResources.size === 0) {
      alert('请至少选择一个资源')
      return
    }
    if (selectedResources.size > 10) {
      alert('最多只能选择 10 个资源')
      return
    }
    generateDraftMutation.mutate(Array.from(selectedResources))
  }

  return (
    <div style={{ padding: '2rem', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h1 style={{ margin: 0 }}>Resources</h1>

        {/* Bulk Actions */}
        {selectedResources.size > 0 && (
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
            <span style={{ color: '#666' }}>
              已选择 {selectedResources.size} 个资源
            </span>
            <button
              onClick={handleSelectNone}
              style={{
                padding: '0.5rem 1rem',
                backgroundColor: '#f5f5f5',
                border: '1px solid #ddd',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              清除选择
            </button>
            <button
              onClick={handleGenerateDraft}
              disabled={generateDraftMutation.isPending}
              style={{
                padding: '0.5rem 1.5rem',
                backgroundColor: '#4CAF50',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: generateDraftMutation.isPending ? 'not-allowed' : 'pointer',
                fontWeight: 'bold',
              }}
            >
              {generateDraftMutation.isPending ? '生成中...' : '生成草稿'}
            </button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div
        style={{
          padding: '1.5rem',
          backgroundColor: '#f5f5f5',
          borderRadius: '8px',
          marginBottom: '2rem',
        }}
      >
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
              Status
            </label>
            <select
              value={filters.status}
              onChange={e => setFilters({ ...filters, status: e.target.value, page: 1 })}
              style={{ width: '100%', padding: '0.5rem' }}
            >
              <option value="">All</option>
              <option value="new">New</option>
              <option value="curated">Curated</option>
              <option value="selected">Selected</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
              Min Score
            </label>
            <input
              type="number"
              min="0"
              max="100"
              value={filters.min_score}
              onChange={e => setFilters({ ...filters, min_score: e.target.value, page: 1 })}
              placeholder="0-100"
              style={{ width: '100%', padding: '0.5rem' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              onClick={() => setFilters({ page: 1, page_size: 20, status: '', min_score: '' })}
              style={{
                padding: '0.5rem 1rem',
                backgroundColor: '#ccc',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              Clear Filters
            </button>
          </div>
        </div>
      </div>

      {/* Results */}
      {isLoading ? (
        <p>Loading resources...</p>
      ) : data && data.resources.length > 0 ? (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <p style={{ color: '#666', margin: 0 }}>
              Showing {data.resources.length} of {data.total} resources
            </p>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                onClick={handleSelectAll}
                style={{
                  padding: '0.25rem 0.75rem',
                  fontSize: '0.9rem',
                  backgroundColor: '#f5f5f5',
                  border: '1px solid #ddd',
                  borderRadius: '4px',
                  cursor: 'pointer',
                }}
              >
                全选当前页
              </button>
              {selectedResources.size > 0 && (
                <button
                  onClick={handleSelectNone}
                  style={{
                    padding: '0.25rem 0.75rem',
                    fontSize: '0.9rem',
                    backgroundColor: '#f5f5f5',
                    border: '1px solid #ddd',
                    borderRadius: '4px',
                    cursor: 'pointer',
                  }}
                >
                  清除选择
                </button>
              )}
            </div>
          </div>

          <div style={{ display: 'grid', gap: '1.5rem' }}>
            {data.resources.map(resource => (
              <ResourceCard
                key={resource.id}
                resource={resource}
                onStatusChange={handleStatusChange}
                isSelected={selectedResources.has(resource.id)}
                onToggleSelect={handleToggleResource}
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
                  backgroundColor: data.page === 1 ? '#ccc' : '#4CAF50',
                  color: 'white',
                  border: 'none',
                  borderRadius: '4px',
                  cursor: data.page === 1 ? 'not-allowed' : 'pointer',
                }}
              >
                Previous
              </button>
              <span style={{ padding: '0.5rem 1rem', alignSelf: 'center' }}>
                Page {data.page}
              </span>
              <button
                disabled={!data.has_next}
                onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
                style={{
                  padding: '0.5rem 1rem',
                  backgroundColor: !data.has_next ? '#ccc' : '#4CAF50',
                  color: 'white',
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
          <p style={{ color: '#666' }}>No resources found.</p>
          <p style={{ color: '#999', marginTop: '0.5rem' }}>
            Try adjusting your filters or add some content sources.
          </p>
        </div>
      )}
    </div>
  )
}

function ResourceCard({
  resource,
  onStatusChange,
  isSelected,
  onToggleSelect,
}: {
  resource: Resource
  onStatusChange: (id: string, status: string) => void
  isSelected: boolean
  onToggleSelect: (id: string) => void
}) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div
      style={{
        padding: '1.5rem',
        backgroundColor: 'white',
        border: isSelected ? '2px solid #4CAF50' : '1px solid #ddd',
        borderRadius: '8px',
        position: 'relative',
      }}
    >
      {/* Checkbox */}
      <div style={{ position: 'absolute', top: '1rem', left: '1rem' }}>
        <input
          type="checkbox"
          checked={isSelected}
          onChange={() => onToggleSelect(resource.id)}
          style={{
            width: '20px',
            height: '20px',
            cursor: 'pointer',
          }}
        />
      </div>

      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginLeft: '2.5rem' }}>
        <div style={{ flex: 1 }}>
          <h3 style={{ margin: '0 0 0.5rem 0' }}>
            <a
              href={resource.url}
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: '#2196F3' }}
            >
              {resource.title}
            </a>
          </h3>

          {resource.relevance_score !== null && (
            <div style={{ marginBottom: '0.5rem' }}>
              <span style={{ fontWeight: 'bold', marginRight: '0.5rem' }}>Relevance:</span>
              <span
                style={{
                  padding: '0.25rem 0.75rem',
                  backgroundColor:
                    resource.relevance_score >= 70
                      ? '#4CAF50'
                      : resource.relevance_score >= 40
                        ? '#FFC107'
                        : '#f44336',
                  color: 'white',
                  borderRadius: '12px',
                  fontSize: '0.9rem',
                }}
              >
                {resource.relevance_score.toFixed(0)}/100
              </span>
            </div>
          )}

          {resource.topic_tags.length > 0 && (
            <div style={{ marginBottom: '0.5rem' }}>
              {resource.topic_tags.map(tag => (
                <span
                  key={tag}
                  style={{
                    display: 'inline-block',
                    padding: '0.25rem 0.5rem',
                    backgroundColor: '#e0e0e0',
                    borderRadius: '4px',
                    fontSize: '0.85rem',
                    marginRight: '0.5rem',
                  }}
                >
                  {tag}
                </span>
              ))}
            </div>
          )}
        </div>

        <div>
          <select
            value={resource.status}
            onChange={e => onStatusChange(resource.id, e.target.value)}
            style={{
              padding: '0.5rem',
              borderRadius: '4px',
              border: '1px solid #ddd',
            }}
          >
            <option value="new">New</option>
            <option value="curated">Curated</option>
            <option value="selected">Selected</option>
            <option value="rejected">Rejected</option>
            <option value="archived">Archived</option>
          </select>
        </div>
      </div>

      {/* Summary */}
      {resource.ai_summary && (
        <div style={{ margin: '1rem 0', padding: '1rem', backgroundColor: '#f9f9f9', borderRadius: '4px' }}>
          <strong>AI Summary:</strong>
          <p style={{ margin: '0.5rem 0 0 0', lineHeight: '1.6' }}>{resource.ai_summary}</p>
        </div>
      )}

      {/* Metadata */}
      <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '1rem' }}>
        {resource.author && <span style={{ marginRight: '1rem' }}>By {resource.author}</span>}
        {resource.published_at && (
          <span style={{ marginRight: '1rem' }}>
            Published: {new Date(resource.published_at).toLocaleDateString()}
          </span>
        )}
        <span>Collected: {new Date(resource.collected_at).toLocaleString()}</span>
      </div>

      {/* Content preview */}
      <div style={{ marginTop: '1rem' }}>
        <button
          onClick={() => setExpanded(!expanded)}
          style={{
            padding: '0.25rem 0.5rem',
            backgroundColor: 'transparent',
            border: '1px solid #ddd',
            borderRadius: '4px',
            cursor: 'pointer',
          }}
        >
          {expanded ? 'Hide' : 'Show'} Full Content
        </button>

        {expanded && (
          <div
            style={{
              marginTop: '1rem',
              padding: '1rem',
              backgroundColor: '#f9f9f9',
              borderRadius: '4px',
              maxHeight: '300px',
              overflow: 'auto',
            }}
          >
            {resource.content}
          </div>
        )}
      </div>
    </div>
  )
}
