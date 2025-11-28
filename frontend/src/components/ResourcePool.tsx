/**
 * ResourcePool component for displaying curated resources with filters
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

interface ResourcePoolProps {
  onSelectResource?: (resource: Resource) => void
  selectable?: boolean
  selectedIds?: string[]
  compact?: boolean
}

export function ResourcePool({
  onSelectResource,
  selectable = false,
  selectedIds = [],
  compact = false,
}: ResourcePoolProps) {
  const queryClient = useQueryClient()
  const [filters, setFilters] = useState({
    page: 1,
    page_size: compact ? 10 : 20,
    status: '',
    min_score: '',
    search: '',
  })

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

  const handleSelect = (resource: Resource) => {
    if (onSelectResource) {
      onSelectResource(resource)
    }
  }

  return (
    <div>
      {/* Filters */}
      <div
        style={{
          padding: '1rem',
          backgroundColor: '#f5f5f5',
          borderRadius: '8px',
          marginBottom: '1rem',
        }}
      >
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <div style={{ flex: '1', minWidth: '150px' }}>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontSize: '0.85rem' }}>
              Status
            </label>
            <select
              value={filters.status}
              onChange={e => setFilters({ ...filters, status: e.target.value, page: 1 })}
              style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
            >
              <option value="">All</option>
              <option value="new">New</option>
              <option value="curated">Curated</option>
              <option value="selected">Selected</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>

          <div style={{ flex: '1', minWidth: '150px' }}>
            <label style={{ display: 'block', marginBottom: '0.25rem', fontSize: '0.85rem' }}>
              Min Score
            </label>
            <input
              type="number"
              min="0"
              max="100"
              value={filters.min_score}
              onChange={e => setFilters({ ...filters, min_score: e.target.value, page: 1 })}
              placeholder="0-100"
              style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              onClick={() => setFilters({ page: 1, page_size: compact ? 10 : 20, status: '', min_score: '', search: '' })}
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
      </div>

      {/* Results */}
      {isLoading ? (
        <div style={{ textAlign: 'center', padding: '2rem' }}>
          <p>Loading resources...</p>
        </div>
      ) : data && data.resources.length > 0 ? (
        <>
          <div style={{ color: '#666', marginBottom: '0.5rem', fontSize: '0.85rem' }}>
            Showing {data.resources.length} of {data.total} resources
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {data.resources.map(resource => (
              <ResourcePoolItem
                key={resource.id}
                resource={resource}
                onStatusChange={handleStatusChange}
                onSelect={selectable ? handleSelect : undefined}
                isSelected={selectedIds.includes(resource.id)}
                compact={compact}
              />
            ))}
          </div>

          {/* Pagination */}
          {(data.page > 1 || data.has_next) && (
            <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'center', marginTop: '1rem' }}>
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
                Prev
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
            padding: '2rem',
            textAlign: 'center',
            backgroundColor: '#f9f9f9',
            borderRadius: '8px',
          }}
        >
          <p style={{ color: '#666', margin: 0 }}>No resources found.</p>
        </div>
      )}
    </div>
  )
}

function ResourcePoolItem({
  resource,
  onStatusChange,
  onSelect,
  isSelected,
  compact,
}: {
  resource: Resource
  onStatusChange: (id: string, status: string) => void
  onSelect?: (resource: Resource) => void
  isSelected: boolean
  compact: boolean
}) {
  return (
    <div
      onClick={() => onSelect?.(resource)}
      style={{
        padding: compact ? '0.75rem' : '1rem',
        backgroundColor: isSelected ? '#e3f2fd' : 'white',
        border: `1px solid ${isSelected ? '#2196F3' : '#ddd'}`,
        borderRadius: '6px',
        cursor: onSelect ? 'pointer' : 'default',
        transition: 'all 0.2s',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', gap: '1rem' }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <h4 style={{ margin: '0 0 0.25rem 0', fontSize: compact ? '0.95rem' : '1rem' }}>
            <a
              href={resource.url}
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: '#2196F3', textDecoration: 'none' }}
              onClick={e => e.stopPropagation()}
            >
              {resource.title}
            </a>
          </h4>

          {resource.ai_summary && !compact && (
            <p style={{ margin: '0.5rem 0', color: '#555', fontSize: '0.9rem', lineHeight: '1.5' }}>
              {resource.ai_summary}
            </p>
          )}

          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
            {resource.relevance_score !== null && (
              <span
                style={{
                  padding: '0.2rem 0.5rem',
                  backgroundColor:
                    resource.relevance_score >= 70
                      ? '#4CAF50'
                      : resource.relevance_score >= 40
                        ? '#FFC107'
                        : '#f44336',
                  color: 'white',
                  borderRadius: '10px',
                  fontSize: '0.75rem',
                  fontWeight: 'bold',
                }}
              >
                {resource.relevance_score.toFixed(0)}
              </span>
            )}

            {resource.topic_tags.slice(0, 3).map(tag => (
              <span
                key={tag}
                style={{
                  padding: '0.2rem 0.5rem',
                  backgroundColor: '#e0e0e0',
                  borderRadius: '4px',
                  fontSize: '0.75rem',
                }}
              >
                {tag}
              </span>
            ))}

            <span style={{ fontSize: '0.75rem', color: '#999' }}>
              {new Date(resource.collected_at).toLocaleDateString()}
            </span>
          </div>
        </div>

        {!onSelect && (
          <select
            value={resource.status}
            onChange={e => {
              e.stopPropagation()
              onStatusChange(resource.id, e.target.value)
            }}
            style={{
              padding: '0.25rem 0.5rem',
              borderRadius: '4px',
              border: '1px solid #ddd',
              fontSize: '0.85rem',
            }}
            onClick={e => e.stopPropagation()}
          >
            <option value="new">New</option>
            <option value="curated">Curated</option>
            <option value="selected">Selected</option>
            <option value="rejected">Rejected</option>
          </select>
        )}

        {onSelect && (
          <input
            type="checkbox"
            checked={isSelected}
            onChange={() => onSelect(resource)}
            onClick={e => e.stopPropagation()}
            style={{ width: '18px', height: '18px' }}
          />
        )}
      </div>
    </div>
  )
}
