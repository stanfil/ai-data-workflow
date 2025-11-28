/**
 * Root application component
 */

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import { useState } from 'react'
import { SourcesPage } from './pages/SourcesPage'
import { ResourcesPage } from './pages/ResourcesPage'
import { Dashboard } from './pages/Dashboard'
import { DraftsPage } from './pages/DraftsPage'
import { DraftDetailPage } from './pages/DraftDetailPage'
import { AnalyticsPage } from './pages/Analytics'

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
})

/**
 * Navigation bar component
 */
function NavBar() {
  return (
    <nav
      style={{
        backgroundColor: '#2c3e50',
        padding: '1rem 2rem',
        marginBottom: '0',
      }}
    >
      <div style={{ maxWidth: '1200px', margin: '0 auto', display: 'flex', gap: '2rem' }}>
        <Link
          to="/"
          style={{
            color: 'white',
            textDecoration: 'none',
            fontWeight: 'bold',
            fontSize: '1.2rem',
          }}
        >
          AI Content Workflow
        </Link>
        <Link
          to="/sources"
          style={{
            color: 'white',
            textDecoration: 'none',
            padding: '0.25rem 1rem',
          }}
        >
          Sources
        </Link>
        <Link
          to="/resources"
          style={{
            color: 'white',
            textDecoration: 'none',
            padding: '0.25rem 1rem',
          }}
        >
          Resources
        </Link>
        <Link
          to="/dashboard"
          style={{
            color: 'white',
            textDecoration: 'none',
            padding: '0.25rem 1rem',
          }}
        >
          Dashboard
        </Link>
        <Link
          to="/drafts"
          style={{
            color: 'white',
            textDecoration: 'none',
            padding: '0.25rem 1rem',
          }}
        >
          Drafts
        </Link>
        <Link
          to="/analytics"
          style={{
            color: 'white',
            textDecoration: 'none',
            padding: '0.25rem 1rem',
          }}
        >
          Analytics
        </Link>
      </div>
    </nav>
  )
}

/**
 * Home page component
 */
function HomePage() {
  const [health, setHealth] = useState<{ status: string; version: string } | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const checkHealth = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch('http://localhost:8000/health')
      if (!response.ok) throw new Error('Health check failed')
      const data = await response.json()
      setHealth(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: '2rem', fontFamily: 'system-ui, sans-serif' }}>
      <h1>AI-Driven Content Creation Workflow</h1>
      <p style={{ color: '#666', marginBottom: '2rem' }}>
        Automated content collection, AI-powered curation, and multi-platform publishing.
      </p>

      <div style={{ marginBottom: '2rem' }}>
        <button
          onClick={checkHealth}
          disabled={loading}
          style={{
            padding: '0.5rem 1rem',
            fontSize: '1rem',
            cursor: loading ? 'not-allowed' : 'pointer',
            backgroundColor: '#4CAF50',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
          }}
        >
          {loading ? 'Checking...' : 'Check Backend Health'}
        </button>
      </div>

      {health && (
        <div
          style={{
            padding: '1rem',
            backgroundColor: '#d4edda',
            border: '1px solid #c3e6cb',
            borderRadius: '4px',
            marginBottom: '1rem',
          }}
        >
          <strong>Backend Status:</strong> {health.status}
          <br />
          <strong>Version:</strong> {health.version}
        </div>
      )}

      {error && (
        <div
          style={{
            padding: '1rem',
            backgroundColor: '#f8d7da',
            border: '1px solid #f5c6cb',
            borderRadius: '4px',
          }}
        >
          <strong>Error:</strong> {error}
          <br />
          <small>Make sure the backend is running on http://localhost:8000</small>
        </div>
      )}

      <hr style={{ margin: '2rem 0' }} />

      <section>
        <h2>MVP Features (In Development)</h2>
        <ul style={{ lineHeight: '1.8' }}>
          <li>
            <strong>Resource Collection:</strong> Automated fetching from RSS feeds, web pages,
            and social media
          </li>
          <li>
            <strong>AI Deduplication:</strong> Vector embeddings detect near-duplicates
            (&#62;85% similarity)
          </li>
          <li>
            <strong>Intelligent Curation:</strong> AI-generated relevance scores and summaries
          </li>
          <li>
            <strong>Smart Organization:</strong> Topic tagging and full-text search
          </li>
        </ul>
      </section>

      <section style={{ marginTop: '2rem' }}>
        <h2>Coming Soon</h2>
        <ul style={{ lineHeight: '1.8', color: '#666' }}>
          <li>AI-Assisted Draft Generation with Claude 3.5 Sonnet</li>
          <li>Platform-Specific Adaptation (Twitter, YouTube, 小红书, 抖音, WeChat)</li>
          <li>Automated Multi-Platform Publishing</li>
        </ul>
      </section>
    </div>
  )
}

/**
 * Main App component
 */
function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <NavBar />
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/sources" element={<SourcesPage />} />
          <Route path="/resources" element={<ResourcesPage />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/drafts/:id" element={<DraftDetailPage />} />
          <Route path="/drafts" element={<DraftsPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
