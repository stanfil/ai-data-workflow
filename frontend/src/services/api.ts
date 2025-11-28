/**
 * API client for backend communication using axios
 */

import axios, { AxiosInstance, AxiosError } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

/**
 * Configured axios instance for API requests
 */
export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/**
 * Request interceptor for adding authentication tokens
 */
apiClient.interceptors.request.use(
  config => {
    // Add authentication token if available
    // const token = localStorage.getItem('authToken')
    // if (token) {
    //   config.headers.Authorization = `Bearer ${token}`
    // }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

/**
 * Response interceptor for error handling
 */
apiClient.interceptors.response.use(
  response => response,
  (error: AxiosError) => {
    if (error.response) {
      // Server responded with error status
      console.error('API Error:', error.response.status, error.response.data)
    } else if (error.request) {
      // Request made but no response
      console.error('Network Error:', error.message)
    } else {
      // Error setting up request
      console.error('Request Error:', error.message)
    }
    return Promise.reject(error)
  }
)

/**
 * Health check API
 */
export const healthApi = {
  check: async () => {
    const response = await apiClient.get('/health')
    return response.data
  },
}

/**
 * Content Source API
 */
export const sourceApi = {
  list: async () => {
    const response = await apiClient.get('/sources')
    return response.data
  },

  create: async (data: {
    source_type: string
    url_or_keyword: string
    display_name: string
    fetch_frequency_minutes?: number
    max_items_per_fetch?: number
  }) => {
    const response = await apiClient.post('/sources', data)
    return response.data
  },

  get: async (id: string) => {
    const response = await apiClient.get(`/sources/${id}`)
    return response.data
  },

  update: async (id: string, data: Record<string, unknown>) => {
    const response = await apiClient.patch(`/sources/${id}`, data)
    return response.data
  },

  delete: async (id: string) => {
    await apiClient.delete(`/sources/${id}`)
  },

  triggerCollection: async (id: string) => {
    const response = await apiClient.post(`/sources/${id}/collect`)
    return response.data
  },
}

/**
 * Resource API
 */
export const resourceApi = {
  list: async (params?: {
    page?: number
    page_size?: number
    status?: string
    min_score?: number
    source_id?: string
    exclude_duplicates?: boolean
  }) => {
    const response = await apiClient.get('/resources', { params })
    return response.data
  },

  get: async (id: string) => {
    const response = await apiClient.get(`/resources/${id}`)
    return response.data
  },

  updateStatus: async (id: string, status: string) => {
    const response = await apiClient.patch(`/resources/${id}/status`, { status })
    return response.data
  },

  delete: async (id: string) => {
    await apiClient.delete(`/resources/${id}`)
  },
}

/**
 * Collection API
 */
export const collectionApi = {
  triggerAll: async () => {
    const response = await apiClient.post('/collect-all')
    return response.data
  },
}

/**
 * Draft API
 */
export const draftApi = {
  list: async (params?: {
    page?: number
    page_size?: number
    status?: string
  }) => {
    const response = await apiClient.get('/drafts', { params })
    return response.data
  },

  get: async (id: string) => {
    const response = await apiClient.get(`/drafts/${id}`)
    return response.data
  },

  create: async (data: {
    resource_ids: string[]
    topic: string
    angle: string
    target_length?: number
  }) => {
    const response = await apiClient.post('/drafts', data)
    return response.data
  },

  update: async (id: string, data: {
    title?: string
    body?: string
    topic?: string
    angle?: string
  }) => {
    const response = await apiClient.patch(`/drafts/${id}`, data)
    return response.data
  },

  refine: async (id: string, feedback: string) => {
    const response = await apiClient.post(`/drafts/${id}/refine`, { feedback })
    return response.data
  },

  finalize: async (id: string) => {
    const response = await apiClient.post(`/drafts/${id}/finalize`)
    return response.data
  },

  delete: async (id: string) => {
    await apiClient.delete(`/drafts/${id}`)
  },
}

/**
 * Platform Content API
 */
export const platformApi = {
  types: async () => {
    const response = await apiClient.get('/platforms/types')
    return response.data
  },

  adaptDraft: async (draftId: string, platforms?: string[]) => {
    const response = await apiClient.post(`/platforms/drafts/${draftId}/adapt`, {
      platforms,
    })
    return response.data
  },

  getDraftAdaptations: async (draftId: string) => {
    const response = await apiClient.get(`/platforms/drafts/${draftId}/adaptations`)
    return response.data
  },

  getContent: async (contentId: string) => {
    const response = await apiClient.get(`/platforms/content/${contentId}`)
    return response.data
  },

  updateContent: async (contentId: string, data: { user_edits?: string; is_approved?: boolean }) => {
    const response = await apiClient.patch(`/platforms/content/${contentId}`, data)
    return response.data
  },

  approveContent: async (contentId: string) => {
    const response = await apiClient.post(`/platforms/content/${contentId}/approve`)
    return response.data
  },

  deleteContent: async (contentId: string) => {
    await apiClient.delete(`/platforms/content/${contentId}`)
  },
}

/**
 * Publishing API
 */
export const publishingApi = {
  schedule: async (platformContentId: string, scheduledAt?: string) => {
    const response = await apiClient.post('/publishing/schedule', {
      platform_content_id: platformContentId,
      scheduled_at: scheduledAt,
    })
    return response.data
  },

  list: async (params?: { status?: string; platform_content_id?: string }) => {
    const response = await apiClient.get('/publishing/posts', { params })
    return response.data
  },

  get: async (postId: string) => {
    const response = await apiClient.get(`/publishing/posts/${postId}`)
    return response.data
  },

  publishNow: async (postId: string) => {
    const response = await apiClient.post(`/publishing/posts/${postId}/publish`)
    return response.data
  },

  cancel: async (postId: string) => {
    const response = await apiClient.post(`/publishing/posts/${postId}/cancel`)
    return response.data
  },

  retryFailed: async () => {
    const response = await apiClient.post('/publishing/retry-failed')
    return response.data
  },

  getStats: async () => {
    const response = await apiClient.get('/publishing/stats')
    return response.data
  },
}

/**
 * Analytics API
 */
export const analyticsApi = {
  getEngagement: async (days?: number) => {
    const response = await apiClient.get('/analytics/engagement', { params: { days } })
    return response.data
  },

  getEngagementByPlatform: async (days?: number) => {
    const response = await apiClient.get('/analytics/engagement/by-platform', { params: { days } })
    return response.data
  },

  getPostEngagement: async (limit?: number) => {
    const response = await apiClient.get('/analytics/engagement/posts', { params: { limit } })
    return response.data
  },

  getCosts: async (days?: number) => {
    const response = await apiClient.get('/analytics/costs', { params: { days } })
    return response.data
  },

  getDailyCosts: async (days?: number) => {
    const response = await apiClient.get('/analytics/costs/daily', { params: { days } })
    return response.data
  },
}

export default apiClient
