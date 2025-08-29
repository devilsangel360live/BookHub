import { useState } from 'react'
import { useMutation, useQueryClient } from 'react-query'
import { Settings as SettingsIcon, RefreshCw, Database, Folder, Shield, Info } from 'lucide-react'
import { scanLibrary, fetchLibraryStats } from '../services/api'

export default function Settings() {
  const [activeTab, setActiveTab] = useState('general')
  const queryClient = useQueryClient()

  const scanMutation = useMutation(scanLibrary, {
    onSuccess: () => {
      queryClient.invalidateQueries(['books'])
      queryClient.invalidateQueries(['stats'])
    },
  })

  const handleScanLibrary = () => {
    scanMutation.mutate()
  }

  const tabs = [
    { id: 'general', label: 'General', icon: SettingsIcon },
    { id: 'library', label: 'Library', icon: Database },
    { id: 'security', label: 'Security', icon: Shield },
    { id: 'about', label: 'About', icon: Info },
  ]

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-secondary-900">Settings</h1>
        <p className="text-secondary-600">Manage your BookHub configuration and preferences</p>
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-secondary-200">
        {/* Tab Navigation */}
        <div className="border-b border-secondary-200">
          <nav className="flex space-x-8 px-6">
            {tabs.map((tab) => {
              const Icon = tab.icon
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center space-x-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-secondary-500 hover:text-secondary-700 hover:border-secondary-300'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{tab.label}</span>
                </button>
              )
            })}
          </nav>
        </div>

        {/* Tab Content */}
        <div className="p-6">
          {activeTab === 'general' && (
            <div className="space-y-6">
              <h2 className="text-xl font-semibold text-secondary-900">General Settings</h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">
                    Books per page
                  </label>
                  <select className="input max-w-xs">
                    <option value="12">12 books</option>
                    <option value="24" selected>24 books</option>
                    <option value="48">48 books</option>
                    <option value="96">96 books</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">
                    Default sort order
                  </label>
                  <select className="input max-w-xs">
                    <option value="title">Title (A-Z)</option>
                    <option value="author">Author (A-Z)</option>
                    <option value="date_added">Date Added (Newest)</option>
                    <option value="publication_year">Publication Year (Newest)</option>
                  </select>
                </div>

                <div>
                  <label className="flex items-center space-x-2">
                    <input type="checkbox" className="text-primary-600 focus:ring-primary-500" />
                    <span className="text-sm text-secondary-700">Show reading progress</span>
                  </label>
                </div>

                <div>
                  <label className="flex items-center space-x-2">
                    <input type="checkbox" className="text-primary-600 focus:ring-primary-500" />
                    <span className="text-sm text-secondary-700">Enable notifications</span>
                  </label>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'library' && (
            <div className="space-y-6">
              <h2 className="text-xl font-semibold text-secondary-900">Library Management</h2>
              
              <div className="space-y-6">
                {/* Library Scan */}
                <div className="card p-6">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="text-lg font-medium text-secondary-900 mb-2">Library Scan</h3>
                      <p className="text-secondary-600 mb-4">
                        Scan your library folder for new books, updated metadata, and removed files.
                      </p>
                      <button
                        onClick={handleScanLibrary}
                        disabled={scanMutation.isLoading}
                        className="btn-primary"
                      >
                        <RefreshCw className={`h-4 w-4 mr-2 ${scanMutation.isLoading ? 'animate-spin' : ''}`} />
                        {scanMutation.isLoading ? 'Scanning...' : 'Scan Library'}
                      </button>
                    </div>
                    <div className="ml-4">
                      <Database className="h-8 w-8 text-primary-600" />
                    </div>
                  </div>
                </div>

                {/* Library Statistics */}
                <div className="card p-6">
                  <h3 className="text-lg font-medium text-secondary-900 mb-4">Library Statistics</h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary-600">0</div>
                      <div className="text-sm text-secondary-600">Total Books</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary-600">0</div>
                      <div className="text-sm text-secondary-600">Authors</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary-600">0</div>
                      <div className="text-sm text-secondary-600">Series</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary-600">0</div>
                      <div className="text-sm text-secondary-600">Genres</div>
                    </div>
                  </div>
                </div>

                {/* File Management */}
                <div className="card p-6">
                  <h3 className="text-lg font-medium text-secondary-900 mb-4">File Management</h3>
                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-secondary-700 mb-2">
                        Library folder path
                      </label>
                      <div className="flex space-x-2">
                        <input
                          type="text"
                          value="./library"
                          readOnly
                          className="input flex-1"
                        />
                        <button className="btn-outline">Browse</button>
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-secondary-700 mb-2">
                        Covers folder path
                      </label>
                      <div className="flex space-x-2">
                        <input
                          type="text"
                          value="./covers"
                          readOnly
                          className="input flex-1"
                        />
                        <button className="btn-outline">Browse</button>
                      </div>
                    </div>

                    <div>
                      <label className="flex items-center space-x-2">
                        <input type="checkbox" className="text-primary-600 focus:ring-primary-500" />
                        <span className="text-sm text-secondary-700">Watch for file changes automatically</span>
                      </label>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'security' && (
            <div className="space-y-6">
              <h2 className="text-xl font-semibold text-secondary-900">Security Settings</h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">
                    Session timeout (minutes)
                  </label>
                  <input
                    type="number"
                    min="15"
                    max="1440"
                    defaultValue="30"
                    className="input max-w-xs"
                  />
                </div>

                <div>
                  <label className="flex items-center space-x-2">
                    <input type="checkbox" className="text-primary-600 focus:ring-primary-500" />
                    <span className="text-sm text-secondary-700">Require authentication for API access</span>
                  </label>
                </div>

                <div>
                  <label className="flex items-center space-x-2">
                    <input type="checkbox" className="text-primary-600 focus:ring-primary-500" />
                    <span className="text-sm text-secondary-700">Enable CORS for development</span>
                  </label>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'about' && (
            <div className="space-y-6">
              <h2 className="text-xl font-semibold text-secondary-900">About BookHub</h2>
              
              <div className="space-y-4">
                <div className="card p-6">
                  <div className="flex items-center space-x-3 mb-4">
                    <div className="h-12 w-12 bg-primary-600 rounded-lg flex items-center justify-center">
                      <span className="text-white text-xl font-bold">B</span>
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-secondary-900">BookHub</h3>
                      <p className="text-secondary-600">Digital Library Management System</p>
                    </div>
                  </div>
                  
                  <div className="space-y-2 text-sm text-secondary-600">
                    <div className="flex justify-between">
                      <span>Version:</span>
                      <span>1.0.0</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Build Date:</span>
                      <span>{new Date().toLocaleDateString()}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>License:</span>
                      <span>MIT</span>
                    </div>
                  </div>
                </div>

                <div className="card p-6">
                  <h3 className="text-lg font-medium text-secondary-900 mb-3">Features</h3>
                  <ul className="space-y-2 text-sm text-secondary-600">
                    <li className="flex items-center space-x-2">
                      <div className="h-2 w-2 bg-green-500 rounded-full"></div>
                      <span>Multi-format book support (ePub, PDF, MOBI, AZW3)</span>
                    </li>
                    <li className="flex items-center space-x-2">
                      <div className="h-2 w-2 bg-green-500 rounded-full"></div>
                      <span>Automatic metadata extraction</span>
                    </li>
                    <li className="flex items-center space-x-2">
                      <div className="h-2 w-2 bg-green-500 rounded-full"></div>
                      <span>Cover image management</span>
                    </li>
                    <li className="flex items-center space-x-2">
                      <div className="h-2 w-2 bg-green-500 rounded-full"></div>
                      <span>Advanced search and filtering</span>
                    </li>
                    <li className="flex items-center space-x-2">
                      <div className="h-2 w-2 bg-green-500 rounded-full"></div>
                      <span>Reading progress tracking</span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
