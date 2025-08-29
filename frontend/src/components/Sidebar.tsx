import React, { useState } from 'react'
import { BookOpen, ChevronDown, ChevronRight, Search } from 'lucide-react'
import { Chip, YearRange, Input } from './ThemeComponents'

interface FilterSectionProps {
  title: string
  children: React.ReactNode
  defaultOpen?: boolean
}

function FilterSection({ title, children, defaultOpen = false }: FilterSectionProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen)

  return (
    <div className="border-b border-black/5 dark:border-white/10 last:border-b-0">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between py-3 text-left hover:bg-black/5 dark:hover:bg-white/10 transition-colors duration-200"
      >
        <span className="text-sm font-medium text-black/80 dark:text-white/80">{title}</span>
        {isOpen ? (
          <ChevronDown size={16} className="text-black/50 dark:text-white/50" />
        ) : (
          <ChevronRight size={16} className="text-black/50 dark:text-white/50" />
        )}
      </button>
      {isOpen && (
        <div className="pb-3 space-y-2">
          {children}
        </div>
      )}
    </div>
  )
}

export default function Sidebar() {
  const [selectedFormat, setSelectedFormat] = useState<string>('all')
  const [selectedYear, setSelectedYear] = useState<string>('all')
  const [selectedStatus, setSelectedStatus] = useState<string>('all')
  const [selectedAuthor, setSelectedAuthor] = useState<string>('all')
  const [authorSearch, setAuthorSearch] = useState('')

  // Sample authors - in a real app, this would come from the API
  const authors = ['Adam Grant', 'Top Author 1', 'Top Author 2', 'Top Author 3', 'Top Author 4']

  return (
    <aside className="col-span-12 md:col-span-3 lg:col-span-2 h-fit md:sticky md:top-[86px] self-start">
      <div className="rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-zinc-900 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-black/5 dark:border-white/10 bg-slate-100/60 dark:bg-zinc-800/40 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BookOpen size={16} className="opacity-60"/>
            <span className="text-sm font-semibold">Filters</span>
          </div>
        </div>

        <div className="p-4 space-y-3 text-sm">
          {/* Author Filter */}
          <FilterSection title="Author" defaultOpen={true}>
            <div>
              <div className="relative mb-2">
                <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 opacity-60" size={14} />
                <Input 
                  placeholder="Search authors" 
                  className="pl-8 h-8"
                  value={authorSearch}
                  onChange={(e) => setAuthorSearch(e.target.value)}
                />
              </div>
              <div className="flex flex-wrap gap-1 text-xs">
                <Chip 
                  active={selectedAuthor === 'all'} 
                  onClick={() => setSelectedAuthor('all')}
                >
                  All
                </Chip>
                {authors
                  .filter(author => 
                    author.toLowerCase().includes(authorSearch.toLowerCase())
                  )
                  .map(author => (
                    <Chip 
                      key={author}
                      active={selectedAuthor === author} 
                      onClick={() => setSelectedAuthor(author)}
                    >
                      {author}
                    </Chip>
                  ))
                }
              </div>
            </div>
          </FilterSection>

          {/* File Format Filter */}
          <FilterSection title="File Format" defaultOpen={true}>
            <div className="flex flex-wrap gap-1">
              <Chip 
                active={selectedFormat === 'all'} 
                onClick={() => setSelectedFormat('all')}
              >
                All
              </Chip>
              <Chip 
                active={selectedFormat === 'epub'} 
                onClick={() => setSelectedFormat('epub')}
              >
                EPUB
              </Chip>
              <Chip 
                active={selectedFormat === 'pdf'} 
                onClick={() => setSelectedFormat('pdf')}
              >
                PDF
              </Chip>
              <Chip 
                active={selectedFormat === 'mobi'} 
                onClick={() => setSelectedFormat('mobi')}
              >
                MOBI
              </Chip>
              <Chip 
                active={selectedFormat === 'azw3'} 
                onClick={() => setSelectedFormat('azw3')}
              >
                AZW3
              </Chip>
            </div>
          </FilterSection>

          {/* Publication Year Filter */}
          <FilterSection title="Publication Year">
            <YearRange />
          </FilterSection>

          {/* Reading Status Filter */}
          <FilterSection title="Reading Status">
            <div className="flex items-center gap-3 text-sm">
              <label className="inline-flex items-center gap-2">
                <input 
                  type="checkbox" 
                  className="rounded"
                  checked={selectedStatus === 'read'}
                  onChange={() => setSelectedStatus(selectedStatus === 'read' ? 'all' : 'read')}
                /> 
                Read
              </label>
              <label className="inline-flex items-center gap-2">
                <input 
                  type="checkbox" 
                  className="rounded"
                  checked={selectedStatus === 'unread'}
                  onChange={() => setSelectedStatus(selectedStatus === 'unread' ? 'all' : 'unread')}
                /> 
                Unread
              </label>
            </div>
          </FilterSection>

          {/* Quick Stats */}
          <div className="pt-3 border-t border-black/5 dark:border-white/10">
            <div className="text-xs uppercase tracking-wide text-black/50 dark:text-white/50 mb-2">
              Quick Stats
            </div>
            <div className="space-y-1 text-xs text-black/70 dark:text-white/70">
              <div className="flex justify-between">
                <span>Total Books:</span>
                <span className="font-medium">1</span>
              </div>
              <div className="flex justify-between">
                <span>Authors:</span>
                <span className="font-medium">1</span>
              </div>
              <div className="flex justify-between">
                <span>Formats:</span>
                <span className="font-medium">1</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </aside>
  )
}
