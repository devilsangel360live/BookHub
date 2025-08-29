import axios from 'axios'

const API_BASE_URL = '/api'

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

// Types
export interface Book {
  id: number
  title: string
  subtitle?: string
  author?: { name: string }
  series?: { name: string }
  series_order?: number
  cover_path?: string
  cover_url?: string
  is_read: boolean
  reading_progress: number
  file_format: string
  file_size: number
  publication_year?: number
  publisher?: string
  language: string
  page_count?: number
  description?: string
  date_added: string
  date_read?: string
  // Additional metadata from external API
  subjects?: string[]
  isbn?: string
  openlibrary_id?: string
  rating?: number
  rating_count?: number
}

export interface BookListResponse {
  books: Book[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

export interface LibraryStats {
  total_books: number
  total_authors: number
  total_series: number
  total_genres: number
  books_by_format: Record<string, number>
  books_by_year: Record<string, number>
  recent_additions: Book[]
}

// Book API functions
export const fetchBooks = async (
  page: number = 1,
  perPage: number = 24,
  filters?: {
    title?: string
    author?: string
    series?: string
    genre?: string
    format?: string
    yearFrom?: number
    yearTo?: number
    isRead?: boolean
    language?: string
  },
  sortBy: string = 'title',
  sortOrder: string = 'asc'
): Promise<BookListResponse> => {
  const params = new URLSearchParams({
    page: page.toString(),
    per_page: perPage.toString(),
    sort_by: sortBy,
    sort_order: sortOrder,
  })

  if (filters) {
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params.append(key, value.toString())
      }
    })
  }

  const response = await api.get(`/books?${params.toString()}`)
  return response.data
}

export const fetchBook = async (id: number): Promise<Book> => {
  const response = await api.get(`/books/${id}`)
  return response.data
}

export const updateBook = async (id: number, updates: Partial<Book>): Promise<Book> => {
  const response = await api.put(`/books/${id}`, updates)
  return response.data
}

export const deleteBook = async (id: number): Promise<void> => {
  await api.delete(`/books/${id}`)
}

export const toggleReadStatus = async (id: number): Promise<{ message: string; is_read: boolean }> => {
  const response = await api.post(`/books/${id}/toggle-read`)
  return response.data
}

// Library API functions
export const fetchLibraryStats = async (): Promise<LibraryStats> => {
  const response = await api.get('/stats/overview')
  return response.data
}

export const scanLibrary = async (): Promise<{ success: boolean; message: string; stats?: any; error?: string }> => {
  const response = await api.post('/scan')
  return response.data
}

// Utility functions
export const getCoverUrl = (coverPath?: string, coverUrl?: string): string => {
  // Use coverUrl if available (relative path like /author/book/cover.jpg)
  // Since backend serves library at /library, we need to prepend it
  if (coverUrl) {
    return `/library${coverUrl}`
  }
  // Fallback to placeholder
  return '/placeholder-cover.jpg'
}

export const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
}

export const formatDate = (dateString: string): string => {
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export default api
