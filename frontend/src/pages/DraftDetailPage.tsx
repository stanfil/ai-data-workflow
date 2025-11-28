/**
 * Draft detail page for viewing and editing a single draft
 */

import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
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

export function DraftDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  // Fetch draft details
  const { data: draft, isLoading, error } = useQuery<Draft>({
    queryKey: ['draft', id],
    queryFn: () => draftApi.get(id!),
    enabled: !!id,
  })

  const handleClose = () => {
    navigate('/drafts')
  }

  if (isLoading) {
    return (
      <div style={{ padding: '2rem', textAlign: 'center' }}>
        <p>加载草稿中...</p>
      </div>
    )
  }

  if (error || !draft) {
    return (
      <div style={{ padding: '2rem' }}>
        <div
          style={{
            padding: '1rem',
            backgroundColor: '#ffebee',
            border: '1px solid #ef9a9a',
            borderRadius: '8px',
            marginBottom: '1rem',
          }}
        >
          <p style={{ margin: 0, color: '#c62828' }}>
            <strong>错误：</strong> 无法加载草稿详情
          </p>
          <p style={{ margin: '0.5rem 0 0 0', fontSize: '0.9rem' }}>
            {error instanceof Error ? error.message : '草稿不存在或已被删除'}
          </p>
        </div>
        <button
          onClick={() => navigate('/drafts')}
          style={{
            padding: '0.5rem 1rem',
            backgroundColor: '#2196F3',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
          }}
        >
          返回草稿列表
        </button>
      </div>
    )
  }

  return (
    <div style={{ height: 'calc(100vh - 60px)' }}>
      <DraftEditor draft={draft} onClose={handleClose} />
    </div>
  )
}
