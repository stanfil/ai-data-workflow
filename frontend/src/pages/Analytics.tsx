/**
 * Analytics page for engagement metrics and cost tracking
 */

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { analyticsApi, publishingApi } from '../services/api'

interface EngagementSummary {
  total_views: number
  total_likes: number
  total_comments: number
  total_shares: number
  total_saves: number
  posts_with_metrics: number
}

interface PlatformEngagement {
  platform: string
  posts_count: number
  total_views: number
  total_likes: number
  total_comments: number
  avg_engagement_rate: number
}

interface CostSummary {
  total_cost: number
  total_tokens: number
  operations_count: number
  cost_by_operation: Record<string, number>
  cost_by_model: Record<string, number>
}

interface PublishingStats {
  total_scheduled: number
  total_published: number
  total_failed: number
  posts_by_status: Record<string, number>
}

const PLATFORM_LABELS: Record<string, string> = {
  twitter: 'Twitter',
  youtube: 'YouTube',
  xiaohongshu: '小红书',
  douyin: '抖音',
  wechat: '微信',
}

export function AnalyticsPage() {
  const [dateRange, setDateRange] = useState(30)

  const { data: engagement } = useQuery<EngagementSummary>({
    queryKey: ['analytics', 'engagement', dateRange],
    queryFn: () => analyticsApi.getEngagement(dateRange),
  })

  const { data: platformEngagement } = useQuery<PlatformEngagement[]>({
    queryKey: ['analytics', 'engagement-by-platform', dateRange],
    queryFn: () => analyticsApi.getEngagementByPlatform(dateRange),
  })

  const { data: costs } = useQuery<CostSummary>({
    queryKey: ['analytics', 'costs', dateRange],
    queryFn: () => analyticsApi.getCosts(dateRange),
  })

  const { data: publishingStats } = useQuery<PublishingStats>({
    queryKey: ['publishing', 'stats'],
    queryFn: () => publishingApi.getStats(),
  })

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h1 style={{ margin: 0 }}>Analytics</h1>
        <select
          value={dateRange}
          onChange={e => setDateRange(Number(e.target.value))}
          style={{
            padding: '0.5rem 1rem',
            borderRadius: '4px',
            border: '1px solid #ddd',
            fontSize: '1rem',
          }}
        >
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
          <option value={365}>Last year</option>
        </select>
      </div>

      {/* Publishing Stats */}
      <section style={{ marginBottom: '2rem' }}>
        <h2>Publishing Overview</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
          <StatCard
            title="Scheduled"
            value={publishingStats?.total_scheduled ?? 0}
            color="#2196F3"
          />
          <StatCard
            title="Published"
            value={publishingStats?.total_published ?? 0}
            color="#4CAF50"
          />
          <StatCard
            title="Failed"
            value={publishingStats?.total_failed ?? 0}
            color="#f44336"
          />
        </div>
      </section>

      {/* Engagement Summary */}
      <section style={{ marginBottom: '2rem' }}>
        <h2>Engagement Summary</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '1rem' }}>
          <StatCard
            title="Views"
            value={engagement?.total_views ?? 0}
            color="#9C27B0"
          />
          <StatCard
            title="Likes"
            value={engagement?.total_likes ?? 0}
            color="#E91E63"
          />
          <StatCard
            title="Comments"
            value={engagement?.total_comments ?? 0}
            color="#00BCD4"
          />
          <StatCard
            title="Shares"
            value={engagement?.total_shares ?? 0}
            color="#FF9800"
          />
          <StatCard
            title="Saves"
            value={engagement?.total_saves ?? 0}
            color="#607D8B"
          />
          <StatCard
            title="Posts Tracked"
            value={engagement?.posts_with_metrics ?? 0}
            color="#795548"
          />
        </div>
      </section>

      {/* Platform Breakdown */}
      <section style={{ marginBottom: '2rem' }}>
        <h2>Engagement by Platform</h2>
        {platformEngagement && platformEngagement.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: '#f5f5f5' }}>
                  <th style={{ padding: '1rem', textAlign: 'left', borderBottom: '2px solid #ddd' }}>Platform</th>
                  <th style={{ padding: '1rem', textAlign: 'right', borderBottom: '2px solid #ddd' }}>Posts</th>
                  <th style={{ padding: '1rem', textAlign: 'right', borderBottom: '2px solid #ddd' }}>Views</th>
                  <th style={{ padding: '1rem', textAlign: 'right', borderBottom: '2px solid #ddd' }}>Likes</th>
                  <th style={{ padding: '1rem', textAlign: 'right', borderBottom: '2px solid #ddd' }}>Comments</th>
                  <th style={{ padding: '1rem', textAlign: 'right', borderBottom: '2px solid #ddd' }}>Eng. Rate</th>
                </tr>
              </thead>
              <tbody>
                {platformEngagement.map(p => (
                  <tr key={p.platform}>
                    <td style={{ padding: '1rem', borderBottom: '1px solid #eee' }}>
                      {PLATFORM_LABELS[p.platform] || p.platform}
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', borderBottom: '1px solid #eee' }}>
                      {p.posts_count}
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', borderBottom: '1px solid #eee' }}>
                      {p.total_views.toLocaleString()}
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', borderBottom: '1px solid #eee' }}>
                      {p.total_likes.toLocaleString()}
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', borderBottom: '1px solid #eee' }}>
                      {p.total_comments.toLocaleString()}
                    </td>
                    <td style={{ padding: '1rem', textAlign: 'right', borderBottom: '1px solid #eee' }}>
                      {p.avg_engagement_rate.toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ color: '#666' }}>No platform engagement data yet.</p>
        )}
      </section>

      {/* Cost Summary */}
      <section style={{ marginBottom: '2rem' }}>
        <h2>AI Cost Summary</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '1rem' }}>
          <StatCard
            title="Total Cost"
            value={`$${(costs?.total_cost ?? 0).toFixed(4)}`}
            color="#4CAF50"
          />
          <StatCard
            title="Total Tokens"
            value={(costs?.total_tokens ?? 0).toLocaleString()}
            color="#2196F3"
          />
          <StatCard
            title="Operations"
            value={costs?.operations_count ?? 0}
            color="#FF9800"
          />
        </div>

        {costs && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
            {/* Cost by Operation */}
            <div style={{ padding: '1rem', border: '1px solid #ddd', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 1rem 0' }}>Cost by Operation</h3>
              {Object.entries(costs.cost_by_operation).length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {Object.entries(costs.cost_by_operation)
                    .sort((a, b) => b[1] - a[1])
                    .map(([op, cost]) => (
                      <div
                        key={op}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          padding: '0.5rem',
                          backgroundColor: '#f9f9f9',
                          borderRadius: '4px',
                        }}
                      >
                        <span>{op}</span>
                        <span style={{ fontWeight: 'bold' }}>${cost.toFixed(4)}</span>
                      </div>
                    ))}
                </div>
              ) : (
                <p style={{ color: '#666' }}>No operations recorded yet.</p>
              )}
            </div>

            {/* Cost by Model */}
            <div style={{ padding: '1rem', border: '1px solid #ddd', borderRadius: '8px' }}>
              <h3 style={{ margin: '0 0 1rem 0' }}>Cost by Model</h3>
              {Object.entries(costs.cost_by_model).length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {Object.entries(costs.cost_by_model)
                    .sort((a, b) => b[1] - a[1])
                    .map(([model, cost]) => (
                      <div
                        key={model}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          padding: '0.5rem',
                          backgroundColor: '#f9f9f9',
                          borderRadius: '4px',
                        }}
                      >
                        <span style={{ fontSize: '0.9rem' }}>{model}</span>
                        <span style={{ fontWeight: 'bold' }}>${cost.toFixed(4)}</span>
                      </div>
                    ))}
                </div>
              ) : (
                <p style={{ color: '#666' }}>No model usage recorded yet.</p>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  )
}

function StatCard({ title, value, color }: { title: string; value: number | string; color: string }) {
  return (
    <div
      style={{
        padding: '1.5rem',
        backgroundColor: 'white',
        border: '1px solid #ddd',
        borderRadius: '8px',
        borderLeft: `4px solid ${color}`,
      }}
    >
      <div style={{ fontSize: '0.85rem', color: '#666', marginBottom: '0.5rem' }}>{title}</div>
      <div style={{ fontSize: '1.75rem', fontWeight: 'bold', color }}>{value}</div>
    </div>
  )
}
