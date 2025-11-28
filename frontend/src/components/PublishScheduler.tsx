/**
 * PublishScheduler component for scheduling and managing platform publishing
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { publishingApi } from '../services/api'

interface PublishedPost {
  id: string
  platform_content_id: string
  scheduled_at: string | null
  published_at: string | null
  status: string
  retry_count: number
  last_error: string | null
  platform_post_id: string | null
  platform_post_url: string | null
  engagement_metrics: Record<string, number> | null
  created_at: string
  updated_at: string
}

interface PublishSchedulerProps {
  platformContentId: string
  platformType: string
  onScheduled?: () => void
}

const STATUS_COLORS: Record<string, { bg: string; text: string }> = {
  scheduled: { bg: '#e3f2fd', text: '#1565c0' },
  publishing: { bg: '#fff3e0', text: '#ef6c00' },
  published: { bg: '#e8f5e9', text: '#2e7d32' },
  failed: { bg: '#ffebee', text: '#c62828' },
  cancelled: { bg: '#f5f5f5', text: '#616161' },
}

export function PublishScheduler({
  platformContentId,
  platformType,
  onScheduled,
}: PublishSchedulerProps) {
  const queryClient = useQueryClient()
  const [scheduledDate, setScheduledDate] = useState('')
  const [scheduledTime, setScheduledTime] = useState('')

  // Fetch published posts for this content
  const { data: posts, isLoading } = useQuery<PublishedPost[]>({
    queryKey: ['publishedPosts', platformContentId],
    queryFn: () => publishingApi.list({ platform_content_id: platformContentId }),
  })

  // Schedule mutation
  const scheduleMutation = useMutation({
    mutationFn: (scheduledAt: string | undefined) =>
      publishingApi.schedule(platformContentId, scheduledAt),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['publishedPosts', platformContentId] })
      setScheduledDate('')
      setScheduledTime('')
      onScheduled?.()
    },
  })

  // Cancel mutation
  const cancelMutation = useMutation({
    mutationFn: (postId: string) => publishingApi.cancel(postId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['publishedPosts', platformContentId] })
    },
  })

  // Publish now mutation
  const publishNowMutation = useMutation({
    mutationFn: (postId: string) => publishingApi.publishNow(postId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['publishedPosts', platformContentId] })
    },
  })

  const handleSchedule = async (immediate: boolean) => {
    let scheduledAt: string | undefined
    if (!immediate && scheduledDate && scheduledTime) {
      scheduledAt = new Date(`${scheduledDate}T${scheduledTime}`).toISOString()
    }
    await scheduleMutation.mutateAsync(scheduledAt)
  }

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleString()
  }

  const isLoading_ = scheduleMutation.isPending || cancelMutation.isPending || publishNowMutation.isPending

  return (
    <div style={{ border: '1px solid #ddd', borderRadius: '8px', padding: '1rem' }}>
      <h4 style={{ margin: '0 0 1rem 0' }}>Publishing for {platformType}</h4>

      {/* Schedule form */}
      <div style={{ marginBottom: '1rem', padding: '1rem', backgroundColor: '#f9f9f9', borderRadius: '4px' }}>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', marginBottom: '0.25rem' }}>
              Date
            </label>
            <input
              type="date"
              value={scheduledDate}
              onChange={e => setScheduledDate(e.target.value)}
              min={new Date().toISOString().split('T')[0]}
              style={{ padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
            />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', marginBottom: '0.25rem' }}>
              Time
            </label>
            <input
              type="time"
              value={scheduledTime}
              onChange={e => setScheduledTime(e.target.value)}
              style={{ padding: '0.5rem', borderRadius: '4px', border: '1px solid #ddd' }}
            />
          </div>
          <button
            onClick={() => handleSchedule(false)}
            disabled={isLoading_ || !scheduledDate || !scheduledTime}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#2196F3',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: isLoading_ || !scheduledDate || !scheduledTime ? 'not-allowed' : 'pointer',
            }}
          >
            Schedule
          </button>
          <button
            onClick={() => handleSchedule(true)}
            disabled={isLoading_}
            style={{
              padding: '0.5rem 1rem',
              backgroundColor: '#4CAF50',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: isLoading_ ? 'not-allowed' : 'pointer',
            }}
          >
            Publish Now
          </button>
        </div>
      </div>

      {/* Published posts list */}
      {isLoading ? (
        <p>Loading...</p>
      ) : posts && posts.length > 0 ? (
        <div>
          <h5 style={{ margin: '0 0 0.5rem 0' }}>Publishing History</h5>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {posts.map(post => {
              const statusColor = STATUS_COLORS[post.status] || STATUS_COLORS.cancelled
              return (
                <div
                  key={post.id}
                  style={{
                    padding: '0.75rem',
                    border: '1px solid #e0e0e0',
                    borderRadius: '4px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: '0.5rem',
                  }}
                >
                  <div>
                    <span
                      style={{
                        padding: '0.25rem 0.5rem',
                        backgroundColor: statusColor.bg,
                        color: statusColor.text,
                        borderRadius: '4px',
                        fontSize: '0.85rem',
                        fontWeight: 'bold',
                      }}
                    >
                      {post.status}
                    </span>
                    <span style={{ marginLeft: '0.5rem', fontSize: '0.85rem', color: '#666' }}>
                      {post.scheduled_at
                        ? `Scheduled: ${formatDate(post.scheduled_at)}`
                        : post.published_at
                          ? `Published: ${formatDate(post.published_at)}`
                          : `Created: ${formatDate(post.created_at)}`}
                    </span>
                  </div>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    {post.status === 'scheduled' && (
                      <>
                        <button
                          onClick={() => publishNowMutation.mutate(post.id)}
                          disabled={isLoading_}
                          style={{
                            padding: '0.25rem 0.5rem',
                            backgroundColor: '#4CAF50',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            fontSize: '0.85rem',
                            cursor: 'pointer',
                          }}
                        >
                          Publish Now
                        </button>
                        <button
                          onClick={() => cancelMutation.mutate(post.id)}
                          disabled={isLoading_}
                          style={{
                            padding: '0.25rem 0.5rem',
                            backgroundColor: '#f44336',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            fontSize: '0.85rem',
                            cursor: 'pointer',
                          }}
                        >
                          Cancel
                        </button>
                      </>
                    )}
                    {post.status === 'published' && post.platform_post_url && (
                      <a
                        href={post.platform_post_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{
                          padding: '0.25rem 0.5rem',
                          backgroundColor: '#e0e0e0',
                          color: '#333',
                          textDecoration: 'none',
                          borderRadius: '4px',
                          fontSize: '0.85rem',
                        }}
                      >
                        View Post
                      </a>
                    )}
                    {post.status === 'failed' && (
                      <span style={{ fontSize: '0.85rem', color: '#c62828' }}>
                        {post.last_error}
                      </span>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      ) : (
        <p style={{ color: '#666', fontSize: '0.9rem' }}>No publishing history yet.</p>
      )}
    </div>
  )
}
