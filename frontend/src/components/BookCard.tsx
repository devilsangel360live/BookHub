import React from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { CheckCircle2, Clock } from 'lucide-react'
import { Pill } from './ThemeComponents'
import { getCoverUrl } from '../services/api'

interface BookCardProps {
  book: {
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
}

export default function BookCard({ book }: BookCardProps) {
  // Use getCoverUrl to properly format the cover URL with /library prefix
  const coverImage = getCoverUrl(book.cover_path, book.cover_url)

  return (
    <motion.div
      layout
      whileHover={{ y: -3 }}
      transition={{ type: "spring", stiffness: 300, damping: 25 }}
      className="group"
    >
      <Link to={`/book/${book.id}`}>
        <div className="relative">
          {/* Cover Image */}
          <div className="aspect-[2/3] w-full rounded-md shadow overflow-hidden bg-cover bg-center">
            <img
              src={coverImage}
              alt={`Cover for ${book.title}`}
              className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
              onError={(e) => {
                const target = e.target as HTMLImageElement
                target.src = '/placeholder-cover.jpg'
              }}
            />
            <div className="absolute inset-0 w-full h-full bg-[radial-gradient(ellipse_at_top,rgba(0,0,0,.05),transparent_55%)] dark:bg-[radial-gradient(ellipse_at_top,rgba(255,255,255,.06),transparent_55%)]" />
          </div>

          {/* Reading Status Badge */}
          <div className="absolute top-1 left-1">
            {book.is_read ? (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full text-[10px] font-medium bg-emerald-600 text-white shadow">
                <CheckCircle2 size={12}/> Read
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full text-[10px] font-medium bg-slate-600 text-white shadow">
                <Clock size={12}/> Unread
              </span>
            )}
          </div>

          {/* Format Badge */}
          <div className="absolute bottom-1 right-1">
            <span className="inline-flex items-center px-1.5 py-0.5 rounded-full text-[10px] font-medium bg-black/80 text-white shadow">
              {book.file_format}
            </span>
          </div>
        </div>

        {/* Book Information */}
        <div className="pt-2">
          <h3 className="text-sm font-semibold leading-tight line-clamp-1 text-black/90 dark:text-white">
            {book.title}
          </h3>
          <p className="text-xs text-black/60 dark:text-white/60 line-clamp-1">
            {book.author?.name || 'Unknown Author'}
          </p>
          {book.series && book.series.name && (
            <p className="text-[11px] italic text-black/50 dark:text-white/50 mt-0.5 line-clamp-1">
              {book.series.name} {book.series_order ? `· #${book.series_order}` : ""}
            </p>
          )}
          <div className="mt-1 flex items-center gap-1.5">
            <Pill>{book.file_format}</Pill>
            {book.publication_year && <Pill>{book.publication_year}</Pill>}
          </div>
        </div>
      </Link>
    </motion.div>
  )
}
