import React, { useState } from 'react'
import { useQuery } from 'react-query'
import { RefreshCw, BookOpen, AlertCircle } from 'lucide-react'
import BookCard from '../components/BookCard'
import { fetchBooks } from '../services/api'
import { Pagination } from '../components/ThemeComponents'

interface Book {
  id: number
  title: string
  subtitle?: string
  author?: { name: string }
  series?: { name: string }
  series_order?: number
  cover_path?: string
  cover_url?: string
  is_read: boolean
  file_format: string
  publication_year?: number
}

export default function Library() {
  const [currentPage, setCurrentPage] = useState(1)
  const [perPage] = useState(24)

  const {
    data: booksData,
    isLoading,
    error,
    refetch
  } = useQuery(
    ['books', currentPage, perPage],
    () => fetchBooks(currentPage, perPage),
    {
      keepPreviousData: true,
      staleTime: 5 * 60 * 1000, // 5 minutes
    }
  )

  const handlePageChange = (page: number) => {
    setCurrentPage(page)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleRefresh = () => {
    refetch()
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <AlertCircle className="h-16 w-16 text-red-500 mb-4" />
        <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100 mb-2">
          Error Loading Library
        </h2>
        <p className="text-slate-600 dark:text-slate-400 mb-4">
          There was a problem loading your books. Please try again.
        </p>
        <button
          onClick={handleRefresh}
          className="inline-flex items-center gap-2 px-4 h-9 rounded-md bg-slate-900 text-white text-sm hover:bg-slate-800 transition-colors duration-200"
        >
          <RefreshCw className="h-4 w-4" />
          Try Again
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl md:text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            Library
          </h1>
          <p className="text-sm text-black/60 dark:text-white/60">
            Browse your collection elegantly.
          </p>
        </div>
        
        <button
          onClick={handleRefresh}
          disabled={isLoading}
          className="inline-flex items-center gap-2 px-3 h-9 rounded-md bg-white dark:bg-white/5 border border-black/10 dark:border-white/10 hover:bg-white text-sm transition-colors duration-200 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Loading State */}
      {isLoading && (
        <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-slate-900 mb-4"></div>
          <p className="text-slate-600 dark:text-slate-400">Loading your library...</p>
        </div>
      )}

      {/* Empty State */}
      {!isLoading && booksData && booksData.books.length === 0 && (
        <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
          <BookOpen className="h-16 w-16 text-slate-400 dark:text-slate-500 mb-4" />
          <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100 mb-2">
            No Books Found
          </h2>
          <p className="text-slate-600 dark:text-slate-400 mb-4">
            Your library appears to be empty. Add some books to get started.
          </p>
          <button
            onClick={handleRefresh}
            className="inline-flex items-center gap-2 px-4 h-9 rounded-md bg-slate-900 text-white text-sm hover:bg-slate-800 transition-colors duration-200"
          >
            <RefreshCw className="h-4 w-4" />
            Scan Library
          </button>
        </div>
      )}

      {/* Book Grid */}
      {!isLoading && booksData && booksData.books.length > 0 && (
        <>
          <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 xl:grid-cols-8 gap-4">
            {booksData.books.map((book: Book) => (
              <BookCard key={book.id} book={book} />
            ))}
          </div>

          {/* Pagination */}
          {booksData.total_pages > 1 && (
            <Pagination 
              currentPage={currentPage}
              totalPages={booksData.total_pages}
              onPageChange={handlePageChange}
            />
          )}

          {/* Page Info */}
          <div className="text-center text-sm text-black/60 dark:text-white/60">
            Page {currentPage} of {booksData.total_pages} • 
            Showing {((currentPage - 1) * perPage) + 1} to {Math.min(currentPage * perPage, booksData.total)} of {booksData.total} books
          </div>
        </>
      )}

      {/* Footer */}
      <footer className="mt-8 text-center text-[10px] text-black/50 dark:text-white/50">
        © 2025 BookHub · Glass theme
      </footer>
    </div>
  )
}
