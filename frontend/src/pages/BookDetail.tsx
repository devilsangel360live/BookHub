import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { ArrowLeft, Edit, Save, X, CheckCircle, Clock, BookOpen, User, Calendar, FileText, Globe, Star, Hash, Tag } from 'lucide-react'
import { fetchBook, updateBook, toggleReadStatus, getCoverUrl, formatFileSize, formatDate } from '../services/api'

export default function BookDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [isEditing, setIsEditing] = useState(false)
  const [editForm, setEditForm] = useState<any>({})

  const {
    data: book,
    isLoading,
    error
  } = useQuery(['book', id], () => fetchBook(Number(id)), {
    enabled: !!id,
  })

  const updateBookMutation = useMutation(updateBook, {
    onSuccess: () => {
      queryClient.invalidateQueries(['book', id])
      setIsEditing(false)
    },
  })

  const toggleReadMutation = useMutation(toggleReadStatus, {
    onSuccess: () => {
      queryClient.invalidateQueries(['book', id])
      queryClient.invalidateQueries(['books'])
    },
  })

  const handleEdit = () => {
    if (book) {
      setEditForm({
        title: book.title,
        subtitle: book.subtitle || '',
        author: book.author?.name || '',
        series: book.series?.name || '',
        series_order: book.series_order || '',
        genre: book.genre?.name || '',
        publication_year: book.publication_year || '',
        publisher: book.publisher || '',
        language: book.language || '',
        description: book.description || '',
      })
      setIsEditing(true)
    }
  }

  const handleSave = () => {
    if (book) {
      updateBookMutation.mutate(Number(id), editForm)
    }
  }

  const handleCancel = () => {
    setIsEditing(false)
    setEditForm({})
  }

  const handleToggleRead = () => {
    if (book) {
      toggleReadMutation.mutate(Number(id))
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-slate-900"></div>
      </div>
    )
  }

  if (error || !book) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100 mb-2">Book not found</h2>
        <p className="text-slate-600 dark:text-slate-400 mb-4">The book you're looking for doesn't exist.</p>
        <button
          onClick={() => navigate('/')}
          className="btn-primary"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Library
        </button>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* Back Button */}
      <button
        onClick={() => navigate('/')}
        className="flex items-center text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 mb-6 transition-colors duration-200"
      >
        <ArrowLeft className="h-4 w-4 mr-2" />
        Back to Library
      </button>

      <div className="bg-white dark:bg-zinc-900 rounded-lg shadow-sm border border-black/10 dark:border-white/10 overflow-hidden">
        <div className="md:flex">
          {/* Cover Image */}
          <div className="md:w-1/3">
            <div className="relative">
              <img
                src={getCoverUrl(book.cover_path, book.cover_url)}
                alt={`Cover for ${book.title}`}
                className="w-full h-96 md:h-full object-cover"
                onError={(e) => {
                  const target = e.target as HTMLImageElement
                  target.src = '/placeholder-cover.jpg'
                }}
              />
              <div className="absolute top-4 right-4">
                <span className="bg-slate-900 text-white text-xs px-2 py-1 rounded-full font-medium uppercase">
                  {book.file_format}
                </span>
              </div>
            </div>
          </div>

          {/* Book Information */}
          <div className="md:w-2/3 p-6">
            {/* Header with Actions */}
            <div className="flex items-start justify-between mb-6">
              <div className="flex-1">
                {isEditing ? (
                  <input
                    type="text"
                    value={editForm.title}
                    onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                    className="text-3xl font-bold text-slate-900 dark:text-slate-100 w-full border-b border-slate-300 focus:outline-none focus:border-slate-500"
                  />
                ) : (
                  <h1 className="text-3xl font-bold text-slate-900 dark:text-slate-100 mb-2">{book.title}</h1>
                )}

                {book.subtitle && (
                  isEditing ? (
                    <input
                      type="text"
                      value={editForm.subtitle}
                      onChange={(e) => setEditForm({ ...editForm, subtitle: e.target.value })}
                      className="text-lg text-slate-600 dark:text-slate-400 w-full border-b border-slate-300 focus:outline-none focus:border-slate-500"
                    />
                  ) : (
                    <p className="text-lg text-slate-600 dark:text-slate-400">{book.subtitle}</p>
                  )
                )}
              </div>

              <div className="flex items-center space-x-2 ml-4">
                {isEditing ? (
                  <>
                    <button
                      onClick={handleSave}
                      disabled={updateBookMutation.isLoading}
                      className="btn-primary"
                    >
                      <Save className="h-4 w-4 mr-2" />
                      Save
                    </button>
                    <button
                      onClick={handleCancel}
                      className="btn-outline"
                    >
                      <X className="h-4 w-4 mr-2" />
                      Cancel
                    </button>
                  </>
                ) : (
                  <button
                    onClick={handleEdit}
                    className="btn-outline"
                  >
                    <Edit className="h-4 w-4 mr-2" />
                    Edit
                  </button>
                )}
              </div>
            </div>

            {/* Reading Status */}
            <div className="flex items-center space-x-4 mb-6">
              <button
                onClick={handleToggleRead}
                disabled={toggleReadMutation.isLoading}
                className={`flex items-center space-x-2 px-4 py-2 rounded-lg transition-colors duration-200 ${
                  book.is_read
                    ? 'bg-green-100 text-green-800 hover:bg-green-200'
                    : 'bg-slate-100 text-slate-800 hover:bg-slate-200'
                }`}
              >
                {book.is_read ? (
                  <CheckCircle className="h-4 w-4" />
                ) : (
                  <Clock className="h-4 w-4" />
                )}
                <span className="font-medium">
                  {book.is_read ? 'Read' : 'Unread'}
                </span>
              </button>

              {book.is_read && (
                <div className="flex items-center space-x-2 text-sm text-slate-600 dark:text-slate-400">
                  <span>Read on {formatDate(book.date_read!)}</span>
                </div>
              )}
            </div>

            {/* Book Details Grid */}
            <div className="grid md:grid-cols-2 gap-6">
              <div className="space-y-4">
                {/* Author */}
                <div className="flex items-start space-x-3">
                  <User className="h-5 w-5 text-slate-400 mt-0.5" />
                  <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Author</label>
                    {isEditing ? (
                      <input
                        type="text"
                        value={editForm.author}
                        onChange={(e) => setEditForm({ ...editForm, author: e.target.value })}
                        className="input"
                      />
                    ) : (
                      <p className="text-slate-900 dark:text-slate-100">{book.author?.name || 'Unknown'}</p>
                    )}
                  </div>
                </div>

                {/* Series */}
                <div className="flex items-start space-x-3">
                  <BookOpen className="h-5 w-5 text-slate-400 mt-0.5" />
                  <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Series</label>
                    {isEditing ? (
                      <div className="space-y-2">
                        <input
                          type="text"
                          value={editForm.series}
                          onChange={(e) => setEditForm({ ...editForm, series: e.target.value })}
                          placeholder="Series name"
                          className="input"
                        />
                        <input
                          type="number"
                          value={editForm.series_order}
                          onChange={(e) => setEditForm({ ...editForm, series_order: e.target.value })}
                          placeholder="Order in series"
                          className="input"
                        />
                      </div>
                    ) : (
                      <p className="text-slate-900 dark:text-slate-100">
                        {book.series?.name || 'Not part of a series'}
                        {book.series_order && ` (#${book.series_order})`}
                      </p>
                    )}
                  </div>
                </div>

                {/* Publication Year */}
                <div className="flex items-start space-x-3">
                  <Calendar className="h-5 w-5 text-slate-400 mt-0.5" />
                  <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Publication Year</label>
                    {isEditing ? (
                      <input
                        type="number"
                        value={editForm.publication_year}
                        onChange={(e) => setEditForm({ ...editForm, publication_year: e.target.value })}
                        min="1800"
                        max="2030"
                        className="input"
                      />
                    ) : (
                      <p className="text-slate-900 dark:text-slate-100">{book.publication_year || 'Unknown'}</p>
                    )}
                  </div>
                </div>

                {/* Publisher */}
                <div className="flex items-start space-x-3">
                  <FileText className="h-5 w-5 text-slate-400 mt-0.5" />
                  <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Publisher</label>
                    {isEditing ? (
                      <input
                        type="text"
                        value={editForm.publisher}
                        onChange={(e) => setEditForm({ ...editForm, publisher: e.target.value })}
                        className="input"
                      />
                    ) : (
                      <p className="text-slate-900 dark:text-slate-100">{book.publisher || 'Unknown'}</p>
                    )}
                  </div>
                </div>
              </div>

              <div className="space-y-4">
                {/* Language */}
                <div className="flex items-start space-x-3">
                  <Globe className="h-5 w-5 text-slate-400 mt-0.5" />
                  <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Language</label>
                    {isEditing ? (
                      <input
                        type="text"
                        value={editForm.language}
                        onChange={(e) => setEditForm({ ...editForm, language: e.target.value })}
                        className="input"
                      />
                    ) : (
                      <p className="text-slate-900 dark:text-slate-100">{book.language.toUpperCase()}</p>
                    )}
                  </div>
                </div>

                {/* File Information */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-600 dark:text-slate-400">File Size:</span>
                    <span className="text-slate-900 dark:text-slate-100">{formatFileSize(book.file_size)}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-600 dark:text-slate-400">Pages:</span>
                    <span className="text-slate-900 dark:text-slate-100">{book.page_count || 'Unknown'}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-slate-600 dark:text-slate-400">Added:</span>
                    <span className="text-slate-900 dark:text-slate-100">{formatDate(book.date_added)}</span>
                  </div>
                </div>

                {/* ISBN */}
                {book.isbn && (
                  <div className="flex items-start space-x-3">
                    <Hash className="h-5 w-5 text-slate-400 mt-0.5" />
                    <div className="flex-1">
                      <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">ISBN</label>
                      <p className="text-slate-900 dark:text-slate-100 font-mono text-sm">{book.isbn}</p>
                    </div>
                  </div>
                )}

                {/* Rating */}
                {book.rating && (
                  <div className="flex items-start space-x-3">
                    <Star className="h-5 w-5 text-slate-400 mt-0.5" />
                    <div className="flex-1">
                      <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Rating</label>
                      <div className="flex items-center space-x-2">
                        <div className="flex items-center">
                          <Star className="h-4 w-4 text-yellow-500 fill-current" />
                          <span className="text-slate-900 dark:text-slate-100 ml-1">{book.rating.toFixed(1)}</span>
                        </div>
                        {book.rating_count && (
                          <span className="text-slate-600 dark:text-slate-400 text-sm">
                            ({book.rating_count} ratings)
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Subjects/Tags */}
            {book.subjects && book.subjects.length > 0 && (
              <div className="mt-6 pt-6 border-t border-slate-200 dark:border-slate-700">
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Subjects</label>
                <div className="flex flex-wrap gap-2">
                  {book.subjects.map((subject, index) => (
                    <span
                      key={index}
                      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200"
                    >
                      <Tag className="h-3 w-3 mr-1" />
                      {subject}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Description */}
            {book.description && (
              <div className="mt-6 pt-6 border-t border-slate-200 dark:border-slate-700">
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Description</label>
                {isEditing ? (
                  <textarea
                    value={editForm.description}
                    onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                    rows={4}
                    className="input"
                  />
                ) : (
                  <p className="text-slate-700 dark:text-slate-300 leading-relaxed">{book.description}</p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
