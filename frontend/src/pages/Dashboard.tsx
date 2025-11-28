/**
 * Dashboard page with resource pool overview and statistics
 */

import { useQuery } from '@tanstack/react-query'
import { ResourcePool } from '../components/ResourcePool'
import { sourceApi, resourceApi } from '../services/api'

interface StatsResponse {
  total_resources: number
  new_resources: number
  curated_resources: number
  selected_resources: number
  avg_relevance_score: number | null
}

export function Dashboard() {
  // Fetch sources count
  const { data: sourcesData } = useQuery({
    queryKey: ['sources'],
    queryFn: () => sourceApi.list(),
  })

  // Fetch resource stats
  const { data: statsData, isLoading: statsLoading } = useQuery<StatsResponse>({
    queryKey: ['resources', 'stats'],
    queryFn: async () => {
      // Get resources for stats calculation
      const [allRes, newRes, curatedRes, selectedRes] = await Promise.all([
        resourceApi.list({ page: 1, page_size: 1 }),
        resourceApi.list({ page: 1, page_size: 1, status: 'new' }),
        resourceApi.list({ page: 1, page_size: 1, status: 'curated' }),
        resourceApi.list({ page: 1, page_size: 1, status: 'selected' }),
      ])

      return {
        total_resources: allRes.total,
        new_resources: newRes.total,
        curated_resources: curatedRes.total,
        selected_resources: selectedRes.total,
        avg_relevance_score: null, // Would need backend endpoint
      }
    },
  })

  const activeSources = sourcesData?.sources?.filter((s: { status: string }) => s.status === 'active').length ?? 0
  const totalSources = sourcesData?.sources?.length ?? 0

  return (
    <div style={{ padding: '2rem', maxWidth: '1400px', margin: '0 auto' }}>
      <h1 style={{ marginBottom: '2rem' }}>Dashboard</h1>

      {/* Stats Cards */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '1rem',
          marginBottom: '2rem',
        }}
      >
        <StatCard
          title="Active Sources"
          value={activeSources}
          subtitle={`of ${totalSources} total`}
          color="#2196F3"
        />
        <StatCard
          title="Total Resources"
          value={statsData?.total_resources ?? 0}
          subtitle="collected items"
          color="#4CAF50"
          loading={statsLoading}
        />
        <StatCard
          title="New Resources"
          value={statsData?.new_resources ?? 0}
          subtitle="awaiting review"
          color="#FF9800"
          loading={statsLoading}
        />
        <StatCard
          title="Selected"
          value={statsData?.selected_resources ?? 0}
          subtitle="ready for drafts"
          color="#9C27B0"
          loading={statsLoading}
        />
      </div>

      {/* Quick Actions */}
      <div
        style={{
          display: 'flex',
          gap: '1rem',
          marginBottom: '2rem',
          flexWrap: 'wrap',
        }}
      >
        <a
          href="/sources"
          style={{
            padding: '0.75rem 1.5rem',
            backgroundColor: '#2196F3',
            color: 'white',
            textDecoration: 'none',
            borderRadius: '6px',
            fontWeight: 'bold',
          }}
        >
          + Add Source
        </a>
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
          Browse Resources
        </a>
      </div>

      {/* Resource Pool Preview */}
      <div
        style={{
          backgroundColor: 'white',
          borderRadius: '8px',
          border: '1px solid #ddd',
          padding: '1.5rem',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h2 style={{ margin: 0 }}>Recent Resources</h2>
          <a href="/resources" style={{ color: '#2196F3' }}>
            View All
          </a>
        </div>
        <ResourcePool compact />
      </div>
    </div>
  )
}

function StatCard({
  title,
  value,
  subtitle,
  color,
  loading = false,
}: {
  title: string
  value: number
  subtitle: string
  color: string
  loading?: boolean
}) {
  return (
    <div
      style={{
        padding: '1.5rem',
        backgroundColor: 'white',
        borderRadius: '8px',
        border: '1px solid #ddd',
        borderTop: `4px solid ${color}`,
      }}
    >
      <div style={{ fontSize: '0.9rem', color: '#666', marginBottom: '0.5rem' }}>{title}</div>
      <div style={{ fontSize: '2rem', fontWeight: 'bold', color: color }}>
        {loading ? '...' : value.toLocaleString()}
      </div>
      <div style={{ fontSize: '0.85rem', color: '#999' }}>{subtitle}</div>
    </div>
  )
}
